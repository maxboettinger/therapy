"""Tests for the adaptive tiling crawler.

The crawl cases drive :func:`crawl_area` against a
synthetic provider population through a fake search backend (no network).
"""

import base64
import json
import urllib.error

from therapy.models import normalize_identity_fields
from therapy.scrape import (
    CAP,
    SearchClient,
    crawl_area,
    finalize,
    haversine_m,
    km_per_deg_lon,
    req_val_latlon,
    snap_radius_km,
)


# --------------------------------------------------------------------------- req-val


def test_req_val_latlon_is_deterministic_for_fixed_clock():
    a = req_val_latlon(51.34, 12.37, now_ms=1_700_000_000_679)
    b = req_val_latlon(51.34, 12.37, now_ms=1_700_000_000_679)
    assert a == b
    assert base64.b64decode(a)  # valid base64


# ------------------------------------------------------------------------- geometry


def test_km_per_deg_lon_shrinks_with_latitude():
    assert km_per_deg_lon(0) > km_per_deg_lon(51) > km_per_deg_lon(80)


def test_snap_radius_only_allows_api_values():
    # The API rejects anything outside its dropdown set; snap up to the smallest that covers.
    assert snap_radius_km(1) == 5
    assert snap_radius_km(5) == 5
    assert snap_radius_km(5.1) == 10
    assert snap_radius_km(26) == 50
    assert snap_radius_km(1000) == 900


def test_haversine_known_distance():
    # ~1 deg of latitude is ~111 km.
    assert abs(haversine_m(51.0, 12.0, 52.0, 12.0) - 111_000) < 500


# --------------------------------------------------------------------------- dedupe


def test_provider_key_ignores_positional_id_and_distance():
    a = {"id": "1", "distance": 100, "name": "Müller", "vorname": "Anna",
         "strasse": "Hauptstr", "hausnummer": "1", "plz": "04103", "ort": "Leipzig"}
    b = {**a, "id": "57", "distance": 4200}
    assert normalize_identity_fields(a) == normalize_identity_fields(b)


def test_provider_key_distinguishes_different_people_same_address():
    a = {"name": "Müller", "vorname": "Anna", "strasse": "Hauptstr", "plz": "04103"}
    b = {"name": "Müller", "vorname": "Beat", "strasse": "Hauptstr", "plz": "04103"}
    assert normalize_identity_fields(a) != normalize_identity_fields(b)


# ----------------------------------------------------------------------------- crawl


class FakePopulation:
    """A synthetic set of providers; search returns the nearest ``cap`` within radius."""

    def __init__(self, providers, cap=CAP):
        # providers: list of (lat, lon) tuples
        self.providers = [
            {"id": str(i), "name": f"P{i}", "vorname": "x", "strasse": "s",
             "hausnummer": str(i), "plz": "04103", "ort": "L", "lat": la, "lon": lo}
            for i, (la, lo) in enumerate(providers)
        ]
        self.cap = cap
        self.calls = 0

    def search(self, lat, lon, r_km):
        self.calls += 1
        within = [
            (haversine_m(lat, lon, p["lat"], p["lon"]), p)
            for p in self.providers
            if haversine_m(lat, lon, p["lat"], p["lon"]) <= r_km * 1000
        ]
        within.sort(key=lambda t: t[0])
        more = len(within) > self.cap
        return [p for _, p in within[: self.cap]], more


def test_crawl_finds_all_in_sparse_area_single_query():
    # A handful of providers well inside a small disk: one query, no splitting.
    pop = FakePopulation([(51.34, 12.37), (51.345, 12.375), (51.33, 12.36)])
    found = crawl_area(pop.search, 51.34, 12.37, radius_km=5)
    assert len(found) == 3
    assert pop.calls == 1


def test_crawl_recovers_more_than_cap_via_subdivision():
    # 400 providers packed in a ~6km box around the centre — far above the 120 cap, so a
    # single query can never see them all; the quadtree must subdivide to recover every one.
    random_pts = []
    g = 20
    for i in range(g):
        for j in range(g):
            random_pts.append((51.30 + i * 0.004, 12.34 + j * 0.004))
    assert len(random_pts) == 400
    pop = FakePopulation(random_pts, cap=120)
    found = crawl_area(pop.search, 51.34, 12.37, radius_km=8)
    assert len(found) == 400, f"only recovered {len(found)} of 400"


