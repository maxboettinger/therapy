from __future__ import annotations

from therapy.config import PatientConfig
from therapy.ets.parse import Slot


def render_book_prompt(
    template: str,
    *,
    slot: Slot,
    booking_url: str,
    patient: PatientConfig,
    result_path: str,
    screenshot_path: str,
) -> str:
    """Substitute {{placeholders}} in the pi prompt template. Pure string replacement."""
    replacements = {
        "{{booking_url}}": booking_url,
        "{{slot_practice}}": slot.praxis_name or "",
        "{{slot_datetime}}": slot.slot_datetime or "",
        "{{slot_typ}}": slot.termin_typ or "",
        "{{first_name}}": patient.first_name,
        "{{last_name}}": patient.last_name,
        "{{birthdate}}": patient.birthdate,
        "{{insurance}}": patient.insurance,
        "{{insurance_number}}": patient.insurance_number,
        "{{phone}}": patient.phone,
        "{{email}}": patient.email,
        "{{street}}": patient.street,
        "{{plz}}": patient.plz,
        "{{city}}": patient.city,
        "{{result_path}}": result_path,
        "{{screenshot_path}}": screenshot_path,
    }
    out = template
    for key, value in replacements.items():
        out = out.replace(key, value)
    return out
