import datetime as _dt
import json as _json

import pytest

from therapy import store
from therapy.models import Provider
from therapy.availability import Slot


def _provider(praxis_id, email="", name=None, **overrides):
    rec = {
        "id": str(praxis_id),
        "anrede": "Frau",
        "titel": "Dr.",
        "vorname": "A",
        "name": name or f"Name{praxis_id}",
        "namezusatz": "",
        "geschlecht": "F",
        "email": email,
        "tel": "030 1",
        "fax": "",
        "handy": "",
        "web": "",
        "strasse": "Hauptstr",
        "hausnummer": "1",
        "plz": "04103",
        "ort": "Leipzig",
        "lat": 51.0,
        "lon": 12.0,
        "distance": int(praxis_id),
        "geoeffnet": "OPEN",
        "fg": [{"key": "12", "value": "Psychotherapie"}],
        "psy": [],
        "tsz": [],
    }
    rec.update(overrides)
    return Provider.from_json(rec)


def test_init_db_creates_both_tables(conn):
    names = {
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    assert {"providers", "contact_log"} <= names


def test_upsert_inserts_providers(conn):
    store.upsert_providers(conn, [_provider(1, email="a@b.de"), _provider(2)])
    count = conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0]
    assert count == 2


def test_upsert_preserves_first_seen_at_and_updates_fields(conn):
    store.upsert_providers(conn, [_provider(1, email="old@b.de")])
    first_seen = conn.execute(
        "SELECT first_seen_at FROM providers WHERE praxis_id=1"
    ).fetchone()[0]

    store.upsert_providers(conn, [_provider(1, email="new@b.de")])
    row = conn.execute(
        "SELECT email, first_seen_at FROM providers WHERE praxis_id=1"
    ).fetchone()
    assert row[0] == "new@b.de"
    assert row[1] == first_seen
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1


def test_upsert_never_deletes_absent_providers(conn):
    store.upsert_providers(conn, [_provider(1), _provider(2)])
    # A later sync that omits provider 2 must NOT remove it.
    store.upsert_providers(conn, [_provider(1)])
    ids = {r[0] for r in conn.execute("SELECT praxis_id FROM providers")}
    assert ids == {1, 2}


def test_emailable_filters_blank_email(conn):
    store.upsert_providers(conn, [_provider(1, email="a@b.de"), _provider(2, email="")])
    providers = store.emailable_providers(conn)
    assert [p.praxis_id for p in providers] == [1]


def test_emailable_dedupes_shared_inbox_keeping_lowest_id(conn):
    store.upsert_providers(conn, [
        _provider(23, email="praxis@fischer.de"),
        _provider(22, email="praxis@fischer.de"),
        _provider(5, email="meier@test.de"),
    ])
    providers = store.emailable_providers(conn)
    assert [p.praxis_id for p in providers] == [5, 22]


def test_emailable_dedup_is_case_insensitive(conn):
    store.upsert_providers(conn, [
        _provider(1, email="Praxis@Fischer.de"),
        _provider(2, email="praxis@fischer.de"),
    ])
    assert len(store.emailable_providers(conn)) == 1


def test_emailable_returns_provider_objects_with_salutation(conn):
    store.upsert_providers(conn, [_provider(1, email="a@b.de", name="Behrens")])
    p = store.emailable_providers(conn)[0]
    assert isinstance(p, Provider)
    assert p.salutation == "Sehr geehrte Frau Dr. Behrens,"


# The contact log is keyed on email — the only identifier stable across re-scrapes,
# since the 116117 `id`/praxis_id is positional and renumbers when results change.

def test_is_sent_false_for_unknown(conn):
    sent, at = store.is_sent(conn, "nobody@b.de")
    assert sent is False and at is None


def test_record_sent_then_is_sent_true(conn):
    store.record(conn, "m@b.de", "Frau Müller", 1, "sent")
    sent, at = store.is_sent(conn, "m@b.de")
    assert sent is True and at is not None


def test_is_sent_is_case_insensitive_on_email(conn):
    store.record(conn, "Praxis@B.de", "Frau Müller", 1, "sent")
    assert store.is_sent(conn, "praxis@b.de")[0] is True


def test_is_sent_false_for_failed(conn):
    store.record(conn, "x@b.de", "Herr Meier", 2, "failed", "boom")
    assert store.is_sent(conn, "x@b.de")[0] is False


