from __future__ import annotations

from click.testing import CliRunner

from therapy import store
from therapy.cli import cli
from therapy.models import Provider


def _seed(db, *names):
    conn = store.init_db(db)
    for i, n in enumerate(names):
        store.upsert_providers(conn, [Provider.from_kvs({
            "anrede": "Frau", "name": n, "vorname": "A", "tel": f"0341 {i}",
            "plz": "04103", "strasse": "S", "hausnummer": str(i), "ort": "Leipzig"})])
    conn.close()


def test_log_call_single_match_logs(tmp_path):
    db = str(tmp_path / "a.db"); _seed(db, "Behrens")
    r = CliRunner().invoke(cli, ["log-call", "behrens", "--outcome", "reached_full",
                                 "--note", "voll", "--db", db])
    assert r.exit_code == 0, r.output
    conn = store.init_db(db)
    row = conn.execute("SELECT outcome, note FROM contact_attempts").fetchone()
    assert row["outcome"] == "reached_full" and row["note"] == "voll"
    conn.close()


def test_log_call_disambiguates_multiple(tmp_path):
    db = str(tmp_path / "b.db"); _seed(db, "Mueller", "Muellerow")
    # callable_targets orders by name ascending: Mueller=#1, Muellerow=#2
    # input "2" selects Muellerow
    r = CliRunner().invoke(cli, ["log-call", "muelle", "--outcome", "no_answer", "--db", db],
                           input="2\n")
    assert r.exit_code == 0, r.output
    conn = store.init_db(db)
    # Exactly one row logged
    assert conn.execute("SELECT COUNT(*) FROM contact_attempts").fetchone()[0] == 1
    # The logged row must be for the 2nd match (Muellerow), not Mueller
    expected_uid = conn.execute(
        "SELECT provider_uid FROM providers WHERE name='Muellerow'"
    ).fetchone()["provider_uid"]
    row = conn.execute("SELECT provider_uid, outcome FROM contact_attempts").fetchone()
    assert row["provider_uid"] == expected_uid
    assert row["outcome"] == "no_answer"
    conn.close()


def test_log_call_no_match_errors(tmp_path):
    db = str(tmp_path / "c.db"); _seed(db, "Behrens")
    r = CliRunner().invoke(cli, ["log-call", "zzz", "--outcome", "no_answer", "--db", db])
    assert r.exit_code == 1
    assert "no provider" in r.output.lower()
