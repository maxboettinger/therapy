import sqlite3

import pytest

from outreach import store
from outreach.migrate import migrate_contact_log

# Legacy schema: praxis_id was the (positional, now-unstable) primary key.
_OLD_SCHEMA = """
CREATE TABLE contact_log (
    praxis_id    INTEGER PRIMARY KEY,
    name         TEXT NOT NULL,
    email        TEXT NOT NULL,
    status       TEXT NOT NULL,
    error_msg    TEXT,
    contacted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def _make_old_db(path, rows):
    c = sqlite3.connect(str(path))
    c.execute(_OLD_SCHEMA)
    c.executemany(
        "INSERT INTO contact_log (praxis_id, name, email, status, contacted_at) "
        "VALUES (?, ?, ?, ?, ?)",
        rows,
    )
    c.commit()
    c.close()
    return str(path)


@pytest.fixture
def new_conn(tmp_path):
    c = store.init_db(str(tmp_path / "outreach.db"))
    yield c
    c.close()


def test_migrates_all_rows_keyed_by_email(tmp_path, new_conn):
    old = _make_old_db(tmp_path / "old.db", [
        (1, "Frau A", "a@b.de", "sent", "2026-06-01 10:00:00"),
        (90, "Frau Bastian", "bastian@b.de", "sent", "2026-06-02 11:00:00"),
    ])
    inserted = migrate_contact_log(old, new_conn)
    assert inserted == 2
    assert store.is_sent(new_conn, "a@b.de")[0] is True
    assert store.is_sent(new_conn, "bastian@b.de")[0] is True


def test_preserves_original_contacted_at(tmp_path, new_conn):
    old = _make_old_db(tmp_path / "old.db", [
        (1, "Frau A", "a@b.de", "sent", "2026-06-01 10:00:00"),
    ])
    migrate_contact_log(old, new_conn)
    at = new_conn.execute(
        "SELECT contacted_at FROM contact_log WHERE email='a@b.de'"
    ).fetchone()[0]
    assert at == "2026-06-01 10:00:00"


def test_collapses_duplicate_emails_to_one_row(tmp_path, new_conn):
    # A shared inbox contacted under two praxis_ids must become a single ledger row.
    old = _make_old_db(tmp_path / "old.db", [
        (22, "Frau Fischer", "praxis@fischer.de", "sent", "2026-06-01 10:00:00"),
        (23, "Frau Lohmann", "praxis@fischer.de", "sent", "2026-06-01 10:05:00"),
    ])
    migrate_contact_log(old, new_conn)
    count = new_conn.execute("SELECT COUNT(*) FROM contact_log").fetchone()[0]
    assert count == 1
    assert store.is_sent(new_conn, "praxis@fischer.de")[0] is True


def test_normalizes_email_case_on_migration(tmp_path, new_conn):
    old = _make_old_db(tmp_path / "old.db", [
        (1, "Frau A", "Praxis@Fischer.de", "sent", "2026-06-01 10:00:00"),
    ])
    migrate_contact_log(old, new_conn)
    assert store.is_sent(new_conn, "praxis@fischer.de")[0] is True


def test_is_idempotent(tmp_path, new_conn):
    old = _make_old_db(tmp_path / "old.db", [
        (1, "Frau A", "a@b.de", "sent", "2026-06-01 10:00:00"),
    ])
    migrate_contact_log(old, new_conn)
    second = migrate_contact_log(old, new_conn)
    assert second == 0
    assert new_conn.execute("SELECT COUNT(*) FROM contact_log").fetchone()[0] == 1


def test_does_not_overwrite_existing_newer_row(tmp_path, new_conn):
    # A send already recorded in the new DB must win over an old migrated row.
    store.record(new_conn, "a@b.de", "Frau A", 1, "sent")
    old = _make_old_db(tmp_path / "old.db", [
        (1, "Frau A", "a@b.de", "failed", "2026-06-01 10:00:00"),
    ])
    inserted = migrate_contact_log(old, new_conn)
    assert inserted == 0
    status = new_conn.execute(
        "SELECT status FROM contact_log WHERE email='a@b.de'"
    ).fetchone()[0]
    assert status == "sent"


def test_leaves_old_db_unchanged(tmp_path, new_conn):
    old = _make_old_db(tmp_path / "old.db", [
        (1, "Frau A", "a@b.de", "sent", "2026-06-01 10:00:00"),
    ])
    migrate_contact_log(old, new_conn)
    check = sqlite3.connect(old)
    count = check.execute("SELECT COUNT(*) FROM contact_log").fetchone()[0]
    check.close()
    assert count == 1
