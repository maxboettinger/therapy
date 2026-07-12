from __future__ import annotations

import json

from click.testing import CliRunner

from therapy import store
from therapy.cli import cli
from therapy.models import Provider


def _seed(db: str) -> None:
    """Two providers (one emailable, one phone-only) so every read command has rows."""
    conn = store.init_db(db)
    store.upsert_providers(conn, [Provider.from_json({
        "id": "1", "anrede": "Frau", "titel": "Dr.", "name": "Behrens", "vorname": "Anna",
        "email": "behrens@example.de", "tel": "0341 111", "plz": "04103",
        "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
    })])
    store.upsert_providers(conn, [Provider.from_kvs({
        "anrede": "Herr", "name": "Albrecht", "vorname": "Bert", "tel": "0341 222",
        "plz": "04109", "strasse": "Nebenstr", "hausnummer": "2", "ort": "Leipzig",
    })])
    store.record(conn, "behrens@example.de", "Behrens", 1, "sent",
                 sent_message_id="<m-1@test.de>")
    store.log_call(conn, Provider.from_kvs({
        "anrede": "Herr", "name": "Albrecht", "vorname": "Bert", "plz": "04109",
        "strasse": "Nebenstr", "hausnummer": "2", "ort": "Leipzig"}).provider_uid,
        "reached_full")
    conn.close()


def _run_json(args: list[str], db: str):
    result = CliRunner().invoke(cli, [*args, "--db", db, "--json"])
    assert result.exit_code == 0, result.output
    return json.loads(result.output)


def test_status_json(tmp_path):
    db = str(tmp_path / "s.db"); _seed(db)
    data = _run_json(["status"], db)
    assert data["counts"]["providers"] == 2
    assert data["counts"]["sent"] == 1
    assert "by_source" in data and "phone" in data


def test_providers_json(tmp_path):
    db = str(tmp_path / "p.db"); _seed(db)
    data = _run_json(["providers", "--all"], db)
    assert isinstance(data, list) and len(data) == 2
    names = {p["name"] for p in data}
    assert names == {"Behrens", "Albrecht"}
    # No bulky blobs leak into the JSON.
    assert "raw" not in data[0] and "sources" not in data[0]


def test_log_json(tmp_path):
    db = str(tmp_path / "l.db"); _seed(db)
    data = _run_json(["log"], db)
    assert isinstance(data, list)
    assert data[0]["email"] == "behrens@example.de"
    assert data[0]["status"] == "sent"


def test_call_list_json(tmp_path):
    db = str(tmp_path / "cl.db"); _seed(db)
    data = _run_json(["call-list"], db)
    assert isinstance(data, list) and len(data) == 2
    assert {"provider_uid", "name", "tel"} <= set(data[0].keys())


def test_calls_json(tmp_path):
    db = str(tmp_path / "c.db"); _seed(db)
    data = _run_json(["calls"], db)
    assert isinstance(data, list) and data[0]["outcome"] == "reached_full"


def test_callable_json(tmp_path):
    db = str(tmp_path / "ca.db"); _seed(db)
    data = _run_json(["callable", "--day", "mon", "--at", "10:00"], db)
    assert set(data.keys()) == {"weekday", "time", "providers"}
    assert data["weekday"] == 0 and data["time"] == "10:00"


def test_responses_json_empty(tmp_path):
    db = str(tmp_path / "r.db"); _seed(db)
    data = _run_json(["responses"], db)
    assert data == []
