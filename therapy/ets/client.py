from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request
from collections.abc import Callable

from therapy.config import EtsConfig

BASE = "https://www.eterminservice.de/web/api/v4"

Opener = Callable[[str, dict], bytes]


class EtsError(Exception):
    """An eTerminservice request failed (auth, transport, or bad response)."""

    def __init__(self, message: str, *, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


def auth_header(code: str) -> str:
    token = base64.b64encode(f":{code}".encode()).decode()
    return f"Basic {token}"


def _default_opener(url: str, headers: dict) -> bytes:
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        raise EtsError(f"HTTP {e.code} from {url}", status=e.code) from e
    except urllib.error.URLError as e:
        raise EtsError(f"Network error reaching {url}: {e.reason}") from e


def _get(cfg: EtsConfig, path: str, opener: Opener | None) -> dict:
    opener = opener or _default_opener
    headers = {
        "Authorization": auth_header(cfg.code),
        "Accept": "application/json, text/plain, */*",
        # /status rejects requests without a Content-Type (HTTP 415
        # "Content-Type 'null' is not supported"); login/search tolerate it.
        "Content-Type": "application/json",
    }
    raw = opener(f"{BASE}{path}", headers)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise EtsError(f"Non-JSON response from {path}: {e}") from e


def login(cfg: EtsConfig, *, opener: Opener | None = None) -> dict:
    return _get(cfg, f"/login?plz={cfg.plz}", opener)


def search(cfg: EtsConfig, *, opener: Opener | None = None) -> dict:
    path = (
        f"/search?allOf=&someOf={cfg.leistungen}&plz={cfg.plz}"
        f"&daytime=00000000000000&radius={cfg.radius}"
    )
    return _get(cfg, path, opener)


def status(cfg: EtsConfig, *, opener: Opener | None = None) -> str:
    return str(_get(cfg, "/status", opener).get("status", ""))
