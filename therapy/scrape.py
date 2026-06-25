"""Adaptive crawler for the 116117 ``/api/data`` therapist search.

The endpoint never paginates: it returns at most ``CAP`` (120) results, the nearest ones
to the search centre sorted by ``distance`` ascending, and sets ``moreResults: true`` when
it truncated. To recover *every* provider in an area we therefore tile space and merge:

* Query a tile's centre. If ``moreResults`` is false the response contained **all**
  providers within the query radius, so that disk is fully captured.
* If it is true (the 120 cap bit) we cannot trust coverage, so the tile is split into four
  quadrants and each is visited recursively until the cap stops biting.

The request needs two things a browser supplies and a script must reproduce:

* **Basic auth** — a static credential baked into the SPA (``bdps:fkr493mvg_f``).
* **``req-val`` header** — lightweight obfuscation the front-end derives from the search
  position and the current clock (see :func:`req_val_plz` / :func:`req_val_latlon`). The
  server re-derives it from the request body, so it must match the position we send.

``req_val_plz`` reproduces both values captured in ``data/request_har.json`` exactly, which
is what the unit tests pin.
"""

from __future__ import annotations

import base64
import json
import logging
import math
import random
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)

API_URL = "https://arztsuche.116117.de/api/data"
# Static Basic credential the SPA ships to every visitor (decodes to bdps:fkr493mvg_f).
AUTH_HEADER = "Basic YmRwczpma3I0OTNtdmdfZg=="
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36"
)

CAP = 120  # Hard server-side result limit; a full page means "more exist".
EARTH_KM_PER_DEG_LAT = 111.32
# The API only accepts these radii (the SPA's Umkreis dropdown); any other value 500s.
ALLOWED_RADII_KM = (5, 10, 25, 50, 100, 900)

# Default filter: Verhaltenstherapie (ptv=V) + Erwachsene (pta=E), matching the saved
# search_results.json the rest of the pipeline already understands.
DEFAULT_FILTERS: list[dict[str, Any]] = [
    {"title": "Psychotherapie: Verfahren", "fieldName": "ptv", "selectedCodes": ["V"]},
    {"title": "Psychotherapie: Altersgruppe", "fieldName": "pta", "selectedCodes": ["E"]},
]


# --------------------------------------------------------------------------- req-val


def _b64(text: str) -> str:
    return base64.b64encode(text.encode()).decode()


def _now_ms() -> int:
    return int(time.time() * 1000)


def req_val_plz(plz: str, *, now_ms: int | None = None) -> str:
    """Reproduce the SPA's ``cOP`` token for a PLZ/OSM search position.

    ``btoa(plz[-1] + ms[-1] + ms[-2] + ms[-3] + plz[0])`` where ``ms`` is the current epoch
    in milliseconds. Verified against the two tokens captured in the HAR.
    """
    ms = str(_now_ms() if now_ms is None else now_ms)
    return _b64(plz[-1] + ms[-1] + ms[-2] + ms[-3] + plz[0])


def req_val_latlon(lat: float, lon: float, *, now_ms: int | None = None) -> str:
    """Reproduce the SPA's ``cLL`` token for a coordinate search position.

    Mirrors the front-end exactly, including its ``lat += 1.1`` / ``lon += 2.3`` offsets and
    its interleaving of position digits with three digits of the clock.
    """
    lat += 1.1
    lon += 2.3
    ms = str(_now_ms() if now_ms is None else now_ms)
    lat_s, lon_s = str(lat), str(lon)
    lat_int, _, lat_frac = lat_s.partition(".")
    lon_int, _, lon_frac = lon_s.partition(".")
    a = lat_int[-1]
    n = lat_frac[0] if lat_frac else "0"
    l = lon_int[-1]
    c = lon_frac[0] if lon_frac else "0"
    return _b64(a + ms[-1] + l + ms[-2] + n + ms[-3] + c)


# ------------------------------------------------------------------------- geometry


def km_per_deg_lon(lat_deg: float) -> float:
    """Kilometres per degree of longitude at a given latitude."""
    return EARTH_KM_PER_DEG_LAT * math.cos(math.radians(lat_deg))


