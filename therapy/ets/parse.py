from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any

_SLOT_LIST_KEYS = ("slots", "termine", "freieTermine")
_DATETIME_KEYS = ("datum", "termin", "start", "zeitpunkt")
_TYPE_KEYS = ("terminTyp", "typ", "termintyp")
_NAME_KEYS = ("name", "praxisname", "praxisName")


@dataclass(frozen=True)
class Slot:
    praxis_name: str
    bsnr: str | None
    slot_datetime: str | None
    termin_typ: str | None
    raw: dict = field(default_factory=dict)


def _first(d: dict, keys: tuple[str, ...]) -> Any:
    for k in keys:
        if d.get(k) not in (None, ""):
            return d[k]
    return None


def _extract_from_praxen_map(praxen: dict) -> list[Slot]:
    """Extract slots from a practices map (keys=BSNR/id, values=practice dicts)."""
    out: list[Slot] = []
    for key, praxis in praxen.items():
        if not isinstance(praxis, dict):
            continue
        name = _first(praxis, _NAME_KEYS) or str(key)
        bsnr = praxis.get("bsnr") or (str(key) if str(key).isdigit() else None)
        raw_slots = None
        for lk in _SLOT_LIST_KEYS:
            if isinstance(praxis.get(lk), list):
                raw_slots = praxis[lk]
                break
        if raw_slots is None:
            raw_slots = [praxis]  # whole practice dict is the single slot
        for s in raw_slots:
            if not isinstance(s, dict):
                continue
            slot_datetime = _first(s, _DATETIME_KEYS)
            termin_typ = _first(s, _TYPE_KEYS)
            out.append(Slot(
                praxis_name=str(name),
                bsnr=str(bsnr) if bsnr is not None else None,
                slot_datetime=(slot_datetime and str(slot_datetime)),
                termin_typ=(termin_typ and str(termin_typ)),
                raw=s,
            ))
    return out


def extract_slots(response: dict) -> list[Slot]:
    """Flatten the `praxen` map AND `slots.{default,additional,freeToUseForPraxis}` sub-maps
    into a flat list of Slots. Both sources are scanned — the API may surface availability
    under either or both, and we err toward over-alerting. Schema is inferred; validate
    against first real hit. Defensive about inner shape; original slot dict kept in `raw`."""
    out: list[Slot] = []
    out.extend(_extract_from_praxen_map(response.get("praxen") or {}))
    slots_section = response.get("slots") or {}
    for k in ("default", "additional", "freeToUseForPraxis"):
        sub = slots_section.get(k)
        if isinstance(sub, dict):
            out.extend(_extract_from_praxen_map(sub))
    return out


def slot_identity(slot: Slot) -> str:
    """Stable 16-hex identity over the slot's identifying fields."""
    parts = (slot.praxis_name, slot.bsnr or "", slot.slot_datetime or "", slot.termin_typ or "")
    joined = "\x1f".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]


def has_availability(response: dict) -> bool:
    return len(extract_slots(response)) > 0