def test_record_failed_then_sent_upserts(conn):
    store.record(conn, "t@b.de", "Frau T", 3, "failed", "timeout")
    assert store.is_sent(conn, "t@b.de")[0] is False
    store.record(conn, "t@b.de", "Frau T", 3, "sent")
    assert store.is_sent(conn, "t@b.de")[0] is True


from therapy.store import (
    record,
    recent_contacts,
    search_providers,
    status_counts,
)


def test_inspection_queries(conn):
    providers = [
        Provider.from_json({"id": "1", "anrede": "Frau", "name": "Behrens", "ort": "Leipzig", "email": "a@b.de"}),
        Provider.from_json({"id": "2", "anrede": "Herr", "name": "Müller", "ort": "Halle", "email": ""}),
    ]
    store.upsert_providers(conn, providers)

    assert status_counts(conn)["providers"] == 2
    assert len(search_providers(conn, emailable_only=True)) == 1
    assert len(search_providers(conn, search="müll", emailable_only=False)) == 1
    assert search_providers(conn, search="zzz", emailable_only=False) == []

    record(conn, "a@b.de", "Behrens", 1, "sent")
    record(conn, "x@y.de", "Other", 9, "failed", "bounce")
    assert status_counts(conn)["sent"] == 1
    assert status_counts(conn)["failed"] == 1
    rows = recent_contacts(conn, limit=5)
    assert len(rows) == 2
    assert recent_contacts(conn, status="failed")[0]["email"] == "x@y.de"


def _aware(year, month, day, hour=12):
    return _dt.datetime(year, month, day, hour, tzinfo=_dt.timezone.utc)


