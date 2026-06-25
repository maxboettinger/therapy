from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Provider:
    """One therapist/practice listing parsed from a 116117 ``arztPraxisData`` record.

    ``praxis_id`` (the record's ``id``) is the stable primary key carried over from the
    earlier HTML-derived dataset, so it joins cleanly to the existing send log. The nested
    ``fachgebiete``/``psy``/``sprechzeiten`` arrays are kept as-is, and the full original
    record is retained in ``raw`` so nothing is ever lost in translation.
    """

    praxis_id: int
    anrede: str
    titel: str
    vorname: str
    name: str
    namezusatz: str
    geschlecht: str
    email: str
    tel: str
    fax: str
    handy: str
    web: str
    strasse: str
    hausnummer: str
    plz: str
    ort: str
    lat: float | None
    lon: float | None
    distance_m: int | None
    geoeffnet: str
    fachgebiete: list[dict[str, Any]]
    psy: list[dict[str, Any]]
    sprechzeiten: list[dict[str, Any]]
    raw: dict[str, Any]

    @classmethod
    def from_json(cls, rec: dict[str, Any]) -> Provider:
        return cls(
            praxis_id=int(rec["id"]),
            anrede=rec.get("anrede", ""),
            titel=rec.get("titel", ""),
            vorname=rec.get("vorname", ""),
            name=rec.get("name", ""),
            namezusatz=rec.get("namezusatz", ""),
            geschlecht=rec.get("geschlecht", ""),
            email=rec.get("email", ""),
            tel=rec.get("tel", ""),
            fax=rec.get("fax", ""),
            handy=rec.get("handy", ""),
            web=rec.get("web", ""),
            strasse=rec.get("strasse", ""),
            hausnummer=rec.get("hausnummer", ""),
            plz=rec.get("plz", ""),
            ort=rec.get("ort", ""),
            lat=rec.get("lat"),
            lon=rec.get("lon"),
            distance_m=rec.get("distance"),
            geoeffnet=rec.get("geoeffnet", ""),
            fachgebiete=rec.get("fg", []),
            psy=rec.get("psy", []),
            sprechzeiten=rec.get("tsz", []),
            raw=rec,
        )

    @property
    def is_emailable(self) -> bool:
        return bool(self.email.strip())

    @property
    def full_last_name(self) -> str:
        """Surname including any nobiliary particle (``namezusatz``), e.g. ``von Merkel``."""
        if self.namezusatz:
            return f"{self.namezusatz} {self.name}".strip()
        return self.name

    @property
    def salutation(self) -> str:
        """Formal German salutation, e.g. ``Sehr geehrte Frau Dr. Behrens,``.

        Built directly from the structured ``anrede``/``titel``/``name`` fields — no
        fragile free-text parsing. Raises ``ValueError`` when ``anrede`` is neither
        ``Frau`` nor ``Herr`` so an unaddressable record is recorded as a per-provider
        failure rather than silently mis-greeted.
        """
        if self.anrede not in ("Frau", "Herr"):
            raise ValueError(
                f"Cannot build salutation for praxis_id {self.praxis_id}: "
                f"unexpected anrede {self.anrede!r}"
            )
        adjective = "geehrte" if self.anrede == "Frau" else "geehrter"
        title = f"{self.titel} " if self.titel else ""
        return f"Sehr {adjective} {self.anrede} {title}{self.full_last_name},"
