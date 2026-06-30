from __future__ import annotations

import base64
import json

import pytest

from therapy.config import EtsConfig
from therapy.ets import client


CFG = EtsConfig(code="ZS75-CLYJ-M75F", plz="04103", leistungen="G601,G381", radius=5)


def test_auth_header_encodes_empty_user_and_code():
    header = client.auth_header("ZS75-CLYJ-M75F")
    assert header == "Basic " + base64.b64encode(b":ZS75-CLYJ-M75F").decode()


def test_search_builds_correct_url_and_passes_auth():
    captured = {}

    def fake_opener(url, headers):
        captured["url"] = url
        captured["headers"] = headers
        return json.dumps({"praxen": {}, "slots": {}}).encode()

    client.search(CFG, opener=fake_opener)
    assert captured["url"] == (
        "https://www.eterminservice.de/web/api/v4/search"
        "?allOf=&someOf=G601,G381&plz=04103&daytime=00000000000000&radius=5"
    )
    assert captured["headers"]["Authorization"] == client.auth_header(CFG.code)


def test_login_returns_parsed_json():
    def fake_opener(url, headers):
        assert url.endswith("/login?plz=04103")
        return json.dumps({"kv": "98", "qualifikationen": ["G601"]}).encode()

    assert client.login(CFG, opener=fake_opener)["kv"] == "98"


def test_status_returns_status_string():
    def fake_opener(url, headers):
        return json.dumps({"status": "Bis zum 06.07.2026 ..."}).encode()

    assert client.status(CFG, opener=fake_opener).startswith("Bis zum")


def test_http_error_becomes_etserror():
    def boom(url, headers):
        raise client.EtsError("rejected", status=401)

    with pytest.raises(client.EtsError) as exc:
        client.login(CFG, opener=boom)
    assert exc.value.status == 401