def test_init_db_adds_response_columns_and_table(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(contact_log)")}
    assert "sent_message_id" in cols
    assert "response_status" in cols
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "responses" in tables


def test_record_persists_sent_message_id(conn):
    store.record(conn, "a@b.de", "Name", 1, "sent", sent_message_id="<mid-1@x.de>")
    row = conn.execute("SELECT sent_message_id, response_status FROM contact_log WHERE email='a@b.de'").fetchone()
    assert row["sent_message_id"] == "<mid-1@x.de>"
    assert row["response_status"] == "unchecked"


def test_record_response_is_idempotent(conn):
    store.record(conn, "a@b.de", "Name", 1, "sent")
    kwargs = dict(
        contact_email="a@b.de", reply_message_id="<r1@x.de>", folder="INBOX",
        from_addr="a@b.de", subject="Re: Anfrage", received_at=_aware(2026, 6, 27),
        body_text="Wir haben leider keinen Platz.", matched_via="address",
    )
    assert store.record_response(conn, **kwargs) is True
    assert store.record_response(conn, **kwargs) is False
    count = conn.execute("SELECT COUNT(*) FROM responses").fetchone()[0]
    assert count == 1


def test_recompute_response_statuses(conn):
    store.record(conn, "has@b.de", "H", 1, "sent")
    store.record(conn, "none@b.de", "N", 2, "sent")
    store.record_response(
        conn, contact_email="has@b.de", reply_message_id="<r@x.de>", folder="INBOX",
        from_addr="has@b.de", subject="Re", received_at=_aware(2026, 6, 27),
        body_text="ja", matched_via="header",
    )
    store.recompute_response_statuses(conn)
    statuses = dict(conn.execute("SELECT email, response_status FROM contact_log"))
    assert statuses["has@b.de"] == "response_found"
    assert statuses["none@b.de"] == "none_found"


def test_upsert_merges_kvs_into_existing_116117_by_uid(conn):
    """Separate upsert calls accumulate sources rather than overwriting (Fix 1)."""
    p116 = Provider.from_json({
        "id": "1", "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "email": "a@x.de", "tel": "", "plz": "04103", "strasse": "Hauptstr",
        "hausnummer": "1", "ort": "Leipzig", "lat": 51.0, "lon": 12.0,
    })
    pkvs = Provider.from_kvs({
        "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
        "tel": "0341 999", "leistungen": ["VT Erwachsene"],
    })
    assert p116.provider_uid == pkvs.provider_uid
    store.upsert_providers(conn, [p116])
    store.upsert_providers(conn, [pkvs])
    row = conn.execute("SELECT * FROM providers").fetchone()
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    # Sources accumulate across separate calls (new behavior after Fix 1)
    assert set(row["source"].split(",")) == {"116117", "kvs"}
    assert set(_json.loads(row["sources_json"])) == {"116117", "kvs"}
    assert row["email"] == "a@x.de"        # kept from 116117 (KVS has none)
    assert row["tel"] == "0341 999"        # filled from KVS (116117 had none)


def test_upsert_accumulates_sources_across_separate_calls(conn):
    """Sources, email, tel, and rich 116117 fields survive a later KVS upsert."""
    p116 = Provider.from_json({
        "id": "1", "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "email": "a@x.de", "tel": "", "plz": "04103", "strasse": "Hauptstr",
        "hausnummer": "1", "ort": "Leipzig", "lat": 51.0, "lon": 12.0,
        "fg": [{"key": "12", "value": "Psychotherapie"}], "psy": [], "tsz": [],
        "geoeffnet": "OPEN",
    })
    pkvs = Provider.from_kvs({
        "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
        "tel": "0341 999", "leistungen": ["VT Erwachsene"],
    })
    assert p116.provider_uid == pkvs.provider_uid

    store.upsert_providers(conn, [p116])
    store.upsert_providers(conn, [pkvs])

    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    row = conn.execute("SELECT * FROM providers").fetchone()

    # Sources accumulated from both separate calls
    assert set(row["source"].split(",")) == {"116117", "kvs"}
    assert set(_json.loads(row["sources_json"])) == {"116117", "kvs"}

    # Email kept from 116117 (KVS has none)
    assert row["email"] == "a@x.de"

    # Tel filled from KVS (116117 had none)
    assert row["tel"] == "0341 999"

    # Richer 116117 fachgebiete preserved (KVS has empty list)
    fachgebiete = _json.loads(row["fachgebiete"])
    assert len(fachgebiete) >= 1
    assert any(f.get("value") == "Psychotherapie" for f in fachgebiete)


def test_upsert_source_accumulation_is_idempotent(conn):
    """Upserting the same provider twice keeps source/sources_json unchanged."""
    p116 = Provider.from_json({
        "id": "1", "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "email": "a@x.de", "tel": "", "plz": "04103", "strasse": "Hauptstr",
        "hausnummer": "1", "ort": "Leipzig", "lat": 51.0, "lon": 12.0,
    })

    store.upsert_providers(conn, [p116])
    store.upsert_providers(conn, [p116])  # identical second call

    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    row = conn.execute("SELECT * FROM providers").fetchone()
    # Source not duplicated
    assert row["source"] == "116117"
    assert set(_json.loads(row["sources_json"])) == {"116117"}


def test_store_analysis_and_search(conn):
    store.record(conn, "a@b.de", "Name", 1, "sent")
    store.record_response(
        conn, contact_email="a@b.de", reply_message_id="<r1@x.de>", folder="INBOX",
        from_addr="a@b.de", subject="Re", received_at=_aware(2026, 6, 27),
        body_text="Kein Platz, Warteliste 3 Monate.", matched_via="address",
    )
    rid = conn.execute("SELECT id FROM responses").fetchone()["id"]
    assert len(store.unanalyzed_responses(conn)) == 1
    store.store_analysis(
        conn, rid, model="m", analysis_json='{"outcome":"declined"}',
        outcome="declined", accepting_new_patients=False, appointment_offered=False,
        contact_method=None, phone_number=None, phone_call_times=None, waitlist=True,
        waitlist_estimate="ca. 3 Monate", decline_reason="keine Kapazitaet",
        requires_action=False, next_step=None, language="de",
        summary="Absage, kein freier Termin", relevant_excerpt="Kein Platz", confidence="high",
    )
    assert store.unanalyzed_responses(conn) == []
    assert store.status_counts(conn)["analyzed"] == 1
    declined = store.search_responses(conn, outcome="declined")
    assert len(declined) == 1
    assert store.search_responses(conn, search="warteliste") == []  # searches metadata, not body
    assert len(store.search_responses(conn, search="absage")) == 1  # summary match


def test_replace_availability_is_idempotent_and_per_source(conn):
    uid = "abc123"
    store.replace_availability(conn, uid, "116117", [Slot("telephone", 0, "12:00", "13:00")])
    store.replace_availability(conn, uid, "kvs", [Slot("telephone", 2, "09:00", "10:00")])
    # re-running the same source slice does not duplicate or touch the other source
    store.replace_availability(conn, uid, "116117", [Slot("telephone", 0, "12:00", "13:00")])
    rows = conn.execute(
        "SELECT kind,weekday,start,end,source FROM availability WHERE provider_uid=? "
        "ORDER BY source, weekday", (uid,)
    ).fetchall()
    assert [tuple(r) for r in rows] == [
        ("telephone", 0, "12:00", "13:00", "116117"),
        ("telephone", 2, "09:00", "10:00", "kvs"),
    ]


def test_upsert_populates_availability(conn):
    p = Provider.from_json({
        "id": "1", "anrede": "Frau", "name": "Behrens", "vorname": "A", "plz": "04103",
        "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
        "tsz": [{"d": "2026-06-29", "typTsz": [
            {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]}]}],
    })
    store.upsert_providers(conn, [p])
    rows = conn.execute(
        "SELECT kind,weekday,start,end,source FROM availability WHERE provider_uid=?",
        (p.provider_uid,)).fetchall()
    assert ("telephone", 0, "12:00", "13:00", "116117") in [tuple(r) for r in rows]


