from therapy.availability import TYP_KIND, WEEKDAYS, Slot, parse_time_range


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
