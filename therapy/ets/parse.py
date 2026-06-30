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


def extract_slots(response: dict) -> list[Slot]:
    """Flatten the `praxen` map into a flat list of Slots. Defensive about the
    (inferred) inner shape; the original slot dict is always kept in `raw`."""
    out: list[Slot] = []
    praxen = response.get("praxen") or {}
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
            out.append(Slot(
                praxis_name=str(name),
                bsnr=str(bsnr) if bsnr is not None else None,
                slot_datetime=(_first(s, _DATETIME_KEYS) and str(_first(s, _DATETIME_KEYS))),
                termin_typ=(_first(s, _TYPE_KEYS) and str(_first(s, _TYPE_KEYS))),
                raw=s,
            ))
    return out


def slot_identity(slot: Slot) -> str:
    """Stable 16-hex identity over the slot's identifying fields."""
    parts = (slot.praxis_name, slot.bsnr or "", slot.slot_datetime or "", slot.termin_typ or "")
    joined = "\x1f".join(parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]


def has_availability(response: dict) -> bool:
    return len(extract_slots(response)) > 0
