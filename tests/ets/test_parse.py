from __future__ import annotations

import json
from pathlib import Path

from therapy.ets import parse

FIX = Path(__file__).parent / "fixtures"


def _load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def test_empty_response_has_no_availability():
    resp = _load("search_empty.json")
    assert parse.has_availability(resp) is False
    assert parse.extract_slots(resp) == []


def test_populated_response_extracts_all_slots():
    resp = _load("search_populated.json")
    slots = parse.extract_slots(resp)
    assert parse.has_availability(resp) is True
    assert len(slots) == 3
    names = {s.praxis_name for s in slots}
    assert names == {"Praxis Dr. Mueller", "Praxis Schmidt"}
    first = next(s for s in slots if s.slot_datetime == "2026-07-02T10:00:00")
    assert first.bsnr == "722211100"
    assert first.termin_typ == "PRAESENZTERMIN"
    assert first.raw["datum"] == "2026-07-02T10:00:00"


def test_slot_identity_is_stable_and_distinct():
    resp = _load("search_populated.json")
    slots = parse.extract_slots(resp)
    ids = [parse.slot_identity(s) for s in slots]
    assert all(len(i) == 16 for i in ids)
    assert len(set(ids)) == 3                       # all distinct
    assert parse.slot_identity(slots[0]) == parse.slot_identity(slots[0])  # deterministic


def test_slots_default_extracted_when_praxen_empty():
    """Slots surfaced under slots.default (not praxen) are extracted correctly."""
    resp = {
        "praxen": {},
        "slots": {
            "default": {
                "722211300": {
                    "name": "Praxis Huber",
                    "bsnr": "722211300",
                    "slots": [{"datum": "2026-07-05T11:00:00", "terminTyp": "PRAESENZTERMIN"}],
                }
            },
            "additional": {},
            "freeToUseForPraxis": {},
        },
    }
    assert parse.has_availability(resp) is True
    slots = parse.extract_slots(resp)
    assert len(slots) == 1
    assert slots[0].praxis_name == "Praxis Huber"
    assert slots[0].bsnr == "722211300"
    assert slots[0].slot_datetime == "2026-07-05T11:00:00"
    assert slots[0].termin_typ == "PRAESENZTERMIN"

    # Confirm existing empty fixture still yields nothing (slots.* are all {})
    empty = _load("search_empty.json")
    assert parse.has_availability(empty) is False
    assert parse.extract_slots(empty) == []