def snap_radius_km(needed_km: float) -> int:
    """Smallest API-allowed radius covering ``needed_km`` (falls back to the widest)."""
    for r in ALLOWED_RADII_KM:
        if r >= needed_km:
            return r
    return ALLOWED_RADII_KM[-1]


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> int:
    """Great-circle distance between two points in metres (rounded)."""
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)))


# --------------------------------------------------------------------------- dedupe


def provider_key(rec: dict[str, Any]) -> tuple[str, ...]:
    """Stable identity for a provider across tiles.

    The record's ``id`` is positional (it renumbers per query) and ``distance`` is relative
    to the query centre, so neither can identify a provider across overlapping tiles. Name +
    address is stable, so that is the dedupe key (case/space-normalised).
    """
    def norm(field_name: str) -> str:
        return str(rec.get(field_name, "") or "").strip().lower()

    return (
        norm("name"),
        norm("vorname"),
        norm("titel"),
        norm("plz"),
        norm("strasse"),
        norm("hausnummer"),
        norm("ort"),
    )


# ----------------------------------------------------------------------------- crawl

# A search backend: (lat, lon, radius_km) -> (records, more_results).
SearchFn = Callable[[float, float, float], tuple[list[dict[str, Any]], bool]]


@dataclass
class CrawlStats:
    requests: int = 0
    leaves: int = 0
    splits: int = 0
    deepest_split_km: float = field(default=0.0)


def crawl_area(
    search: SearchFn,
    center_lat: float,
    center_lon: float,
    radius_km: float,
    *,
    cap: int = CAP,
    min_half_km: float = 0.25,
    margin: float = 1.1,
    safety: float = 0.95,
    stats: CrawlStats | None = None,
) -> list[dict[str, Any]]:
    """Adaptively tile a disk and return every unique provider inside it.

    A quadtree over a local planar km grid centred on ``(center_lat, center_lon)``. Each node
    is queried with the smallest API-allowed radius covering its square. The completeness test
    is **reach-based**, because the radius cannot go below 5 km and dense areas always exceed
    the cap: a truncated response still contains *every* provider out to its 120th-nearest
    ("reach"), so a tile is fully covered iff its farthest corner lies within that reach.
    Tiles that fail this are split into quadrants and recursed; covered tiles are leaves.
    Nodes lying entirely outside ``radius_km`` are pruned unqueried, and results are deduped
    by :func:`provider_key`.
    """
    stats = stats if stats is not None else CrawlStats()
    found: dict[tuple[str, ...], dict[str, Any]] = {}
    lon_km = km_per_deg_lon(center_lat)

    def to_latlon(x_km: float, y_km: float) -> tuple[float, float]:
        return center_lat + y_km / EARTH_KM_PER_DEG_LAT, center_lon + x_km / lon_km

    def visit(x_km: float, y_km: float, half_km: float) -> None:
        # Prune nodes whose nearest corner is beyond the target disk.
        nearest = math.hypot(max(0.0, abs(x_km) - half_km), max(0.0, abs(y_km) - half_km))
        if nearest > radius_km:
            return

        lat, lon = to_latlon(x_km, y_km)
        corner_km = half_km * math.sqrt(2)  # centre-to-corner distance the tile must cover
        r_km = snap_radius_km(corner_km * margin)
        records, more = search(lat, lon, r_km)
        stats.requests += 1
        for rec in records:
            found.setdefault(provider_key(rec), rec)

        # Trustworthy coverage: the whole radius when not truncated, else only out to the
        # farthest result we actually received (its 120th-nearest distance).
        if more and records:
            reach_km = max(
                haversine_m(lat, lon, rec["lat"], rec["lon"]) / 1000
                for rec in records
                if rec.get("lat") is not None and rec.get("lon") is not None
            )
        else:
            reach_km = float(r_km)

        covered = reach_km * safety >= corner_km
        if not covered and half_km > min_half_km:
            stats.splits += 1
            stats.deepest_split_km = max(stats.deepest_split_km, half_km)
            q = half_km / 2
            for dx, dy in ((-q, -q), (-q, q), (q, -q), (q, q)):
                visit(x_km + dx, y_km + dy, q)
        else:
            stats.leaves += 1
            if not covered:
                logger.warning(
                    "Tile at (%.4f, %.4f) not fully covered at min resolution %.2f km "
                    "(reach %.2f km < corner %.2f km); some providers here may be missed.",
                    lat, lon, half_km, reach_km, corner_km,
                )

    visit(0.0, 0.0, radius_km)
    return list(found.values())


