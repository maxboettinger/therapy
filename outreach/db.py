from __future__ import annotations

import sqlite3

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS contact_log (
    praxis_id    INTEGER PRIMARY KEY,
    name         TEXT NOT NULL,
    email        TEXT NOT NULL,
    status       TEXT NOT NULL,
    error_msg    TEXT,
    contacted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(_CREATE_TABLE)
    conn.commit()
    return conn


def is_sent(conn: sqlite3.Connection, praxis_id: int) -> tuple[bool, str | None]:
    row = conn.execute(
        "SELECT contacted_at FROM contact_log WHERE praxis_id=? AND status='sent'",
        (praxis_id,),
    ).fetchone()
    if row:
        return True, row[0]
    return False, None


def record(
    conn: sqlite3.Connection,
    praxis_id: int,
    name: str,
    email: str,
    status: str,
    error_msg: str | None = None,
) -> None:
    conn.execute(
        """INSERT OR REPLACE INTO contact_log
           (praxis_id, name, email, status, error_msg, contacted_at)
           VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        (praxis_id, name, email, status, error_msg),
    )
    conn.commit()
