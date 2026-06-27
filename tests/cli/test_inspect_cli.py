from __future__ import annotations

from click.testing import CliRunner

from therapy.cli import cli
from therapy.models import Provider
from therapy.store import init_db, record, upsert_providers


def _seed(db):
    conn = init_db(str(db))
    upsert_providers(conn, [
        Provider.from_json({"id": "1", "anrede": "Frau", "name": "Behrens", "ort": "Leipzig", "email": "a@b.de"}),
        Provider.from_json({"id": "2", "anrede": "Herr", "name": "Müller", "ort": "Halle", "email": "c@d.de"}),
    ])
    record(conn, "a@b.de", "Behrens", 1, "sent")
    conn.close()


def test_status_counts(tmp_path):
    db = tmp_path / "s.db"
    _seed(db)
    result = CliRunner().invoke(cli, ["status", "--db", str(db)])
    assert result.exit_code == 0, result.output
    assert "Providers" in result.output
    # Status is rendered as a table; assert the Sent row carries the count of 1.
    sent_rows = [line for line in result.output.splitlines() if "Sent" in line]
    assert sent_rows and "1" in sent_rows[0], result.output


def test_log_filters_status(tmp_path):
    db = tmp_path / "s.db"
    _seed(db)
    result = CliRunner().invoke(cli, ["log", "--db", str(db), "--status", "sent"])
    assert result.exit_code == 0, result.output
    assert "a@b.de" in result.output


def test_providers_search(tmp_path):
    db = tmp_path / "s.db"
    _seed(db)
    result = CliRunner().invoke(cli, ["providers", "--db", str(db), "--search", "müll"])
    assert result.exit_code == 0, result.output
    assert "Müller" in result.output
    assert "Behrens" not in result.output