# ------------------------------------------------------------------------- HTTP client


class SearchClient:
    """Live ``/api/data`` backend usable as a :data:`SearchFn`.

    Sends coordinate (``LATLON``) searches with a freshly generated ``req-val`` and sleeps a
    randomised ``delay`` between requests to stay polite. Construct, then pass ``.search`` to
    :func:`crawl_area`.
    """

    def __init__(
        self,
        filters: Iterable[dict[str, Any]] | None = None,
        *,
        delay_range: tuple[float, float] = (2.0, 5.0),
        timeout: float = 30.0,
        max_retries: int = 4,
        sleep: Callable[[float], None] = time.sleep,
        opener: Callable[[urllib.request.Request, float], Any] | None = None,
    ) -> None:
        self.filters = list(DEFAULT_FILTERS if filters is None else filters)
        self.delay_range = delay_range
        self.timeout = timeout
        self.max_retries = max_retries
        self._sleep = sleep
        self._open = opener or (lambda req, to: urllib.request.urlopen(req, timeout=to))
        self._first = True

    def search(self, lat: float, lon: float, r_km: float) -> tuple[list[dict[str, Any]], bool]:
        """Query one tile, retrying transient failures with exponential backoff.

        The server returns sporadic 500s under load; aborting a multi-hundred-request crawl
        on one of those would waste all prior progress, so up to ``max_retries`` retries are
        made (a fresh ``req-val`` per attempt, since it is clock-derived).
        """
        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            if not self._first or attempt:
                # No wait before the very first request; otherwise the polite delay, escalated
                # on retries so a struggling server gets breathing room.
                base = random.uniform(*self.delay_range)
                self._sleep(base * (2**attempt) if attempt else base)
            self._first = False
            try:
                return self._search_once(lat, lon, r_km)
            except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ConnectionError) as e:
                last_exc = e
                logger.warning("Search (%.4f, %.4f) attempt %d failed: %s", lat, lon, attempt + 1, e)
        assert last_exc is not None
        raise last_exc

    def _search_once(self, lat: float, lon: float, r_km: float) -> tuple[list[dict[str, Any]], bool]:
        body = {
            "r": snap_radius_km(r_km),
            "locType": "LATLON",
            "lat": lat,
            "lon": lon,
            "plz": None,
            "osmId": None,
            "osmType": None,
            "filterSelections": self.filters,
            "locOrigin": "USER_INPUT",
            "searchTrigger": "SEARCH_BTN_MAIN",
            "viaDeeplink": False,
        }
        req = urllib.request.Request(
            API_URL,
            data=json.dumps(body).encode(),
            method="POST",
            headers={
                "authorization": AUTH_HEADER,
                "content-type": "application/json",
                "accept": "application/json, text/plain, */*",
                "origin": "https://arztsuche.116117.de",
                "referer": "https://arztsuche.116117.de/?extendedSearch=true",
                "user-agent": USER_AGENT,
                "req-val": req_val_latlon(lat, lon),
            },
        )
        with self._open(req, self.timeout) as resp:
            payload = json.loads(resp.read())
        records = payload.get("arztPraxisDatas", [])
        return records, bool(payload.get("moreResults"))


def finalize(
    records: Iterable[dict[str, Any]],
    center_lat: float,
    center_lon: float,
) -> dict[str, Any]:
    """Shape deduped records into a search_results.json-compatible payload.

    Recomputes each ``distance`` from the home centre (the per-tile distances are
    meaningless after merging), sorts nearest-first, and renumbers ``id`` so the existing
    ``ingest.load_providers`` consumes the file unchanged.
    """
    out: list[dict[str, Any]] = []
    for rec in records:
        rec = dict(rec)
        if rec.get("lat") is not None and rec.get("lon") is not None:
            rec["distance"] = haversine_m(center_lat, center_lon, rec["lat"], rec["lon"])
        out.append(rec)
    out.sort(key=lambda r: (r.get("distance") is None, r.get("distance") or 0))
    for i, rec in enumerate(out, start=1):
        rec["id"] = str(i)
    return {"arztPraxisDatas": out, "suggestions": [], "moreResults": False}
