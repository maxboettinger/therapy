import json

from click.testing import CliRunner

from therapy.cli import cli
from therapy.store import init_db


def test_scrape_kvs_dry_run_makes_no_browser_call(monkeypatch):
    called = {"n": 0}

    def _boom(*a, **k):
        called["n"] += 1
        return []

    monkeypatch.setattr("therapy.cli.scrape_kvs.scrape_kvs", _boom)
    result = CliRunner().invoke(cli, ["scrape-kvs", "--plz", "04103", "--radius", "5", "--dry-run", "--no-db"])
    assert result.exit_code == 0, result.output
    assert called["n"] == 0


def test_scrape_kvs_writes_payload(tmp_path, monkeypatch):
    recs = [{"source": "kvs", "anrede": "Frau", "name": "Behrens", "vorname": "A",
             "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
             "tel": "0341 1"}]
    monkeypatch.setattr("therapy.cli.scrape_kvs.scrape_kvs", lambda *a, **k: recs)
    out = tmp_path / "kvs.json"
    result = CliRunner().invoke(
        cli, ["scrape-kvs", "--plz", "04103", "--radius", "5", "--out", str(out), "--no-db"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["source"] == "kvs"
    assert len(payload["providers"]) == 1


def test_scrape_kvs_imports_into_db_by_default(tmp_path, monkeypatch):
    recs = [{"source": "kvs", "anrede": "Frau", "name": "Behrens", "vorname": "A",
             "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
             "tel": "0341 1"}]
    monkeypatch.setattr("therapy.cli.scrape_kvs.scrape_kvs", lambda *a, **k: recs)
    out = tmp_path / "kvs.json"
    db = tmp_path / "out.db"
    result = CliRunner().invoke(
        cli, ["scrape-kvs", "--plz", "04103", "--radius", "5", "--out", str(out), "--db", str(db)]
    )
    assert result.exit_code == 0, result.output
    assert "catalogue updated" in result.output
    conn = init_db(str(db))
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    conn.close()


def test_scrape_kvs_no_db_does_not_create_db(tmp_path, monkeypatch):
    recs = [{"source": "kvs", "anrede": "Frau", "name": "Behrens", "vorname": "A",
             "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
             "tel": "0341 1"}]
    monkeypatch.setattr("therapy.cli.scrape_kvs.scrape_kvs", lambda *a, **k: recs)
    out = tmp_path / "kvs.json"
    db = tmp_path / "out.db"
    result = CliRunner().invoke(
        cli, ["scrape-kvs", "--plz", "04103", "--radius", "5",
              "--out", str(out), "--db", str(db), "--no-db"]
    )
    assert result.exit_code == 0, result.output
    assert not db.exists()
