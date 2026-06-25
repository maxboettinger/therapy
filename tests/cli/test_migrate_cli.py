from __future__ import annotations

import sqlite3

from click.testing import CliRunner

from therapy.cli import cli


def _legacy_db(path):
    conn = sqlite3.connect(str(path))
    conn.execute(
        "CREATE TABLE contact_log (praxis_id INTEGER, name TEXT, email TEXT, "
        "status TEXT, error_msg TEXT, contacted_at DATETIME)"
    )
    conn.execute(
        "INSERT INTO contact_log VALUES (5, 'Behrens', 'A@B.de', 'sent', NULL, '2026-01-01')"
    )
    conn.commit()
    conn.close()


def test_migrate_imports_legacy_rows(tmp_path):
    old = tmp_path / "old.db"
    new = tmp_path / "new.db"
    _legacy_db(old)
    result = CliRunner().invoke(cli, ["migrate", str(old), "--db", str(new)])
    assert result.exit_code == 0, result.output
    assert "Migrated 1 contact-log row(s)" in result.output
    conn = sqlite3.connect(str(new))
    assert conn.execute("SELECT email FROM contact_log").fetchone()[0] == "a@b.de"
    conn.close()
