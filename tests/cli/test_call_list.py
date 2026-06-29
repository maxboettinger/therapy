from click.testing import CliRunner

from therapy import store
from therapy.cli import cli
from therapy.models import Provider


def _seed(db):
    conn = store.init_db(db)
    for i, n in enumerate(["Behrens", "Albrecht"]):
        store.upsert_providers(conn, [Provider.from_kvs({
            "anrede": "Frau", "name": n, "vorname": "A", "tel": f"0341 {i}",
            "plz": "04103", "strasse": "S", "hausnummer": str(i), "ort": "Leipzig"})])
    store.log_call(conn, Provider.from_kvs({
        "anrede": "Frau", "name": "Behrens", "vorname": "A", "plz": "04103",
        "strasse": "S", "hausnummer": "0", "ort": "Leipzig"}).provider_uid, "reached_full")
    conn.close()


def test_call_list_shows_worklist(tmp_path):
    db = str(tmp_path / "a.db"); _seed(db)
    r = CliRunner().invoke(cli, ["call-list", "--db", db])
    assert r.exit_code == 0, r.output
    assert "Albrecht" in r.output and "Behrens" in r.output


def test_call_list_uncontacted_filter(tmp_path):
    db = str(tmp_path / "b.db"); _seed(db)
    r = CliRunner().invoke(cli, ["call-list", "--uncontacted", "--db", db])
    assert r.exit_code == 0
    assert "Albrecht" in r.output and "Behrens" not in r.output


def test_calls_view_lists_attempts(tmp_path):
    db = str(tmp_path / "c.db"); _seed(db)
    r = CliRunner().invoke(cli, ["calls", "--db", db])
    assert r.exit_code == 0
    assert "reached_full" in r.output or "reached full" in r.output