def test_callable_returns_only_matching_telephone_slots(conn):
    p = Provider.from_json({
        "id": "1", "anrede": "Frau", "name": "Behrens", "vorname": "A", "tel": "0341 1",
        "plz": "04103", "ort": "Leipzig",
        "tsz": [{"d": "2026-06-29", "typTsz": [   # Monday telephone 12:00-13:00
            {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]},
            {"typ": "01", "sprechzeiten": [{"z": "09:00 - 11:00"}]},  # office, must NOT match
        ]}]})
    store.upsert_providers(conn, [p])
    # Monday 12:30 -> the telephone slot matches; office hours never count.
    hits = store.callable_providers(conn, weekday=0, time_hhmm="12:30")
    assert len(hits) == 1 and hits[0]["tel"] == "0341 1" and hits[0]["start"] == "12:00"
    # Monday 09:30 is within office hours but not a telephone window -> no hit.
    assert store.callable_providers(conn, weekday=0, time_hhmm="09:30") == []
    # Tuesday -> no hit.
    assert store.callable_providers(conn, weekday=1, time_hhmm="12:30") == []


def test_callable_providers_picks_earliest_start_with_overlapping_slots(conn):
    """Two overlapping telephone slots covering the query time → only one row, earliest start."""
    p = Provider.from_json({
        "id": "1", "anrede": "Frau", "name": "Behrens", "vorname": "A", "tel": "0341 1",
        "plz": "04103", "ort": "Leipzig",
    })
    store.upsert_providers(conn, [p])
    # Insert two overlapping Monday telephone slots that both cover 12:30.
    # Slot A: 12:00-14:00 (later start); Slot B: 10:00-13:00 (earlier start — must win).
    store.replace_availability(conn, p.provider_uid, "116117", [
        Slot("telephone", 0, "12:00", "14:00"),
        Slot("telephone", 0, "10:00", "13:00"),
    ])
    hits = store.callable_providers(conn, weekday=0, time_hhmm="12:30")
    assert len(hits) == 1, f"Expected exactly 1 row, got {len(hits)}"
    assert hits[0]["start"] == "10:00", (
        f"Expected earliest start '10:00', got '{hits[0]['start']}'"
    )


def test_cross_source_availability_merge(conn):
    """A 116117 provider and a same-uid KVS provider both contribute availability slots."""
    # 116117 provider with a typ-07 telephone window on Monday
    p116 = Provider.from_json({
        "id": "1", "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
        "tsz": [{"d": "2026-06-29", "typTsz": [
            {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]}
        ]}],
    })
    # KVS provider with the same uid (same name/address) and a phone_hours_raw block
    pkvs = Provider.from_kvs({
        "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
        "phone_hours_raw": "Mittwoch 09:00-10:00 Uhr",
        "consultation_raw": "",
        "appointment_only": False,
    })
    assert p116.provider_uid == pkvs.provider_uid

    store.upsert_providers(conn, [p116])
    store.upsert_providers(conn, [pkvs])

    rows = conn.execute(
        "SELECT kind, weekday, source FROM availability WHERE provider_uid=? AND kind='telephone'",
        (p116.provider_uid,),
    ).fetchall()
    sources = {r["source"] for r in rows}
    assert "116117" in sources, "Expected 116117 telephone slot in availability"
    assert "kvs" in sources, "Expected kvs telephone slot in availability"


