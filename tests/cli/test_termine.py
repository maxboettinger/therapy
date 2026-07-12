from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import patch

from click.testing import CliRunner

from therapy import store
from therapy.config import EtsConfig, TelegramConfig
from therapy.cli.ets import termine

ETS = EtsConfig(code="ZS75-CLYJ-M75F", plz="04103", leistungen="G601", radius=5)
TG = TelegramConfig(bot_token="t", chat_id="c")
POPULATED = {
    "praxen": {"722211100": {"name": "Praxis Mueller", "bsnr": "722211100",
        "slots": [{"datum": "2026-07-02T10:00:00", "terminTyp": "PRAESENZTERMIN"}]}},
    "slots": {},
}


def _patches(db, search_response):
    fake_client = SimpleNamespace(
        login=lambda cfg: {"kv": "98"},
        search=lambda cfg: search_response,
        status=lambda cfg: "Bis zum 06.07.2026 ...",
    )
    return (
        patch("therapy.cli.ets.load_ets_config", return_value=ETS),
        patch("therapy.cli.ets.load_telegram_config", return_value=TG),
        patch("therapy.cli.ets.client", fake_client),
    )


def test_dry_run_writes_nothing(tmp_path):
    db = str(tmp_path / "db")
    runner = CliRunner()
    p1, p2, p3 = _patches(db, POPULATED)
    sent = []
    with p1, p2, p3, patch("therapy.cli.ets.send_telegram",
                           side_effect=lambda c, t: sent.append(t)):
        result = runner.invoke(termine, ["--db", db, "--dry-run"])
    assert result.exit_code == 0
    assert sent == []
    conn = store.init_db(db)
    assert store.select_open_ets_slots(conn) == []


def test_live_run_records_and_notifies(tmp_path):
    db = str(tmp_path / "db")
    runner = CliRunner()
    p1, p2, p3 = _patches(db, POPULATED)
    sent = []
    with p1, p2, p3, patch("therapy.cli.ets.send_telegram",
                           side_effect=lambda c, t: sent.append(t)):
        result = runner.invoke(termine, ["--db", db])
    assert result.exit_code == 0
    assert len(sent) == 1
    conn = store.init_db(db)
    assert len(store.select_open_ets_slots(conn)) == 1


def test_termine_json_output(tmp_path):
    db = str(tmp_path / "db")
    runner = CliRunner()
    p1, p2, p3 = _patches(db, POPULATED)
    with p1, p2, p3, patch("therapy.cli.ets.send_telegram", side_effect=lambda c, t: None):
        result = runner.invoke(termine, ["--db", db, "--dry-run", "--json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.output)
    assert data["dry_run"] is True
    assert len(data["open_slots"]) == 1
    assert data["open_slots"][0]["praxis_name"] == "Praxis Mueller"


def test_rejected_code_exits_nonzero(tmp_path):
    from therapy.ets.client import EtsError
    db = str(tmp_path / "db")
    runner = CliRunner()
    fake_client = SimpleNamespace(login=lambda cfg: (_ for _ in ()).throw(EtsError("rejected", status=401)))
    with patch("therapy.cli.ets.load_ets_config", return_value=ETS), \
         patch("therapy.cli.ets.load_telegram_config", return_value=TG), \
         patch("therapy.cli.ets.client", fake_client):
        result = runner.invoke(termine, ["--db", db])
    assert result.exit_code == 1
    assert "rejected" in result.output.lower() or "401" in result.output
