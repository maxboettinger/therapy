from __future__ import annotations

import sqlite3

from outreach.store import normalize_email


def migrate_contact_log(old_db_path: str, conn: sqlite3.Connection) -> int:
    """Copy send history from a legacy ``contact_log.db`` into the new database.

    The legacy table was keyed on the positional ``praxis_id``; the new ledger is keyed on
    the (normalized) email address, the only identifier stable across re-scrapes. Each old
    row is re-keyed by email and copied with ``INSERT OR IGNORE``, so the migration is
    idempotent, collapses a shared inbox contacted under several praxis_ids into one row,
    and never clobbers a fresher send already recorded in the new database. The original
    ``contacted_at`` and the old ``praxis_id`` (informational) are carried over. Returns the
    number of rows actually inserted.

    The old database is opened **read-only** and never modified. This must run before any
    sending so the ``is_sent`` gate already knows every address contacted under the old
    pipeline — guaranteeing no one is emailed twice.
    """
    source = sqlite3.connect(f"file:{old_db_path}?mode=ro", uri=True)
    try:
        old_rows = source.execute(
            "SELECT praxis_id, name, email, status, error_msg, contacted_at "
            "FROM contact_log"
        ).fetchall()
    finally:
        source.close()

    rows = [
        (normalize_email(email), praxis_id, name, status, error_msg, contacted_at)
        for praxis_id, name, email, status, error_msg, contacted_at in old_rows
    ]

    before = conn.total_changes
    conn.executemany(
        """INSERT OR IGNORE INTO contact_log
           (email, praxis_id, name, status, error_msg, contacted_at)
           VALUES (?, ?, ?, ?, ?, ?)""",
        rows,
    )
    conn.commit()
    return conn.total_changes - before