def test_analyzed_responses_selector(conn):
    store.record(conn, "a@x.de", "A", 1, "sent")
    store.record_response(conn, contact_email="a@x.de", reply_message_id="m1", folder="INBOX",
                          from_addr="a@x.de", subject="s", received_at=_dt.datetime.now(_dt.timezone.utc),
                          body_text="b", matched_via="addr")
    # nothing analyzed yet
    assert store.analyzed_responses(conn) == []


def test_upsert_stats_counts_new(conn):
    stats = store.upsert_providers(conn, [_provider(1, email="a@b.de"), _provider(2)])
    assert stats.total == 2
    assert stats.new == 2
    assert stats.updated == 0
    assert stats.unchanged == 0
    assert stats.by_source == {"116117": 2}
    assert stats.emailable_before == 0
    assert stats.emailable_after == 1  # only praxis 1 has an email


def test_upsert_stats_counts_unchanged_on_identical_reinsert(conn):
    store.upsert_providers(conn, [_provider(1, email="a@b.de")])
    stats = store.upsert_providers(conn, [_provider(1, email="a@b.de")])
    assert stats.new == 0
    assert stats.updated == 0
    assert stats.unchanged == 1
    assert stats.emailable_before == 1
    assert stats.emailable_after == 1


def test_upsert_stats_counts_updated_on_content_change(conn):
    store.upsert_providers(conn, [_provider(1, email="a@b.de")])
    # same provider_uid (name+address unchanged), but tel differs -> updated
    stats = store.upsert_providers(conn, [_provider(1, email="a@b.de", tel="030 999")])
    assert stats.new == 0
    assert stats.updated == 1
    assert stats.unchanged == 0


def test_cross_source_reupsert_classified_as_unchanged(conn):
    """Third upsert of the same 116117 provider (after kvs+116117 merge) is unchanged, not updated.

    This is the Fix-C regression test: the classification comparison must be
    order-insensitive so that a merged multi-source row is not spuriously re-classified
    as 'updated' when the sources dict keys happen to round-trip in a different order.
    """
    # Construct a 116117 and KVS provider that share the same provider_uid.
    p116 = Provider.from_json({
        "id": "1", "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "email": "a@x.de", "tel": "", "plz": "04103", "strasse": "Hauptstr",
        "hausnummer": "1", "ort": "Leipzig", "lat": 51.0, "lon": 12.0,
        "fg": [{"key": "12", "value": "Psychotherapie"}], "psy": [], "tsz": [],
        "geoeffnet": "OPEN",
    })
    pkvs = Provider.from_kvs({
        "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
        "tel": "0341 999", "leistungen": ["VT Erwachsene"],
    })
    # Sanity: both providers resolve to the same uid.
    assert p116.provider_uid == pkvs.provider_uid, (
        f"UIDs must match: 116117={p116.provider_uid!r}, kvs={pkvs.provider_uid!r}"
    )

    # Step 1: upsert KVS provider → new row.
    s1 = store.upsert_providers(conn, [pkvs])
    assert s1.new == 1

    # Step 2: upsert 116117 provider → merges with existing KVS row → updated.
    s2 = store.upsert_providers(conn, [p116])
    assert s2.updated == 1

    # Verify the row is now a multi-source record.
    row = conn.execute("SELECT source FROM providers").fetchone()
    assert set(row["source"].split(",")) == {"116117", "kvs"}

    # Step 3: upsert the SAME 116117 provider again → must be UNCHANGED, not updated.
    s3 = store.upsert_providers(conn, [p116])
    assert s3.unchanged == 1, (
        f"Expected unchanged=1 but got unchanged={s3.unchanged}, updated={s3.updated} — "
        "cross-source re-ingest stability broken (Fix C regression)"
    )
    assert s3.updated == 0


