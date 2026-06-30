from __future__ import annotations

from therapy import store


def _conn(tmp_path):
    return store.init_db(str(tmp_path / "outreach.db"))


def test_new_slot_returns_true_then_false_when_seen_again(tmp_path):
    conn = _conn(tmp_path)
    args = dict(slot_uid="abc123", praxis_name="Praxis A", bsnr="123456789",
                slot_datetime="2026-07-02T10:00", termin_typ="PRAESENZTERMIN", raw_json="{}")
    assert store.upsert_ets_slot(conn, **args) is True   # first sighting = new
    assert store.upsert_ets_slot(conn, **args) is False  # still open = not new


def test_gone_then_reappear_counts_as_new(tmp_path):
    conn = _conn(tmp_path)
    args = dict(slot_uid="abc123", praxis_name="Praxis A", bsnr=None,
                slot_datetime="2026-07-02T10:00", termin_typ=None, raw_json="{}")
    store.upsert_ets_slot(conn, **args)
    assert store.mark_ets_slots_gone(conn, open_uids=set()) == 1   # vanished
    assert store.upsert_ets_slot(conn, **args) is True             # reappeared = new again


def test_mark_gone_only_touches_absent_open_slots(tmp_path):
    conn = _conn(tmp_path)
    common = dict(praxis_name="P", bsnr=None, slot_datetime=None, termin_typ=None, raw_json="{}")
    store.upsert_ets_slot(conn, slot_uid="keep", **common)
    store.upsert_ets_slot(conn, slot_uid="drop", **common)
    assert store.mark_ets_slots_gone(conn, open_uids={"keep"}) == 1
    open_uids = {r["slot_uid"] for r in store.select_open_ets_slots(conn)}
    assert open_uids == {"keep"}


def test_notified_stamp_is_set(tmp_path):
    conn = _conn(tmp_path)
    store.upsert_ets_slot(conn, slot_uid="x", praxis_name="P", bsnr=None,
                          slot_datetime=None, termin_typ=None, raw_json="{}")
    store.mark_ets_slot_notified(conn, "x")
    row = store.select_open_ets_slots(conn)[0]
    assert row["notified_at"] is not None


def test_select_unnotified_open_ets_slots(tmp_path):
    conn = _conn(tmp_path)
    common = dict(praxis_name="P", bsnr=None, slot_datetime=None, termin_typ=None, raw_json="{}")
    store.upsert_ets_slot(conn, slot_uid="notified", **common)
    store.upsert_ets_slot(conn, slot_uid="unnotified", **common)
    store.upsert_ets_slot(conn, slot_uid="gone", **common)

    store.mark_ets_slot_notified(conn, "notified")
    # mark "gone" slot as gone (remove from open set)
    store.mark_ets_slots_gone(conn, open_uids={"notified", "unnotified"})

    rows = store.select_unnotified_open_ets_slots(conn)
    uids = {r["slot_uid"] for r in rows}
    assert uids == {"unnotified"}  # notified is excluded; gone is excluded
