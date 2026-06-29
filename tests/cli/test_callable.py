from click.testing import CliRunner

from therapy.cli import cli


def test_callable_with_explicit_day_and_time(tmp_path):
    from therapy import store
    from therapy.models import Provider
    db = str(tmp_path / "e.db")
    conn = store.init_db(db)
    store.upsert_providers(conn, [Provider.from_json({
        "id": "1", "anrede": "Frau", "name": "Behrens", "vorname": "A", "tel": "0341 1",
        "plz": "04103", "ort": "Leipzig",
        "tsz": [{"d": "2026-06-29", "typTsz": [
            {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]}]}]})])
    conn.close()
    r = CliRunner().invoke(cli, ["callable", "--db", db, "--day", "mon", "--at", "12:30"])
    assert r.exit_code == 0, r.output
    assert "Behrens" in r.output and "0341 1" in r.output


def test_callable_no_matches_is_friendly(tmp_path):
    from therapy import store
    store.init_db(str(tmp_path / "f.db")).close()
    r = CliRunner().invoke(cli, ["callable", "--db", str(tmp_path / "f.db"),
                                 "--day", "sun", "--at", "03:00"])
    assert r.exit_code == 0
    assert "no providers" in r.output.lower()


def test_callable_rejects_invalid_at_time(tmp_path):
    from therapy import store
    store.init_db(str(tmp_path / "g.db")).close()
    # Non-HH:MM format
    r = CliRunner().invoke(cli, ["callable", "--db", str(tmp_path / "g.db"),
                                 "--day", "mon", "--at", "9am"])
    assert r.exit_code != 0
    assert "invalid" in r.output.lower() or "bad" in r.output.lower() or "error" in r.output.lower()

    # Out-of-range hour
    r2 = CliRunner().invoke(cli, ["callable", "--db", str(tmp_path / "g.db"),
                                  "--day", "mon", "--at", "25:00"])
    assert r2.exit_code != 0
    assert "invalid" in r2.output.lower() or "bad" in r2.output.lower() or "error" in r2.output.lower()
