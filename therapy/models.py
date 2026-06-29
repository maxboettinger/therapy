from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from therapy.identity import provider_uid as _provider_uid


@dataclass(frozen=True)
class Provider:
    """One therapist/practice listing parsed from a 116117 ``arztPraxisData`` record.

    ``praxis_id`` (the record's ``id``) is the stable primary key carried over from the
    earlier HTML-derived dataset, so it joins cleanly to the existing send log. The nested
    ``fachgebiete``/``psy``/``sprechzeiten`` arrays are kept as-is, and the full original
    record is retained in ``raw`` so nothing is ever lost in translation.

    KVS-sourced providers have ``praxis_id=None`` (no 116117 id) and ``source="kvs"``.
    """

    praxis_id: int | None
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
    source: str = "116117"
    sources: dict[str, dict[str, Any]] = field(default_factory=dict)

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
            source="116117",
            sources={"116117": rec},
        )

    @classmethod
    def from_kvs(cls, rec: dict[str, Any]) -> Provider:
        """Build a Provider from a KVS record (see therapy/kvs/parse.py).

        KVS publishes no email/website, so those stay empty and the provider is
        never emailable. The full KVS record (incl. Leistungen and raw availability
        text) is preserved in ``raw``/``sources`` for later specs to parse.
        """
        fachgebiet = rec.get("fachgebiet", "")
        return cls(
            praxis_id=None,
            anrede=rec.get("anrede", ""),
            titel=rec.get("titel", ""),
            vorname=rec.get("vorname", ""),
            name=rec.get("name", ""),
            namezusatz=rec.get("namezusatz", ""),
            geschlecht=rec.get("geschlecht", ""),
            email="",
            tel=rec.get("tel", ""),
            fax=rec.get("fax", ""),
            handy=rec.get("handy", ""),
            web="",
            strasse=rec.get("strasse", ""),
            hausnummer=rec.get("hausnummer", ""),
            plz=rec.get("plz", ""),
            ort=rec.get("ort", ""),
            lat=None,
            lon=None,
            distance_m=None,
            geoeffnet="",
            fachgebiete=[{"value": fachgebiet}] if fachgebiet else [],
            psy=[],
            sprechzeiten=[],
            raw=rec,
            source="kvs",
            sources={"kvs": rec},
        )

    @property
    def provider_uid(self) -> str:
        """Stable cross-source identity (see therapy.identity)."""
        return _provider_uid(
            {
                "name": self.name, "vorname": self.vorname, "titel": self.titel,
                "plz": self.plz, "strasse": self.strasse,
                "hausnummer": self.hausnummer, "ort": self.ort,
            }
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