def test_crawl_dedupes_overlapping_tiles():
    pop = FakePopulation([(51.34, 12.37)] * 1)  # single provider
    # Force overlap by using a larger radius than the cluster needs.
    found = crawl_area(pop.search, 51.34, 12.37, radius_km=10)
    assert len(found) == 1


def test_truncated_page_without_coordinates_does_not_raise():
    def search(lat, lon, r_km):
        return [{"id": "1", "name": "NoCoords"}], True

    assert len(crawl_area(search, 51.34, 12.37, radius_km=5)) == 1


def test_truncated_page_without_coordinates_is_subdivided():
    # Root page is truncated and has no usable coordinates, so its reach is unknown: the
    # tile must be split, and a provider only a child tile returns must be found.
    calls = []
    child = {"id": "2", "name": "OnlyChild", "lat": 51.34, "lon": 12.37}

    def search(lat, lon, r_km):
        calls.append(r_km)
        if len(calls) == 1:
            return [{"id": "1", "name": "NoCoords"}], True
        return [child], False

    found = crawl_area(search, 51.34, 12.37, radius_km=5)
    assert len(calls) > 1
    assert child in found


# --------------------------------------------------------------------------- finalize


def test_finalize_renumbers_and_sorts_by_recomputed_distance():
    center = (51.34, 12.37)
    recs = [
        {"id": "99", "name": "Far", "vorname": "", "strasse": "", "hausnummer": "",
         "plz": "", "ort": "", "lat": 51.40, "lon": 12.50, "distance": 1},
        {"id": "1", "name": "Near", "vorname": "", "strasse": "", "hausnummer": "",
         "plz": "", "ort": "", "lat": 51.341, "lon": 12.371, "distance": 9999},
    ]
    payload = finalize(recs, *center)
    arr = payload["arztPraxisDatas"]
    assert payload["moreResults"] is False
    assert [r["id"] for r in arr] == ["1", "2"]
    assert arr[0]["name"] == "Near"  # nearest first, by recomputed distance
    assert arr[0]["distance"] < arr[1]["distance"]


# ----------------------------------------------------------------------- SearchClient

class FakeResp:
    def __init__(self, body=b""):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self._body



def test_search_client_generates_token_and_parses(monkeypatch):
    captured = {}

    def fake_open(req, timeout):
        captured["headers"] = {k.lower(): v for k, v in req.header_items()}
        captured["body"] = req.data
        return FakeResp(json.dumps({"arztPraxisDatas": [{"id": "1"}], "moreResults": True}).encode())

    client = SearchClient(opener=fake_open, sleep=lambda s: None)
    records, more = client.search(51.34, 12.37, 5)

    assert more is True and len(records) == 1
    assert "req-val" in captured["headers"]
    assert captured["headers"]["authorization"].startswith("Basic ")
    body = json.loads(captured["body"])
    assert body["locType"] == "LATLON" and body["r"] == 5


def test_search_client_retries_transient_500_then_succeeds():
    calls = {"n": 0}
    ok_body = b'{"arztPraxisDatas": [{"id": "1"}], "moreResults": false}'

    def flaky_open(req, timeout):
        calls["n"] += 1
        if calls["n"] == 1:
            raise urllib.error.HTTPError(req.full_url, 500, "Server Error", {}, None)
        return FakeResp(ok_body)

    client = SearchClient(opener=flaky_open, sleep=lambda s: None, max_retries=4)
    records, more = client.search(51.0, 12.0, 5)
    assert calls["n"] == 2 and len(records) == 1 and more is False


def test_search_client_raises_after_exhausting_retries():
    def always_500(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 500, "Server Error", {}, None)

    client = SearchClient(opener=always_500, sleep=lambda s: None, max_retries=2)
    try:
        client.search(51.0, 12.0, 5)
        assert False, "expected HTTPError to propagate"
    except urllib.error.HTTPError as e:
        assert e.code == 500


def test_search_client_throttles_between_but_not_before_first_call(monkeypatch):
    sleeps = []
    fake_resp_body = b'{"arztPraxisDatas": [], "moreResults": false}'

    client = SearchClient(opener=lambda r, t: FakeResp(fake_resp_body), sleep=lambda s: sleeps.append(s))
    client.search(51.0, 12.0, 5)
    client.search(51.0, 12.0, 5)
    assert len(sleeps) == 1  # no sleep before the first request, one before the second
