# tests/test_kvs_parse.py
from pathlib import Path

import pytest

from therapy.kvs.parse import merge_list_and_detail, parse_detail, parse_list_rows
from therapy.kvs.scrape import ALLOWED_RADII, build_kvs_payload, scrape_kvs

FIXTURES = Path(__file__).parent / "fixtures" / "kvs"


def _fx(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parse_list_rows_splits_name_and_collects_contact():
    rows = parse_list_rows(_fx("kvs_list_table.html"))
    first = rows[0]
    assert first["detail_index"] == 0
    assert first["titel"] == "Dr. rer. med."
    assert first["name"] == "Behrens"
    assert first["vorname"] == "Andrea"
    assert first["plz"] == "04103"
    assert first["ort"] == "Leipzig"
    assert first["tel"] == "0341 2535847"
    assert first["fachgebiet"] == "Psychologische Psychotherapeutin"


def test_parse_list_rows_returns_seven_per_page():
    # The KVS datatable shows 7 rows per page.
    assert len(parse_list_rows(_fx("kvs_list_table.html"))) == 7


def test_parse_detail_behrens_core_fields():
    d = parse_detail(_fx("kvs_detail_behrens.html"))
    assert d["anrede"] == "Frau"
    assert d["name"] == "Behrens"
    assert d["vorname"] == "Andrea"
    assert d["titel"] == "Dr. rer. med."
    assert d["strasse"] == "An der Verfassungslinde"
    assert d["hausnummer"] == "18"
    assert d["plz"] == "04103"
    assert d["ort"] == "Leipzig"
    assert d["tel"] == "0341 2535847"
    assert d["fachgebiet"] == "Psychologische Psychotherapeutin"


def test_parse_detail_captures_raw_availability_and_appointment_flag():
    d = parse_detail(_fx("kvs_detail_behrens.html"))
    assert "Montag" in d["consultation_raw"]
    assert "09:00-12:00" in d["consultation_raw"]
    assert "Montag" in d["phone_hours_raw"]
    assert "12:00-13:10" in d["phone_hours_raw"]
    assert d["appointment_only"] is True


def test_parse_detail_leistungen_includes_vt_erwachsene():
    d = parse_detail(_fx("kvs_detail_behrens.html"))
    assert any(
        "Verhaltenstherapie, Erwachsene Einzelbehandlung" in l for l in d["leistungen"]
    )


def test_parse_detail_handles_herr():
    d = parse_detail(_fx("kvs_detail_guthke.html"))
    assert d["anrede"] == "Herr"
    assert d["name"] == "Guthke"
    assert d["vorname"] == "Thomas"


def test_merge_prefers_list_name_split_and_marks_source():
    rows = parse_list_rows(_fx("kvs_list_table.html"))
    detail = parse_detail(_fx("kvs_detail_behrens.html"))
    rec = merge_list_and_detail(rows[0], detail)
    assert rec["source"] == "kvs"
    assert rec["name"] == "Behrens" and rec["vorname"] == "Andrea"
    assert rec["strasse"] == "An der Verfassungslinde"
    assert rec["leistungen"]  # preserved from detail


def test_allowed_radii_exact():
    assert ALLOWED_RADII == ("-SAXONY-", "3", "5", "10", "15", "20", "25", "30", "50")


def test_scrape_kvs_rejects_radius_1():
    """radius='1' is not in ALLOWED_RADII — must raise ValueError before any browser launch."""
    with pytest.raises(ValueError, match="radius must be one of"):
        scrape_kvs("04103", "1")


@pytest.mark.parametrize("recs", [
    pytest.param([{"source": "kvs", "name": "Behrens"}], id="wraps_records_with_source"),
    pytest.param([], id="empty"),
])
def test_build_kvs_payload(recs):
    assert build_kvs_payload(recs) == {"source": "kvs", "providers": recs}
