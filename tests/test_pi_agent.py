from __future__ import annotations

from therapy.config import PatientConfig
from therapy.ets.parse import Slot


def _patient() -> PatientConfig:
    return PatientConfig(
        first_name="Max", last_name="Muster", birthdate="01.01.1990",
        insurance="TK", insurance_number="A123456789", phone="0341 123",
        email="max@example.de", street="Hauptstr. 1", plz="04103", city="Leipzig",
    )


def test_render_book_prompt_substitutes_all_placeholders():
    from therapy.pi_agent import render_book_prompt
    template = (
        "URL={{booking_url}} P={{slot_practice}} T={{slot_datetime}} "
        "TYP={{slot_typ}} NAME={{first_name}} {{last_name}} DOB={{birthdate}} "
        "KK={{insurance}} VNR={{insurance_number}} TEL={{phone}} MAIL={{email}} "
        "ADR={{street}} {{plz}} {{city}} RES={{result_path}} SHOT={{screenshot_path}}"
    )
    slot = Slot(praxis_name="Dr. Behrens", bsnr="123", slot_datetime="2026-07-10 09:00",
                termin_typ="Erstgespräch", raw={})
    out = render_book_prompt(
        template, slot=slot, booking_url="https://ets/book",
        patient=_patient(), result_path="/l/result.json", screenshot_path="/l/s.png",
    )
    assert "{{" not in out                       # every placeholder replaced
    assert "URL=https://ets/book" in out
    assert "P=Dr. Behrens" in out
    assert "VNR=A123456789" in out
    assert "RES=/l/result.json" in out
    assert "SHOT=/l/s.png" in out


def test_render_book_prompt_handles_missing_slot_fields():
    from therapy.pi_agent import render_book_prompt
    slot = Slot(praxis_name="X", bsnr=None, slot_datetime=None, termin_typ=None, raw={})
    out = render_book_prompt("T={{slot_datetime}} TYP={{slot_typ}}", slot=slot,
                             booking_url="u", patient=_patient(),
                             result_path="r", screenshot_path="s")
    assert out == "T= TYP="
