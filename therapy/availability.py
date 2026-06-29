from __future__ import annotations

import datetime as _dt
import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from therapy.models import Provider
    from therapy.analysis import AvailabilitySlot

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

_DAY_TOKEN = re.compile(
    r"(montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonnabend|sonntag)",
    re.IGNORECASE,
)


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


def _parse_weekday_block(text: str, kind: str) -> list[Slot]:
    """Parse "Montag 09:00-12:00 Uhr 13:00-18:00 Uhr Dienstag …" into slots."""
    if not text:
        return []
    out: list[Slot] = []
    # Split into (weekday, segment) pieces by the weekday tokens.
    parts = _DAY_TOKEN.split(text)
    # parts = ['', 'Montag', ' 09:00-12:00 Uhr 13:00 ...', 'Dienstag', ' ...', ...]
    for i in range(1, len(parts) - 1, 2):
        day = parts[i].lower()
        weekday = WEEKDAYS.get(day)
        segment = parts[i + 1]
        if weekday is None:
            continue
        for m in _TIME_RANGE.finditer(segment):
            start = f"{int(m.group(1)):02d}:{m.group(2)}"
            end = f"{int(m.group(3)):02d}:{m.group(4)}"
            out.append(Slot(kind, weekday, start, end, f"{parts[i]} {start}-{end} Uhr"))
    return out


def parse_kvs_blocks(
    consultation_raw: str, phone_hours_raw: str, appointment_only: bool
) -> list[Slot]:
    """Parse KVS detail weekday-labelled blocks into slots (telephone + consultation)."""
    slots = _parse_weekday_block(phone_hours_raw, "telephone")
    slots += _parse_weekday_block(consultation_raw, "consultation")
    if appointment_only:
        slots.append(Slot("appointment_only", None, None, None, "nach Vereinbarung"))
    return slots


_WD_ABBR = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def render_phone_times(slots: list[Slot]) -> str:
    """One-line human rendering of slots for the legacy phone_call_times column."""
    parts: list[str] = []
    for s in slots:
        if s.kind == "appointment_only":
            parts.append("nach Vereinbarung")
        elif s.weekday is not None and 0 <= s.weekday < 7 and s.start and s.end:
            parts.append(f"{_WD_ABBR[s.weekday]} {s.start}-{s.end}")
    return "; ".join(parts)


def slots_from_analysis(aslots: list[AvailabilitySlot]) -> list[Slot]:
    """Adapt LLM AvailabilitySlot objects to Slot, dropping timed slots missing weekday/times.

    Out-of-range weekday values (LLMs commonly emit 7 for Sunday or 1-based numbering) are
    skipped with a warning rather than raising, so one bad value never aborts an analyze run.
    """
    out: list[Slot] = []
    for a in aslots:
        if a.kind == "appointment_only":
            out.append(Slot("appointment_only", None, None, None, a.raw or "nach Vereinbarung"))
        elif a.weekday is not None and 0 <= a.weekday <= 6 and a.start and a.end:
            out.append(Slot(a.kind, a.weekday, a.start, a.end, a.raw or ""))
        else:
            if a.weekday is not None and not (0 <= a.weekday <= 6):
                logger.warning(
                    "slots_from_analysis: skipping slot with out-of-range weekday=%r (raw=%r)",
                    a.weekday, a.raw,
                )
    return out


def slots_from_provider(provider: "Provider") -> dict[str, list[Slot]]:
    """Parse availability slots from each source record stored on a provider."""
    out: dict[str, list[Slot]] = {}
    rec116 = provider.sources.get("116117")
    if rec116:
        out["116117"] = parse_116117_tsz(rec116.get("tsz", []))
    reckvs = provider.sources.get("kvs")
    if reckvs:
        out["kvs"] = parse_kvs_blocks(
            reckvs.get("consultation_raw", ""),
            reckvs.get("phone_hours_raw", ""),
            bool(reckvs.get("appointment_only")),
        )
    return out
