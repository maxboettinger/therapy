from therapy.analysis import AvailabilitySlot
from therapy.availability import TYP_KIND, WEEKDAYS, Slot, parse_time_range, parse_116117_tsz, parse_kvs_blocks, slots_from_provider, render_phone_times, slots_from_analysis
from therapy.models import Provider


def test_parse_tsz_maps_typ_and_weekday_and_dedupes():
    # 2026-06-29 is a Monday. Two dates one week apart with identical hours must dedupe.
    tsz = [
        {"d": "2026-06-29", "typTsz": [
            {"typ": "01", "sprechzeiten": [{"z": "09:00 - 13:00"}, {"z": "14:00 - 19:00"}]},
            {"typ": "07", "sprechzeiten": [{"z": "09:20 - 11:00"}]},
        ]},
        {"d": "2026-07-06", "typTsz": [  # next Monday, same office hours
            {"typ": "01", "sprechzeiten": [{"z": "09:00 - 13:00"}, {"z": "14:00 - 19:00"}]},
        ]},
        {"d": "2026-06-30"},  # Tuesday, no hours -> nothing
    ]
    slots = parse_116117_tsz(tsz)
    tel = [s for s in slots if s.kind == "telephone"]
    con = [s for s in slots if s.kind == "consultation"]
    assert Slot("telephone", 0, "09:20", "11:00", "09:20 - 11:00") in tel
    # Monday 09:00-13:00 appears on two dates but only once after dedupe
    assert sum(1 for s in con if s.weekday == 0 and s.start == "09:00") == 1
    assert all(s.weekday == 0 for s in slots)  # only Mondays had hours


def test_parse_tsz_skips_typ_08_and_unknown():
    tsz = [{"d": "2026-06-29", "typTsz": [
        {"typ": "08", "sprechzeiten": [{"z": "08:00 - 09:00"}]},
        {"typ": "99", "sprechzeiten": [{"z": "08:00 - 09:00"}]},
    ]}]
    assert parse_116117_tsz(tsz) == []


def test_typ_legend_telephone_and_consultation():
    assert TYP_KIND["07"] == "telephone"
    assert TYP_KIND["01"] == "consultation"
    assert TYP_KIND["06"] == "consultation"
    assert "08" not in TYP_KIND  # home visits skipped


def test_weekday_map_german():
    assert WEEKDAYS["montag"] == 0
    assert WEEKDAYS["sonntag"] == 6


def test_parse_time_range_variants():
    assert parse_time_range("08:00 - 13:00") == ("08:00", "13:00")
    assert parse_time_range("09:00-12:00") == ("09:00", "12:00")
    assert parse_time_range("12:00-13:10 Uhr") == ("12:00", "13:10")
    assert parse_time_range("9:00 - 9:30") == ("09:00", "09:30")  # zero-pad


def test_parse_time_range_rejects_garbage():
    assert parse_time_range("nach Vereinbarung") is None
    assert parse_time_range("") is None


def test_slot_is_frozen_with_defaults():
    s = Slot("telephone", 0, "12:00", "13:00")
    assert s.note == ""


def test_parse_kvs_phone_block():
    slots = parse_kvs_blocks("", "Montag 12:00-13:10 Uhr Mittwoch 12:00-13:00 Uhr", False)
    assert Slot("telephone", 0, "12:00", "13:10", "Montag 12:00-13:10 Uhr") in slots
    assert Slot("telephone", 2, "12:00", "13:00", "Mittwoch 12:00-13:00 Uhr") in slots
    assert all(s.kind == "telephone" for s in slots)


def test_parse_kvs_consultation_multiple_ranges_per_day():
    slots = parse_kvs_blocks("Montag 09:00-12:00 Uhr 13:00-18:00 Uhr", "", False)
    mondays = [s for s in slots if s.weekday == 0 and s.kind == "consultation"]
    assert ("09:00", "12:00") in [(s.start, s.end) for s in mondays]
    assert ("13:00", "18:00") in [(s.start, s.end) for s in mondays]


def test_parse_kvs_appointment_only_flag():
    slots = parse_kvs_blocks("", "", True)
    assert Slot("appointment_only", None, None, None, "nach Vereinbarung") in slots


def test_slots_from_provider_116117():
    p = Provider.from_json({
        "id": "1", "anrede": "Frau", "name": "X", "plz": "04103",
        "tsz": [{"d": "2026-06-29", "typTsz": [
            {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]}]}],
    })
    by_source = slots_from_provider(p)
    assert by_source["116117"] == [Slot("telephone", 0, "12:00", "13:00", "12:00 - 13:00")]


def test_slots_from_provider_kvs():
    p = Provider.from_kvs({
        "anrede": "Herr", "name": "Y", "plz": "04103",
        "phone_hours_raw": "Montag 12:00-13:10 Uhr", "consultation_raw": "",
        "appointment_only": True,
    })
    by_source = slots_from_provider(p)
    kinds = {s.kind for s in by_source["kvs"]}
    assert kinds == {"telephone", "appointment_only"}


def test_render_phone_times_compact():
    out = render_phone_times([Slot("telephone", 0, "12:00", "13:00"),
                              Slot("appointment_only", None, None, None)])
    assert "Mo 12:00-13:00" in out
    assert "vereinbarung" in out.lower() or "appointment" in out.lower()


def test_slots_from_analysis_adapts_and_drops_incomplete():
    aslots = [AvailabilitySlot(kind="telephone", weekday=0, start="12:00", end="13:00", raw="x"),
              AvailabilitySlot(kind="telephone", weekday=None, start=None, end=None, raw="?")]
    out = slots_from_analysis(aslots)
    assert Slot("telephone", 0, "12:00", "13:00", "x") in out
    assert len(out) == 1  # the incomplete telephone slot is dropped


def test_slots_from_analysis_drops_out_of_range_weekday_no_raise():
    """LLM emitting weekday=7 (Sunday 1-based) must be skipped, never IndexError."""
    result = slots_from_analysis(
        [AvailabilitySlot(kind="telephone", weekday=7, start="12:00", end="13:00", raw="x")]
    )
    assert result == []


def test_slots_from_analysis_keeps_valid_weekday():
    """A weekday=3 (Thursday) slot with valid times is kept."""
    result = slots_from_analysis(
        [AvailabilitySlot(kind="telephone", weekday=3, start="09:00", end="10:00", raw="Do")]
    )
    assert result == [Slot("telephone", 3, "09:00", "10:00", "Do")]


def test_render_phone_times_out_of_range_weekday_does_not_crash():
    """A Slot with weekday=7 is silently skipped by render_phone_times (no IndexError)."""
    bad_slot = Slot("telephone", 7, "12:00", "13:00", "raw")
    result = render_phone_times([bad_slot])
    assert result == ""  # skipped, nothing rendered
