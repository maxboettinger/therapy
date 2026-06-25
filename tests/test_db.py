import sqlite3
import pytest
from outreach.db import init_db, is_sent, record


@pytest.fixture
def conn(tmp_path):
    db_path = str(tmp_path / "test.db")
    connection = init_db(db_path)
    yield connection
    connection.close()


def test_init_db_creates_table(conn):
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='contact_log'"
    )
    assert cursor.fetchone() is not None


def test_is_sent_returns_false_for_unknown_provider(conn):
    sent, contacted_at = is_sent(conn, praxis_id=999)
    assert sent is False
    assert contacted_at is None


def test_record_sent_and_is_sent_returns_true(conn):
    record(conn, praxis_id=1, name="Frau Müller", email="m@test.de", status="sent")
    sent, contacted_at = is_sent(conn, praxis_id=1)
    assert sent is True
    assert contacted_at is not None


def test_is_sent_returns_false_for_failed_status(conn):
    record(conn, praxis_id=2, name="Herr Meier", email="meier@test.de",
           status="failed", error_msg="connection refused")
    sent, contacted_at = is_sent(conn, praxis_id=2)
    assert sent is False
    assert contacted_at is None


def test_record_failed_then_sent_upserts_correctly(conn):
    # First attempt fails
    record(conn, praxis_id=3, name="Frau Test", email="t@test.de",
           status="failed", error_msg="timeout")
    assert is_sent(conn, praxis_id=3)[0] is False

    # Second attempt succeeds — upsert replaces the failed record
    record(conn, praxis_id=3, name="Frau Test", email="t@test.de", status="sent")
    assert is_sent(conn, praxis_id=3)[0] is True


def test_record_sent_stores_all_fields(conn):
    record(conn, praxis_id=4, name="Herr Dr. Braun", email="braun@test.de", status="sent")
    row = conn.execute(
        "SELECT praxis_id, name, email, status, error_msg FROM contact_log WHERE praxis_id=4"
    ).fetchone()
    assert row == (4, "Herr Dr. Braun", "braun@test.de", "sent", None)
