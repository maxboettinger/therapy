"""Tests for the adaptive tiling crawler.

The ``req_val_plz`` cases pin the reverse-engineered token algorithm to the two real values
captured in ``data/request_har.json``; the crawl cases drive :func:`crawl_area` against a
synthetic provider population through a fake search backend (no network).
"""

import base64
import math

from outreach.scrape import (
    CAP,
    SearchClient,
    crawl_area,
    finalize,
    haversine_m,
    km_per_deg_lon,
    provider_key,
    req_val_latlon,
    req_val_plz,
    snap_radius_km,
)


# --------------------------------------------------------------------------- req-val


def test_req_val_plz_reproduces_captured_token_1():
    # HAR request at ...:24:57.037 with plz 04103 produced btoa("37300").
    assert req_val_plz("04103", now_ms=1_700_000_000_037) == "MzczMDA="


def test_req_val_plz_reproduces_captured_token_2():
    # HAR request at ...:31:00.679 with plz 04103 produced btoa("39760").
    assert req_val_plz("04103", now_ms=1_700_000_000_679) == "Mzk3NjA="


def test_req_val_plz_encodes_first_and_last_plz_chars():
    # Decoded token must start with last char and end with first char of the plz,
    # which is exactly what the server re-derives and validates.
    decoded = base64.b64decode(req_val_plz("12345", now_ms=1_700_000_000_111)).decode()
    assert decoded[0] == "5" and decoded[-1] == "1"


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
    assert provider_key(a) == provider_key(b)


def test_provider_key_distinguishes_different_people_same_address():
    a = {"name": "Müller", "vorname": "Anna", "strasse": "Hauptstr", "plz": "04103"}
    b = {"name": "Müller", "vorname": "Beat", "strasse": "Hauptstr", "plz": "04103"}
    assert provider_key(a) != provider_key(b)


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


def test_search_client_generates_token_and_parses(monkeypatch):
    captured = {}

    class FakeResp:
        def __init__(self, body):
            self._body = body
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return self._body

    def fake_open(req, timeout):
        captured["headers"] = {k.lower(): v for k, v in req.header_items()}
        captured["body"] = req.data
        import json as _j
        return FakeResp(_j.dumps({"arztPraxisDatas": [{"id": "1"}], "moreResults": True}).encode())

    client = SearchClient(opener=fake_open, sleep=lambda s: None)
    records, more = client.search(51.34, 12.37, 5)

    assert more is True and len(records) == 1
    assert "req-val" in captured["headers"]
    assert captured["headers"]["authorization"].startswith("Basic ")
    import json as _j
    body = _j.loads(captured["body"])
    assert body["locType"] == "LATLON" and body["r"] == 5


def test_search_client_retries_transient_500_then_succeeds():
    import urllib.error

    calls = {"n": 0}
    ok_body = b'{"arztPraxisDatas": [{"id": "1"}], "moreResults": false}'

    class FakeResp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return ok_body

    def flaky_open(req, timeout):
        calls["n"] += 1
        if calls["n"] == 1:
            raise urllib.error.HTTPError(req.full_url, 500, "Server Error", {}, None)
        return FakeResp()

    client = SearchClient(opener=flaky_open, sleep=lambda s: None, max_retries=4)
    records, more = client.search(51.0, 12.0, 5)
    assert calls["n"] == 2 and len(records) == 1 and more is False


def test_search_client_raises_after_exhausting_retries():
    import urllib.error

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

    class FakeResp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return fake_resp_body

    client = SearchClient(opener=lambda r, t: FakeResp(), sleep=lambda s: sleeps.append(s))
    client.search(51.0, 12.0, 5)
    client.search(51.0, 12.0, 5)
    assert len(sleeps) == 1  # no sleep before the first request, one before the second
