from __future__ import annotations

import json
import logging
from dataclasses import replace
from pathlib import Path

from therapy.models import Provider
from therapy.store import UpsertStats, init_db, upsert_providers

logger = logging.getLogger(__name__)


def load_providers(*json_paths: str) -> list[Provider]:
    """Parse one or more saved 116117 and/or KVS JSON files into one merged catalogue.

    File shape is auto-detected: a 116117 page has ``arztPraxisDatas``; a KVS file has
    ``source == "kvs"`` (and a ``providers`` list). Providers from every file are merged
    by :attr:`Provider.provider_uid` so the same therapist seen in both sources becomes a
    single record. A 116117 page's ``moreResults`` flag is surfaced as a warning.
    """
    parsed: list[Provider] = []
    for path in json_paths:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("source") == "kvs":
            for rec in payload.get("providers", []):
                parsed.append(Provider.from_kvs(rec))
        else:
            if payload.get("moreResults"):
                logger.warning(
                    "%s reports moreResults=true: this page is truncated, capture further "
                    "pages to ingest them.", path,
                )
            for rec in payload.get("arztPraxisDatas", []):
                parsed.append(Provider.from_json(rec))

    return merge_providers(parsed)


def merge_providers(providers: list[Provider]) -> list[Provider]:
    """Merge providers sharing a ``provider_uid`` into one record per person.

    Non-empty fields win; 116117 wins for email and geo; ``source``/``sources`` accumulate.
    Sorted by ``praxis_id`` (KVS-only rows, which have none, sort last) for determinism.
    """
    by_uid: dict[str, Provider] = {}
    for p in providers:
        uid = p.provider_uid
        if uid not in by_uid:
            by_uid[uid] = p
        else:
            by_uid[uid] = _merge_pair(by_uid[uid], p)
    return sorted(by_uid.values(), key=lambda p: (p.praxis_id is None, p.praxis_id or 0))


def apply_providers_to_db(providers: list[Provider], db: str) -> UpsertStats:
    """Open the DB, upsert the providers, close, and return the change report."""
    conn = init_db(db)
    try:
        return upsert_providers(conn, providers)
    finally:
        conn.close()


def _merge_pair(a: Provider, b: Provider) -> Provider:
    """Merge two Providers with the same uid. 116117 is authoritative for email/geo."""
    base, other = (a, b) if a.source.startswith("116117") else (b, a)

    def pick(field: str) -> str:
        return getattr(base, field) or getattr(other, field) or ""

    sources = {**other.sources, **base.sources}
    source = ",".join(sorted(sources))
    return replace(
        base,
        anrede=pick("anrede"), titel=pick("titel"), vorname=pick("vorname"),
        name=pick("name"), namezusatz=pick("namezusatz"), geschlecht=pick("geschlecht"),
        email=base.email or other.email,
        tel=pick("tel"), fax=pick("fax"), handy=pick("handy"), web=pick("web"),
        strasse=pick("strasse"), hausnummer=pick("hausnummer"),
        plz=pick("plz"), ort=pick("ort"),
        lat=base.lat if base.lat is not None else other.lat,
        lon=base.lon if base.lon is not None else other.lon,
        distance_m=base.distance_m if base.distance_m is not None else other.distance_m,
        geoeffnet=pick("geoeffnet"),
        fachgebiete=base.fachgebiete or other.fachgebiete,
        psy=base.psy or other.psy,
        sprechzeiten=base.sprechzeiten or other.sprechzeiten,
        praxis_id=base.praxis_id if base.praxis_id is not None else other.praxis_id,
        source=source,
        sources=sources,
    )
