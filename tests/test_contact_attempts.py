import pytest

from therapy import store


def _db(tmp_path):
    return store.init_db(str(tmp_path / "c.db"))


def test_log_call_inserts_attempt(tmp_path):
    conn = _db(tmp_path)
    store.log_call(conn, "uid1", "reached_appointment", note="intake 7 July")
    row = conn.execute("SELECT * FROM contact_attempts").fetchone()
    assert row["provider_uid"] == "uid1"
    assert row["channel"] == "phone"
    assert row["outcome"] == "reached_appointment"
    assert row["note"] == "intake 7 July"
    assert row["attempted_at"]  # default timestamp set
    conn.close()


def test_log_call_rejects_unknown_outcome(tmp_path):
    conn = _db(tmp_path)
    with pytest.raises(ValueError):
        store.log_call(conn, "uid1", "not_a_real_outcome")
    conn.close()


def test_phone_outcomes_set():
    assert store.PHONE_OUTCOMES == (
        "no_answer", "voicemail_left", "reached_appointment", "reached_waitlist",
        "reached_full", "reached_declined", "reached_callback",
    )
