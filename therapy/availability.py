from __future__ import annotations

import datetime as _dt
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


def parse_116117_tsz(tsz: list[dict]) -> list[Slot]:
    """Collapse the 116117 date-keyed rolling calendar into a deduped weekly slot list."""
    seen: set[tuple[str, int, str, str]] = set()
    out: list[Slot] = []
    for entry in tsz or []:
        d = entry.get("d")
        try:
            weekday = _dt.date.fromisoformat(d).weekday()
        except (TypeError, ValueError):
            logger.warning("116117 tsz: unparseable date %r, skipping", d)
            continue
        for typ_block in entry.get("typTsz", []) or []:
            kind = TYP_KIND.get(str(typ_block.get("typ")))
            if kind is None:
                continue  # 08 / unknown
            for sz in typ_block.get("sprechzeiten", []) or []:
                raw = str(sz.get("z", ""))
                rng = parse_time_range(raw)
                if rng is None:
                    logger.warning("116117 tsz: unparseable time %r, skipping", raw)
                    continue
                start, end = rng
                key = (kind, weekday, start, end)
                if key not in seen:
                    seen.add(key)
                    out.append(Slot(kind, weekday, start, end, raw.strip()))
    return out