def test_classification_key_is_order_insensitive():
    """_classification_key treats dicts with same content but different key order as equal."""
    from therapy.store import _classification_key

    # Construct two Providers whose sources dicts have the same content but opposite key order.
    rec = {"id": "1", "anrede": "Frau", "name": "T", "plz": "04103",
           "strasse": "S", "hausnummer": "1", "ort": "O"}
    kvs_rec = {"anrede": "Frau", "name": "T", "plz": "04103",
               "strasse": "S", "hausnummer": "1", "ort": "O", "tel": "0341 1"}

    import dataclasses
    base = Provider.from_json(rec)
    # Manually construct two Providers with sources dicts in different key orders
    # but identical content.
    sources_ab = {"116117": rec, "kvs": kvs_rec}
    sources_ba = {"kvs": kvs_rec, "116117": rec}
    pa = dataclasses.replace(base, sources=sources_ab)
    pb = dataclasses.replace(base, sources=sources_ba)

    # The raw _provider_params comparison sees different JSON strings for sources_json.
    from therapy.store import _provider_params
    assert _provider_params(pa)["sources_json"] != _provider_params(pb)["sources_json"], (
        "pre-condition: sources_json key order must differ"
    )
    # But _classification_key normalises key order and sees them as identical.
    assert _classification_key(pa) == _classification_key(pb), (
        "_classification_key must be order-insensitive"
    )


def test_ets_booking_record_and_has(conn):
    assert store.has_ets_booking(conn) is False
    store.record_ets_booking(
        conn, slot_uid="abc123", praxis_name="Dr. Behrens",
        slot_datetime="2026-07-10 09:00", detail="booked ok",
        screenshot_path="automations/logs/s.png", raw_json="{}",
    )
    assert store.has_ets_booking(conn) is True


def test_is_already_booked_logic(conn):
    # No record + portal says "none booked" -> not booked.
    assert store.is_already_booked(
        conn, "Sie haben bisher noch keine Termine gebucht. Bis 06.07.2026 ...") is False
    # No record + empty/unknown status -> do NOT infer booked (avoid blocking).
    assert store.is_already_booked(conn, "") is False
    assert store.is_already_booked(conn, None) is False
    # No record + portal status lacks the "none booked" phrase -> booked.
    assert store.is_already_booked(conn, "Sie haben einen Termin gebucht am 10.07.") is True
    # A local record always means booked, regardless of status.
    store.record_ets_booking(conn, slot_uid="x", praxis_name=None,
                             slot_datetime=None, detail="", screenshot_path=None, raw_json="{}")
    assert store.is_already_booked(conn, "noch keine Termine gebucht") is True


def test_reopen_backfills_provider_uid_for_recorded_response(tmp_path):
    path = str(tmp_path / "outreach.db")
    c = store.init_db(path)
    p = _provider(1, email="Dr@Praxis.de")
    store.upsert_providers(c, [p])
    store.record(c, "dr@praxis.de", "Name1", 1, "sent")
    store.record_response(
        c, contact_email="dr@praxis.de", reply_message_id="<r1@x.de>", folder="INBOX",
        from_addr="dr@praxis.de", subject="Re", received_at=_aware(2026, 6, 27),
        body_text="Kein Platz.", matched_via="address",
    )
    assert c.execute("SELECT provider_uid FROM responses").fetchone()[0] is None
    assert c.execute("SELECT provider_uid FROM contact_log").fetchone()[0] is None
    c.close()

    c = store.init_db(path)
    try:
        assert c.execute("SELECT provider_uid FROM responses").fetchone()[0] == p.provider_uid
        assert c.execute("SELECT provider_uid FROM contact_log").fetchone()[0] == p.provider_uid
    finally:
        c.close()


def test_upsert_holds_write_lock_before_reading_catalogue(tmp_path):
    """A second connection cannot commit between A's catalogue snapshot and A's writes."""
    import sqlite3

    db = str(tmp_path / "race.db")
    a = store.init_db(db)
    b = sqlite3.connect(db, timeout=0)
    b.row_factory = sqlite3.Row
    p116 = Provider.from_json({
        "id": "1", "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "email": "a@x.de", "tel": "", "plz": "04103", "strasse": "Hauptstr",
        "hausnummer": "1", "ort": "Leipzig", "lat": 51.0, "lon": 12.0,
    })
    pkvs = Provider.from_kvs({
        "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
        "tel": "0341 999", "leistungen": ["VT Erwachsene"],
    })
    assert p116.provider_uid == pkvs.provider_uid

    # B tries its KVS import at A's first provider write; A must already hold the lock.
    b_outcome = []

    def import_from_b(statement):
        if statement.lstrip().startswith("INSERT INTO providers") and not b_outcome:
            try:
                b_outcome.append(store.upsert_providers(b, [pkvs]))
            except sqlite3.OperationalError as exc:
                b_outcome.append(exc)

    a.set_trace_callback(import_from_b)
    store.upsert_providers(a, [p116])
    a.set_trace_callback(None)

    assert isinstance(b_outcome[0], sqlite3.OperationalError)
    assert "locked" in str(b_outcome[0])

    stats = store.upsert_providers(b, [pkvs])
    assert (stats.new, stats.updated) == (0, 1)
    row = a.execute("SELECT * FROM providers").fetchone()
    assert set(row["source"].split(",")) == {"116117", "kvs"}
    assert row["tel"] == "0341 999"
    a.close()
    b.close()


