from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

from click.testing import CliRunner

from therapy.cli import cli


def _env(tmp_path):
    return {
        "ETS_CODE": "C", "ETS_PLZ": "04103", "ETS_LEISTUNGEN": "G601", "ETS_RADIUS": "10",
        "TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "c",
        "PATIENT_FIRST_NAME": "Max", "PATIENT_LAST_NAME": "Muster",
        "PATIENT_BIRTHDATE": "01.01.1990", "PATIENT_INSURANCE": "TK",
        "PATIENT_INSURANCE_NUMBER": "A1", "PATIENT_PHONE": "0341",
        "PATIENT_EMAIL": "m@e.de", "PATIENT_STREET": "Str 1",
        "PATIENT_PLZ": "04103", "PATIENT_CITY": "Leipzig",
        "OUTREACH_DB": str(tmp_path / "t.db"),
    }


def _fake_client():
    return SimpleNamespace(
        login=lambda cfg, **kw: {},
        search=lambda cfg, **kw: {"praxen": {}},
        status=lambda cfg, **kw: "Sie haben bisher noch keine Termine gebucht",
    )


def test_autobook_dry_run_invokes_no_pi(tmp_path, monkeypatch):
    for k, v in _env(tmp_path).items():
        monkeypatch.setenv(k, v)

    called = []
    with patch("therapy.cli.autobook.client", _fake_client()), \
         patch("therapy.cli.autobook.run_pi", lambda *a, **k: called.append(1)):
        result = CliRunner().invoke(cli, ["autobook", "--dry-run"])

    assert result.exit_code == 0, result.output
    assert called == []  # pi never invoked in dry-run


def test_autobook_disabled_skips(tmp_path, monkeypatch):
    for k, v in _env(tmp_path).items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("AUTOBOOK_ENABLED", "false")

    called = []
    with patch("therapy.cli.autobook.run_pi", lambda *a, **k: called.append(1)):
        result = CliRunner().invoke(cli, ["autobook"])

    assert result.exit_code == 0, result.output
    assert called == []


def test_autobook_ets_error_exits_nonzero(tmp_path, monkeypatch):
    from therapy.ets.client import EtsError
    for k, v in _env(tmp_path).items():
        monkeypatch.setenv(k, v)

    fake_client = SimpleNamespace(
        login=lambda cfg, **kw: (_ for _ in ()).throw(EtsError("rejected", status=401)),
    )
    with patch("therapy.cli.autobook.client", fake_client):
        result = CliRunner().invoke(cli, ["autobook", "--dry-run"])

    assert result.exit_code == 1
    assert "rejected" in result.output.lower() or "401" in result.output
