from __future__ import annotations

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# 116117 Sprechzeit type codes → our availability kind (from the SPA's
# mapSprechzeitTypCodeToLabel). 07 is the telephone window; 01-06 are office/psych
# consultation hours; 08 (Hausbesuche/Pflegeheim) and anything unknown are skipped.
TYP_KIND: dict[str, str] = {
    "01": "consultation", "02": "consultation", "03": "consultation",
    "04": "consultation", "05": "consultation", "06": "consultation",
    "07": "telephone",
}

WEEKDAYS: dict[str, int] = {
    "montag": 0, "dienstag": 1, "mittwoch": 2, "donnerstag": 3,
    "freitag": 4, "samstag": 5, "sonnabend": 5, "sonntag": 6,
}

_TIME_RANGE = re.compile(r"(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})")


@dataclass(frozen=True)
class Slot:
    kind: str
    weekday: int | None
    start: str | None
    end: str | None
    note: str = ""


def parse_time_range(text: str) -> tuple[str, str] | None:
    """Parse "HH:MM - HH:MM" (any spacing, optional 'Uhr') into zero-padded ('HH:MM','HH:MM')."""
    m = _TIME_RANGE.search(text or "")
    if not m:
        return None
    sh, sm, eh, em = m.groups()
    return f"{int(sh):02d}:{sm}", f"{int(eh):02d}:{em}"