def test_upsert_rolls_back_when_availability_write_fails(tmp_path):
    db = str(tmp_path / "rollback.db")
    tsz = [{"d": "2026-06-29", "typTsz": [
        {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]}]}]
    seeded = _provider(1, email="a@x.de", tsz=tsz)
    conn = store.init_db(db)
    store.upsert_providers(conn, [seeded])

    def snapshot(c):
        row = c.execute(
            "SELECT * FROM providers WHERE provider_uid=?", (seeded.provider_uid,)
        ).fetchone()
        slots = c.execute(
            "SELECT * FROM availability WHERE provider_uid=? ORDER BY id",
            (seeded.provider_uid,),
        ).fetchall()
        return dict(row), [dict(s) for s in slots]

    before = snapshot(conn)
    assert before[1], "seed must have availability slots"
    # The failure hits the second provider, after the first provider and its slots are written.
    newcomer = _provider(2, email="b@x.de", tsz=tsz)
    changed = _provider(1, email="a@x.de", tsz=tsz, tel="0341 999")
    conn.execute(
        "CREATE TRIGGER fail_availability BEFORE INSERT ON availability "
        f"WHEN NEW.provider_uid = '{seeded.provider_uid}' "
        "BEGIN SELECT RAISE(ABORT, 'availability write failed'); END"
    )
    conn.commit()

    with pytest.raises(Exception, match="availability write failed"):
        store.upsert_providers(conn, [newcomer, changed])

    assert not conn.in_transaction
    assert snapshot(conn) == before
    for table in ("providers", "availability"):
        assert conn.execute(
            f"SELECT COUNT(*) FROM {table} WHERE provider_uid=?", (newcomer.provider_uid,)
        ).fetchone()[0] == 0
    conn.close()


def test_new_slot_returns_true_then_false_when_seen_again(conn):
    args = dict(slot_uid="abc123", praxis_name="Praxis A", bsnr="123456789",
                slot_datetime="2026-07-02T10:00", termin_typ="PRAESENZTERMIN", raw_json="{}")
    assert store.upsert_ets_slot(conn, **args) is True   # first sighting = new
    assert store.upsert_ets_slot(conn, **args) is False  # still open = not new


def test_gone_then_reappear_counts_as_new(conn):
    args = dict(slot_uid="abc123", praxis_name="Praxis A", bsnr=None,
                slot_datetime="2026-07-02T10:00", termin_typ=None, raw_json="{}")
    store.upsert_ets_slot(conn, **args)
    assert store.mark_ets_slots_gone(conn, open_uids=set()) == 1   # vanished
    assert store.upsert_ets_slot(conn, **args) is True             # reappeared = new again


def test_mark_gone_only_touches_absent_open_slots(conn):
    common = dict(praxis_name="P", bsnr=None, slot_datetime=None, termin_typ=None, raw_json="{}")
    store.upsert_ets_slot(conn, slot_uid="keep", **common)
    store.upsert_ets_slot(conn, slot_uid="drop", **common)
    assert store.mark_ets_slots_gone(conn, open_uids={"keep"}) == 1
    open_uids = {r["slot_uid"] for r in store.select_open_ets_slots(conn)}
    assert open_uids == {"keep"}


def test_notified_stamp_is_set(conn):
    store.upsert_ets_slot(conn, slot_uid="x", praxis_name="P", bsnr=None,
                          slot_datetime=None, termin_typ=None, raw_json="{}")
    store.mark_ets_slot_notified(conn, "x")
    row = store.select_open_ets_slots(conn)[0]
    assert row["notified_at"] is not None


def test_select_unnotified_open_ets_slots(conn):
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