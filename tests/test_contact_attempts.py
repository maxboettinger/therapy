from __future__ import annotations

import pytest

from therapy import store
from therapy.models import Provider


def _db(tmp_path):
    return store.init_db(str(tmp_path / "c.db"))


def _provider(conn, name, tel="0341 1", **ov):
    rec = {"id": None, "anrede": "Frau", "name": name, "vorname": ov.get("vorname", "A"),
           "tel": tel, "plz": "04103", "strasse": ov.get("strasse", "Hauptstr"),
           "hausnummer": ov.get("hausnummer", "1"), "ort": "Leipzig"}
    p = Provider.from_kvs(rec)
    store.upsert_providers(conn, [p])
    return p


def test_call_list_uncontacted_first_then_named(tmp_path):
    conn = _db(tmp_path)
    a = _provider(conn, "Behrens", hausnummer="1")
    _provider(conn, "Albrecht", hausnummer="2")
    store.log_call(conn, a.provider_uid, "no_answer")  # a is contacted
    rows = store.call_list_rows(conn)
    # uncontacted (Albrecht) first; contacted (Behrens) after, carrying its outcome
    assert rows[0]["name"] == "Albrecht" and rows[0]["last_outcome"] is None
    assert rows[-1]["name"] == "Behrens" and rows[-1]["last_outcome"] == "no_answer"
    only = store.call_list_rows(conn, uncontacted_only=True)
    assert [r["name"] for r in only] == ["Albrecht"]
    conn.close()


def test_phone_outcome_counts_uses_latest(tmp_path):
    conn = _db(tmp_path)
    a = _provider(conn, "Behrens")
    store.log_call(conn, a.provider_uid, "no_answer")
    store.log_call(conn, a.provider_uid, "reached_appointment")  # later wins
    assert store.phone_outcome_counts(conn) == {"reached_appointment": 1}
    conn.close()


def test_counts_with_and_without_phone(tmp_path):
    conn = _db(tmp_path)
    _provider(conn, "Behrens", tel="0341 1")
    _provider(conn, "NoPhone", tel="", hausnummer="9")
    assert store.status_counts(conn)["with_phone"] == 1
    assert store.status_counts(conn)["uncontacted_phone"] == 1
    conn.close()


def test_callable_targets_matches_name_and_phone_incl_phone_only(tmp_path):
    conn = _db(tmp_path)
    _provider(conn, "Behrens", tel="0341 2535847")
    assert [p.name for p in store.callable_targets(conn, "behrens")] == ["Behrens"]
    assert [p.name for p in store.callable_targets(conn, "2535847")] == ["Behrens"]
    conn.close()


def test_recent_attempts_orders_and_filters(tmp_path):
    conn = _db(tmp_path)
    a = _provider(conn, "Behrens")
    store.log_call(conn, a.provider_uid, "no_answer")
    store.log_call(conn, a.provider_uid, "reached_full")
    allrows = store.recent_attempts(conn)
    assert allrows[0]["outcome"] == "reached_full"  # newest first
    assert len(store.recent_attempts(conn, outcome="no_answer")) == 1
    conn.close()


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
