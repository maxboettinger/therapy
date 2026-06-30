# eTerminservice Appointment Check (`termine`) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `therapy termine` command that polls the KBV eTerminservice API for a held Vermittlungscode, records found appointment slots in SQLite (deduped), and sends a Telegram alert on genuinely new slots.

**Architecture:** New `therapy/ets/` subpackage (mirrors `therapy/kvs/`): `client.py` (stdlib `urllib` HTTP), `parse.py` (pure response→`Slot` extraction + identity hash), `notify.py` (Telegram via `urllib`), `check.py` (orchestration + dedupe). New `EtsConfig`/`TelegramConfig` in `config.py`, an `ets_slots` table in `store.py`, a `render_termine` renderer in `ui.py`, and a thin CLI in `therapy/cli/ets.py`.

**Tech Stack:** Python 3.14, `uv`, stdlib `urllib.request`/`hashlib`/`sqlite3`, `click`, `rich`, `pytest`. No new dependencies.

## Global Constraints

- Python `>=3.14`; run everything through `uv run`.
- Every module starts with `from __future__ import annotations`; use modern type hints (`X | None`).
- No new third-party dependencies — HTTP is stdlib `urllib.request` (consistent with `imap_reader.py` using `imaplib`).
- All user-facing output goes through `therapy/ui.py` (rich); never bare `print`/`click.echo`. Reference Theme style names, not raw colours.
- Config dataclasses are `@dataclass(frozen=True)`, loaded via the existing `_require()`/`_require_int()` helpers in `config.py` (raise `ValueError` on missing/empty var).
- `data/outreach.db` and `.env` are gitignored — never commit them.
- This polls a real KBV service for a real person. `--dry-run` performs no DB write and no Telegram send. Live `termine` records and pings only on an explicit (non-dry) run.
- API base URL: `https://www.eterminservice.de/web/api/v4`. Auth: HTTP Basic, empty username, password = the Vermittlungscode (`Authorization: Basic base64(":<CODE>")`).
- Booking URL for a slot's practice (used in the Telegram message): `https://www.eterminservice.de/terminservice/suche/<CODE>/<PLZ>/<LEISTUNGEN>`.

---

### Task 1: `ets_slots` table + store helpers

**Files:**
- Modify: `therapy/store.py` (add table DDL near the other `_CREATE_*` blocks ~line 135; register in `init_db` ~line 173; add helpers near other helpers)
- Test: `tests/test_store_ets.py` (create)

**Interfaces:**
- Consumes: `store.init_db(db_path) -> sqlite3.Connection` (existing).
- Produces:
  - `store.upsert_ets_slot(conn, *, slot_uid: str, praxis_name: str, bsnr: str | None, slot_datetime: str | None, termin_typ: str | None, raw_json: str) -> bool` — inserts a new slot or refreshes `last_seen_at`/clears `gone_at` on an existing one. Returns `True` iff this is a **new opening** (row did not exist, OR existed with a non-NULL `gone_at` that is now being cleared — i.e. a reappearance).
  - `store.mark_ets_slots_gone(conn, open_uids: set[str]) -> int` — sets `gone_at = CURRENT_TIMESTAMP` on every row whose `gone_at IS NULL` and whose `slot_uid` is **not** in `open_uids`. Returns the count flipped.
  - `store.mark_ets_slot_notified(conn, slot_uid: str) -> None` — stamps `notified_at = CURRENT_TIMESTAMP`.
  - `store.select_open_ets_slots(conn) -> list[sqlite3.Row]` — rows with `gone_at IS NULL`, ordered by `slot_datetime`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_store_ets.py
from __future__ import annotations

from therapy import store


def _conn(tmp_path):
    return store.init_db(str(tmp_path / "outreach.db"))


def test_new_slot_returns_true_then_false_when_seen_again(tmp_path):
    conn = _conn(tmp_path)
    args = dict(slot_uid="abc123", praxis_name="Praxis A", bsnr="123456789",
                slot_datetime="2026-07-02T10:00", termin_typ="PRAESENZTERMIN", raw_json="{}")
    assert store.upsert_ets_slot(conn, **args) is True   # first sighting = new
    assert store.upsert_ets_slot(conn, **args) is False  # still open = not new


def test_gone_then_reappear_counts_as_new(tmp_path):
    conn = _conn(tmp_path)
    args = dict(slot_uid="abc123", praxis_name="Praxis A", bsnr=None,
                slot_datetime="2026-07-02T10:00", termin_typ=None, raw_json="{}")
    store.upsert_ets_slot(conn, **args)
    assert store.mark_ets_slots_gone(conn, open_uids=set()) == 1   # vanished
    assert store.upsert_ets_slot(conn, **args) is True             # reappeared = new again


def test_mark_gone_only_touches_absent_open_slots(tmp_path):
    conn = _conn(tmp_path)
    common = dict(praxis_name="P", bsnr=None, slot_datetime=None, termin_typ=None, raw_json="{}")
    store.upsert_ets_slot(conn, slot_uid="keep", **common)
    store.upsert_ets_slot(conn, slot_uid="drop", **common)
    assert store.mark_ets_slots_gone(conn, open_uids={"keep"}) == 1
    open_uids = {r["slot_uid"] for r in store.select_open_ets_slots(conn)}
    assert open_uids == {"keep"}


def test_notified_stamp_is_set(tmp_path):
    conn = _conn(tmp_path)
    store.upsert_ets_slot(conn, slot_uid="x", praxis_name="P", bsnr=None,
                          slot_datetime=None, termin_typ=None, raw_json="{}")
    store.mark_ets_slot_notified(conn, "x")
    row = store.select_open_ets_slots(conn)[0]
    assert row["notified_at"] is not None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_store_ets.py -v`
Expected: FAIL with `AttributeError: module 'therapy.store' has no attribute 'upsert_ets_slot'`

- [ ] **Step 3: Add the table DDL**

In `therapy/store.py`, after the `_CREATE_CONTACT_ATTEMPTS_INDEX` block (~line 137):

```python
_CREATE_ETS_SLOTS = """
CREATE TABLE IF NOT EXISTS ets_slots (
    slot_uid      TEXT PRIMARY KEY,
    praxis_name   TEXT,
    bsnr          TEXT,
    slot_datetime TEXT,
    termin_typ    TEXT,
    raw_json      TEXT NOT NULL,
    first_seen_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    gone_at       DATETIME,
    notified_at   DATETIME
);
"""
```

- [ ] **Step 4: Register the table in `init_db`**

In `therapy/store.py`, inside `init_db`, after the `conn.execute(_CREATE_CONTACT_ATTEMPTS_INDEX)` line (~line 174) and before `conn.commit()`:

```python
    conn.execute(_CREATE_ETS_SLOTS)
```

- [ ] **Step 5: Add the helper functions**

Add near the other store helpers (e.g. after the contact-attempts helpers). Use a single SELECT-then-branch so the new/reappear signal is correct:

```python
def upsert_ets_slot(
    conn: sqlite3.Connection,
    *,
    slot_uid: str,
    praxis_name: str,
    bsnr: str | None,
    slot_datetime: str | None,
    termin_typ: str | None,
    raw_json: str,
) -> bool:
    """Insert a slot or refresh an existing one. Returns True iff it is a NEW opening
    (never seen before, or previously marked gone and now reappearing)."""
    row = conn.execute(
        "SELECT gone_at FROM ets_slots WHERE slot_uid = ?", (slot_uid,)
    ).fetchone()
    if row is None:
        conn.execute(
            """INSERT INTO ets_slots
                   (slot_uid, praxis_name, bsnr, slot_datetime, termin_typ, raw_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (slot_uid, praxis_name, bsnr, slot_datetime, termin_typ, raw_json),
        )
        conn.commit()
        return True
    is_reappearance = row["gone_at"] is not None
    conn.execute(
        """UPDATE ets_slots
              SET last_seen_at = CURRENT_TIMESTAMP,
                  gone_at = NULL,
                  praxis_name = ?, bsnr = ?, slot_datetime = ?, termin_typ = ?, raw_json = ?
            WHERE slot_uid = ?""",
        (praxis_name, bsnr, slot_datetime, termin_typ, raw_json, slot_uid),
    )
    if is_reappearance:
        # Reappearing slot must be alerted again: reset notified_at.
        conn.execute("UPDATE ets_slots SET notified_at = NULL WHERE slot_uid = ?", (slot_uid,))
    conn.commit()
    return is_reappearance


def mark_ets_slots_gone(conn: sqlite3.Connection, open_uids: set[str]) -> int:
    """Flip every currently-open slot not in open_uids to gone. Returns rows flipped."""
    open_rows = conn.execute(
        "SELECT slot_uid FROM ets_slots WHERE gone_at IS NULL"
    ).fetchall()
    stale = [r["slot_uid"] for r in open_rows if r["slot_uid"] not in open_uids]
    for uid in stale:
        conn.execute(
            "UPDATE ets_slots SET gone_at = CURRENT_TIMESTAMP WHERE slot_uid = ?", (uid,)
        )
    conn.commit()
    return len(stale)


def mark_ets_slot_notified(conn: sqlite3.Connection, slot_uid: str) -> None:
    conn.execute(
        "UPDATE ets_slots SET notified_at = CURRENT_TIMESTAMP WHERE slot_uid = ?", (slot_uid,)
    )
    conn.commit()


def select_open_ets_slots(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM ets_slots WHERE gone_at IS NULL ORDER BY slot_datetime"
    ).fetchall()
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `uv run pytest tests/test_store_ets.py -v`
Expected: PASS (4 passed)

- [ ] **Step 7: Commit**

```bash
git add therapy/store.py tests/test_store_ets.py
git commit -m "feat: ets_slots table + dedupe-aware store helpers"
```

---

### Task 2: `EtsConfig` + `TelegramConfig`

**Files:**
- Modify: `therapy/config.py` (add two dataclasses + loaders at the end)
- Test: `tests/test_config.py` (append tests)

**Interfaces:**
- Consumes: `_require`, `_require_int` (existing in `config.py`).
- Produces:
  - `config.EtsConfig(code: str, plz: str, leistungen: str, radius: int)` + `config.load_ets_config() -> EtsConfig` reading `ETS_CODE`, `ETS_PLZ`, `ETS_LEISTUNGEN`, `ETS_RADIUS` (default `5` when unset).
  - `config.TelegramConfig(bot_token: str, chat_id: str)` + `config.load_telegram_config() -> TelegramConfig` reading `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_config.py`:

```python
def test_load_ets_config_reads_env(monkeypatch):
    from therapy import config
    monkeypatch.setenv("ETS_CODE", "ZS75-CLYJ-M75F")
    monkeypatch.setenv("ETS_PLZ", "04103")
    monkeypatch.setenv("ETS_LEISTUNGEN", "G601,G381")
    monkeypatch.setenv("ETS_RADIUS", "10")
    cfg = config.load_ets_config()
    assert cfg.code == "ZS75-CLYJ-M75F"
    assert cfg.plz == "04103"
    assert cfg.leistungen == "G601,G381"
    assert cfg.radius == 10


def test_load_ets_config_defaults_radius_to_5(monkeypatch):
    from therapy import config
    monkeypatch.setenv("ETS_CODE", "X")
    monkeypatch.setenv("ETS_PLZ", "04103")
    monkeypatch.setenv("ETS_LEISTUNGEN", "G601")
    monkeypatch.delenv("ETS_RADIUS", raising=False)
    assert config.load_ets_config().radius == 5


def test_load_ets_config_missing_code_raises(monkeypatch):
    from therapy import config
    monkeypatch.delenv("ETS_CODE", raising=False)
    monkeypatch.setenv("ETS_PLZ", "04103")
    monkeypatch.setenv("ETS_LEISTUNGEN", "G601")
    import pytest
    with pytest.raises(ValueError, match="ETS_CODE"):
        config.load_ets_config()


def test_load_telegram_config_reads_env(monkeypatch):
    from therapy import config
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")
    cfg = config.load_telegram_config()
    assert cfg.bot_token == "123:abc"
    assert cfg.chat_id == "999"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_config.py -k "ets or telegram" -v`
Expected: FAIL with `AttributeError: module 'therapy.config' has no attribute 'load_ets_config'`

- [ ] **Step 3: Implement the configs**

Append to `therapy/config.py`:

```python
@dataclass(frozen=True)
class EtsConfig:
    code: str
    plz: str
    leistungen: str  # comma-separated Leistungsmerkmale, e.g. "G601,G381"
    radius: int


def load_ets_config() -> EtsConfig:
    raw_radius = os.getenv("ETS_RADIUS")
    radius = 5 if not raw_radius else int(raw_radius)
    return EtsConfig(
        code=_require("ETS_CODE"),
        plz=_require("ETS_PLZ"),
        leistungen=_require("ETS_LEISTUNGEN"),
        radius=radius,
    )


@dataclass(frozen=True)
class TelegramConfig:
    bot_token: str
    chat_id: str


def load_telegram_config() -> TelegramConfig:
    return TelegramConfig(
        bot_token=_require("TELEGRAM_BOT_TOKEN"),
        chat_id=_require("TELEGRAM_CHAT_ID"),
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_config.py -k "ets or telegram" -v`
Expected: PASS (4 passed)

- [ ] **Step 5: Commit**

```bash
git add therapy/config.py tests/test_config.py
git commit -m "feat: EtsConfig + TelegramConfig loaders"
```

---

### Task 3: `ets/parse.py` — Slot extraction + identity

**Files:**
- Create: `therapy/ets/__init__.py` (empty)
- Create: `therapy/ets/parse.py`
- Create: `tests/ets/__init__.py` (empty)
- Create: `tests/ets/fixtures/search_empty.json` (the real captured empty response)
- Create: `tests/ets/fixtures/search_populated.json` (synthesized — flagged for validation against first real hit)
- Test: `tests/ets/test_parse.py`

**Interfaces:**
- Consumes: nothing (pure module).
- Produces:
  - `ets.parse.Slot` — frozen dataclass: `praxis_name: str`, `bsnr: str | None`, `slot_datetime: str | None`, `termin_typ: str | None`, `raw: dict`.
  - `ets.parse.extract_slots(response: dict) -> list[Slot]`.
  - `ets.parse.slot_identity(slot: Slot) -> str` — 16-hex SHA-1 over `(praxis_name, bsnr, slot_datetime, termin_typ)`.
  - `ets.parse.has_availability(response: dict) -> bool`.

> **Inferred-schema note for the implementer:** No populated `search` response could be observed (nothing was bookable at design time). `extract_slots` therefore reads defensively: a "practice" is any value in `response["praxen"]`; its slot list is found under whichever of `slots`, `termine`, `freieTermine` exists (else treat the practice dict itself as one slot). Each practice value may be a dict with `name`/`praxisname` and `bsnr`; each slot a dict with a datetime under `datum`/`termin`/`start`/`zeitpunkt` and a type under `terminTyp`/`typ`. Always retain the original dict in `Slot.raw`. The fixture below encodes this assumed shape; tighten both once a real slot is seen.

- [ ] **Step 1: Create the empty fixture (real captured response)**

`tests/ets/fixtures/search_empty.json`:

```json
{"freiTextSuche": false, "leistungsfilter": null, "praxen": {},
 "requestInfo": {"bsnr": null, "daytime": "00000000000000", "dringlichkeit": null,
   "gesuchteLeistungsmerkmale": ["G601", "G381"],
   "gesuchterTagVon": "2026-06-30T16:42:09", "gesuchterTagBis": "2026-08-04T16:42:09",
   "radius": 5},
 "slots": {"default": {}, "additional": {}, "freeToUseForPraxis": {}},
 "terminprofile": {}}
```

- [ ] **Step 2: Create the synthesized populated fixture**

`tests/ets/fixtures/search_populated.json` (INFERRED shape — validate against first real hit):

```json
{"freiTextSuche": false, "leistungsfilter": null,
 "praxen": {
   "722211100": {"name": "Praxis Dr. Mueller", "bsnr": "722211100",
     "slots": [
       {"datum": "2026-07-02T10:00:00", "terminTyp": "PRAESENZTERMIN"},
       {"datum": "2026-07-03T14:30:00", "terminTyp": "PRAESENZTERMIN"}
     ]},
   "722211200": {"name": "Praxis Schmidt", "bsnr": "722211200",
     "slots": [{"datum": "2026-07-04T09:00:00", "terminTyp": "PRAESENZTERMIN"}]}
 },
 "requestInfo": {"bsnr": null, "daytime": "00000000000000", "dringlichkeit": "DRINGEND",
   "gesuchteLeistungsmerkmale": ["G601"], "radius": 5},
 "slots": {"default": {}, "additional": {}, "freeToUseForPraxis": {}},
 "terminprofile": {}}
```

- [ ] **Step 3: Write the failing test**

`tests/ets/test_parse.py`:

```python
from __future__ import annotations

import json
from pathlib import Path

from therapy.ets import parse

FIX = Path(__file__).parent / "fixtures"


def _load(name):
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def test_empty_response_has_no_availability():
    resp = _load("search_empty.json")
    assert parse.has_availability(resp) is False
    assert parse.extract_slots(resp) == []


def test_populated_response_extracts_all_slots():
    resp = _load("search_populated.json")
    slots = parse.extract_slots(resp)
    assert parse.has_availability(resp) is True
    assert len(slots) == 3
    names = {s.praxis_name for s in slots}
    assert names == {"Praxis Dr. Mueller", "Praxis Schmidt"}
    first = next(s for s in slots if s.slot_datetime == "2026-07-02T10:00:00")
    assert first.bsnr == "722211100"
    assert first.termin_typ == "PRAESENZTERMIN"
    assert first.raw["datum"] == "2026-07-02T10:00:00"


def test_slot_identity_is_stable_and_distinct():
    resp = _load("search_populated.json")
    slots = parse.extract_slots(resp)
    ids = [parse.slot_identity(s) for s in slots]
    assert all(len(i) == 16 for i in ids)
    assert len(set(ids)) == 3                       # all distinct
    assert parse.slot_identity(slots[0]) == parse.slot_identity(slots[0])  # deterministic
```

- [ ] **Step 4: Run test to verify it fails**

Run: `uv run pytest tests/ets/test_parse.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.ets'`

- [ ] **Step 5: Create the package + implement parse**

`therapy/ets/__init__.py`: empty file.
`tests/ets/__init__.py`: empty file.

`therapy/ets/parse.py`:

```python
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
```

- [ ] **Step 6: Run tests to verify they pass**

Run: `uv run pytest tests/ets/test_parse.py -v`
Expected: PASS (3 passed)

- [ ] **Step 7: Commit**

```bash
git add therapy/ets/__init__.py therapy/ets/parse.py tests/ets/
git commit -m "feat: ets response parser (slot extraction + identity)"
```

---

### Task 4: `ets/client.py` — HTTP client

**Files:**
- Create: `therapy/ets/client.py`
- Test: `tests/ets/test_client.py`

**Interfaces:**
- Consumes: `config.EtsConfig` (Task 2).
- Produces:
  - `ets.client.EtsError(Exception)` — carries `.status: int | None` and a message.
  - `ets.client.BASE = "https://www.eterminservice.de/web/api/v4"`.
  - `ets.client.auth_header(code: str) -> str` — returns `"Basic <b64>"` for `:<code>`.
  - `ets.client.login(cfg, *, opener=None) -> dict` — GET `/login?plz=`; returns parsed JSON; raises `EtsError` on HTTP error.
  - `ets.client.search(cfg, *, opener=None) -> dict` — GET `/search?allOf=&someOf=&plz=&daytime=00000000000000&radius=`; returns parsed JSON.
  - `ets.client.status(cfg, *, opener=None) -> str` — GET `/status`; returns the `status` string.
  - `opener` is an optional callable `(url: str, headers: dict) -> bytes` for test injection; the default uses `urllib.request`.

- [ ] **Step 1: Write the failing test**

`tests/ets/test_client.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/ets/test_client.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.ets.client'`

- [ ] **Step 3: Implement the client**

`therapy/ets/client.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/ets/test_client.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit**

```bash
git add therapy/ets/client.py tests/ets/test_client.py
git commit -m "feat: ets HTTP client (login/search/status, basic auth)"
```

---

### Task 5: `ets/notify.py` — Telegram notification

**Files:**
- Create: `therapy/ets/notify.py`
- Test: `tests/ets/test_notify.py`

**Interfaces:**
- Consumes: `config.TelegramConfig` (Task 2), `ets.parse.Slot` (Task 3), `ets.client.EtsError` (Task 4).
- Produces:
  - `ets.notify.format_slots_message(slots: list[Slot], *, status: str, booking_url: str) -> str`.
  - `ets.notify.send_telegram(cfg, text, *, sender=None) -> None` — POSTs to the Telegram Bot API; `sender` is an optional callable `(url: str, data: bytes) -> bytes` for test injection. Raises `EtsError` if the API response is not `{"ok": true}`.

- [ ] **Step 1: Write the failing test**

`tests/ets/test_notify.py`:

```python
from __future__ import annotations

import json
from urllib.parse import parse_qs, urlparse

import pytest

from therapy.config import TelegramConfig
from therapy.ets import notify
from therapy.ets.client import EtsError
from therapy.ets.parse import Slot

CFG = TelegramConfig(bot_token="123:abc", chat_id="999")
SLOTS = [
    Slot("Praxis Mueller", "722211100", "2026-07-02T10:00:00", "PRAESENZTERMIN", {}),
    Slot("Praxis Schmidt", "722211200", "2026-07-04T09:00:00", "PRAESENZTERMIN", {}),
]


def test_message_lists_count_practices_and_url():
    msg = notify.format_slots_message(
        SLOTS, status="Bis zum 06.07.2026 ...", booking_url="https://book/here"
    )
    assert "2" in msg
    assert "Praxis Mueller" in msg
    assert "2026-07-02" in msg
    assert "https://book/here" in msg
    assert "Bis zum 06.07.2026" in msg


def test_send_telegram_posts_to_api_and_succeeds():
    captured = {}

    def fake_sender(url, data):
        captured["url"] = url
        captured["data"] = data
        return json.dumps({"ok": True, "result": {}}).encode()

    notify.send_telegram(CFG, "hello", sender=fake_sender)
    assert captured["url"] == "https://api.telegram.org/bot123:abc/sendMessage"
    fields = parse_qs(captured["data"].decode())
    assert fields["chat_id"] == ["999"]
    assert fields["text"] == ["hello"]


def test_send_telegram_raises_on_api_error():
    def fake_sender(url, data):
        return json.dumps({"ok": False, "description": "chat not found"}).encode()

    with pytest.raises(EtsError, match="chat not found"):
        notify.send_telegram(CFG, "hello", sender=fake_sender)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/ets/test_notify.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.ets.notify'`

- [ ] **Step 3: Implement notify**

`therapy/ets/notify.py`:

```python
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable

from therapy.config import TelegramConfig
from therapy.ets.client import EtsError
from therapy.ets.parse import Slot

Sender = Callable[[str, bytes], bytes]


def format_slots_message(slots: list[Slot], *, status: str, booking_url: str) -> str:
    lines = [f"🩺 {len(slots)} Therapie-Termin(e) verfügbar!", ""]
    for s in slots:
        when = s.slot_datetime or "Zeit unbekannt"
        lines.append(f"• {s.praxis_name} — {when}")
    lines += ["", status, "", f"Buchen: {booking_url}"]
    return "\n".join(lines)


def _default_sender(url: str, data: bytes) -> bytes:
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()
    except urllib.error.URLError as e:
        raise EtsError(f"Telegram request failed: {e}") from e


def send_telegram(cfg: TelegramConfig, text: str, *, sender: Sender | None = None) -> None:
    sender = sender or _default_sender
    url = f"https://api.telegram.org/bot{cfg.bot_token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": cfg.chat_id, "text": text}).encode()
    raw = sender(url, data)
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as e:
        raise EtsError(f"Telegram returned non-JSON: {e}") from e
    if not payload.get("ok"):
        raise EtsError(f"Telegram error: {payload.get('description', 'unknown')}")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/ets/test_notify.py -v`
Expected: PASS (3 passed)

- [ ] **Step 5: Commit**

```bash
git add therapy/ets/notify.py tests/ets/test_notify.py
git commit -m "feat: telegram notification for available slots"
```

---

### Task 6: `ets/check.py` — orchestration + dedupe

**Files:**
- Create: `therapy/ets/check.py`
- Test: `tests/ets/test_check.py`

**Interfaces:**
- Consumes: `config.EtsConfig`, `config.TelegramConfig`, `ets.client` (`login`/`search`/`status`/`EtsError`), `ets.parse` (`extract_slots`/`slot_identity`/`Slot`), `ets.notify` (`send_telegram`/`format_slots_message`), `store` (`upsert_ets_slot`/`mark_ets_slots_gone`/`mark_ets_slot_notified`).
- Produces:
  - `ets.check.CheckResult` — frozen dataclass: `open_slots: list[Slot]`, `new_slots: list[Slot]`, `gone_count: int`, `status: str`, `notified: bool`.
  - `ets.check.booking_url(cfg: EtsConfig) -> str`.
  - `ets.check.run_check(ets_cfg, telegram_cfg, conn, *, dry_run: bool, notify: bool, client=None, notifier=None) -> CheckResult` — `client`/`notifier` injectable modules/callables for tests; default to the real `ets.client` and `ets.notify.send_telegram`.

- [ ] **Step 1: Write the failing test**

`tests/ets/test_check.py`:

```python
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from therapy import store
from therapy.config import EtsConfig, TelegramConfig
from therapy.ets import check

FIX = Path(__file__).parent / "fixtures"
ETS = EtsConfig(code="ZS75-CLYJ-M75F", plz="04103", leistungen="G601", radius=5)
TG = TelegramConfig(bot_token="t", chat_id="c")


def _populated():
    return json.loads((FIX / "search_populated.json").read_text())


def _empty():
    return json.loads((FIX / "search_empty.json").read_text())


def _fake_client(search_response):
    return SimpleNamespace(
        login=lambda cfg: {"kv": "98"},
        search=lambda cfg: search_response,
        status=lambda cfg: "Bis zum 06.07.2026 ...",
        EtsError=check.client.EtsError,
    )


def test_first_run_records_and_notifies(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    sent = []
    res = check.run_check(
        ETS, TG, conn, dry_run=False, notify=True,
        client=_fake_client(_populated()),
        notifier=lambda cfg, text: sent.append(text),
    )
    assert len(res.new_slots) == 3
    assert res.notified is True
    assert len(sent) == 1 and "verfügbar" in sent[0]
    assert len(store.select_open_ets_slots(conn)) == 3


def test_second_identical_run_records_no_new_and_does_not_notify(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    common = dict(dry_run=False, notify=True, client=_fake_client(_populated()))
    check.run_check(ETS, TG, conn, notifier=lambda c, t: None, **common)
    sent = []
    res = check.run_check(ETS, TG, conn, notifier=lambda c, t: sent.append(t), **common)
    assert res.new_slots == []
    assert res.notified is False
    assert sent == []


def test_vanished_slots_are_marked_gone(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    check.run_check(ETS, TG, conn, dry_run=False, notify=True,
                    client=_fake_client(_populated()), notifier=lambda c, t: None)
    res = check.run_check(ETS, TG, conn, dry_run=False, notify=True,
                          client=_fake_client(_empty()), notifier=lambda c, t: None)
    assert res.gone_count == 3
    assert store.select_open_ets_slots(conn) == []


def test_dry_run_writes_nothing_and_sends_nothing(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    sent = []
    res = check.run_check(ETS, TG, conn, dry_run=True, notify=True,
                          client=_fake_client(_populated()),
                          notifier=lambda c, t: sent.append(t))
    assert len(res.new_slots) == 3      # reported…
    assert sent == []                   # …but not sent
    assert store.select_open_ets_slots(conn) == []  # …and not stored


def test_notify_false_records_but_does_not_send(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    sent = []
    res = check.run_check(ETS, TG, conn, dry_run=False, notify=False,
                          client=_fake_client(_populated()),
                          notifier=lambda c, t: sent.append(t))
    assert len(store.select_open_ets_slots(conn)) == 3   # recorded
    assert sent == []                                    # not notified
    assert res.notified is False


def test_telegram_failure_keeps_slots_unnotified_for_retry(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))

    def boom(cfg, text):
        raise check.client.EtsError("telegram down")

    # First run: slots recorded, notify raises -> notified_at stays NULL.
    try:
        check.run_check(ETS, TG, conn, dry_run=False, notify=True,
                        client=_fake_client(_populated()), notifier=boom)
    except check.client.EtsError:
        pass
    rows = store.select_open_ets_slots(conn)
    assert len(rows) == 3
    assert all(r["notified_at"] is None for r in rows)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/ets/test_check.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.ets.check'`

- [ ] **Step 3: Implement check**

`therapy/ets/check.py`:

```python
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

from therapy import store
from therapy.config import EtsConfig, TelegramConfig
from therapy.ets import client, notify
from therapy.ets.parse import Slot, extract_slots, slot_identity

Notifier = Callable[[TelegramConfig, str], None]


@dataclass(frozen=True)
class CheckResult:
    open_slots: list[Slot]
    new_slots: list[Slot]
    gone_count: int
    status: str
    notified: bool


def booking_url(cfg: EtsConfig) -> str:
    return (
        "https://www.eterminservice.de/terminservice/suche/"
        f"{cfg.code}/{cfg.plz}/{cfg.leistungen}"
    )


def run_check(
    ets_cfg: EtsConfig,
    telegram_cfg: TelegramConfig,
    conn,
    *,
    dry_run: bool,
    notify: bool,
    client=client,
    notifier: Notifier | None = None,
) -> CheckResult:
    notifier = notifier or _notify.send_telegram  # see import alias note below
    client.login(ets_cfg)  # validate the code; raises EtsError on rejection
    response = client.search(ets_cfg)
    status_text = client.status(ets_cfg)

    slots = extract_slots(response)
    open_uids = {slot_identity(s) for s in slots}

    if dry_run:
        # Report what we found; touch neither the DB nor Telegram.
        return CheckResult(open_slots=slots, new_slots=slots, gone_count=0,
                           status=status_text, notified=False)

    new_slots: list[Slot] = []
    for s in slots:
        uid = slot_identity(s)
        is_new = store.upsert_ets_slot(
            conn, slot_uid=uid, praxis_name=s.praxis_name, bsnr=s.bsnr,
            slot_datetime=s.slot_datetime, termin_typ=s.termin_typ,
            raw_json=json.dumps(s.raw, ensure_ascii=False),
        )
        if is_new:
            new_slots.append(s)
    gone_count = store.mark_ets_slots_gone(conn, open_uids)

    did_notify = False
    if notify and new_slots:
        text = _format(new_slots, status_text, booking_url(ets_cfg))
        notifier(telegram_cfg, text)   # may raise EtsError; slots already stored
        for s in new_slots:
            store.mark_ets_slot_notified(conn, slot_identity(s))
        did_notify = True

    return CheckResult(open_slots=slots, new_slots=new_slots, gone_count=gone_count,
                       status=status_text, notified=did_notify)
```

Add these two module-level helpers/aliases at the top of `check.py` (after imports) so the default notifier resolves and the message builder is reused:

```python
from therapy.ets import notify as _notify
from therapy.ets.notify import format_slots_message as _format
```

> Implementer note: the parameter `notify: bool` shadows the `notify` module inside `run_check`. That is why the module is imported under the alias `_notify` and `format_slots_message` under `_format`. Do not reference the bare `notify` module inside `run_check`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/ets/test_check.py -v`
Expected: PASS (6 passed)

- [ ] **Step 5: Commit**

```bash
git add therapy/ets/check.py tests/ets/test_check.py
git commit -m "feat: ets check orchestration with slot dedupe + alerting"
```

---

### Task 7: `ui.render_termine` renderer

**Files:**
- Modify: `therapy/ui.py` (add `render_termine`, near `render_callable` ~line 316)
- Test: `tests/test_ui_termine.py` (create)

**Interfaces:**
- Consumes: `ets.check.CheckResult`, `ets.parse.Slot`.
- Produces: `ui.render_termine(result, *, dry_run: bool) -> None` — prints a summary panel (status line + open/new/gone counts) and a table of open slots; uses `Text` wrapping for dynamic strings (per repo convention against stray `[` markup).

- [ ] **Step 1: Write the failing test**

`tests/test_ui_termine.py`:

```python
from __future__ import annotations

from therapy import ui
from therapy.ets.check import CheckResult
from therapy.ets.parse import Slot

SLOTS = [Slot("Praxis Mueller", "722211100", "2026-07-02T10:00:00", "PRAESENZTERMIN", {})]


def test_render_termine_shows_slot_and_status(capsys):
    res = CheckResult(open_slots=SLOTS, new_slots=SLOTS, gone_count=0,
                      status="Bis zum 06.07.2026 ...", notified=True)
    ui.render_termine(res, dry_run=False)
    out = capsys.readouterr().out
    assert "Praxis Mueller" in out
    assert "2026-07-02" in out


def test_render_termine_handles_no_slots(capsys):
    res = CheckResult(open_slots=[], new_slots=[], gone_count=0,
                      status="Keine Termine.", notified=False)
    ui.render_termine(res, dry_run=False)
    out = capsys.readouterr().out
    assert "Keine" in out or "0" in out
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_ui_termine.py -v`
Expected: FAIL with `AttributeError: module 'therapy.ui' has no attribute 'render_termine'`

- [ ] **Step 3: Implement the renderer**

Add to `therapy/ui.py` (near `render_callable`). Reuse the module's existing `console`, `Panel`, `Table`, `Text`, `box`, `_txt`:

```python
def render_termine(result, *, dry_run: bool) -> None:
    """Render an eTerminservice check: a status/summary panel + open-slots table."""
    title = "termine (dry-run)" if dry_run else "termine"
    summary = Table.grid(padding=(0, 2))
    summary.add_column(style="label", justify="right")
    summary.add_column()
    summary.add_row("Offen", _txt(str(len(result.open_slots))))
    summary.add_row("Neu", _txt(str(len(result.new_slots)), "success" if result.new_slots else None))
    summary.add_row("Verschwunden", _txt(str(result.gone_count)))
    summary.add_row("Status", _txt(result.status))
    console.print(Panel(summary, title=title, border_style="info", box=box.ROUNDED, expand=False))

    if not result.open_slots:
        info("Keine Termine verfügbar.")
        return
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True)
    table.add_column("Praxis")
    table.add_column("Termin")
    table.add_column("Typ")
    for s in result.open_slots:
        table.add_row(_txt(s.praxis_name), _txt(s.slot_datetime or "—"), _txt(s.termin_typ or "—"))
    console.print(table)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_ui_termine.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: Commit**

```bash
git add therapy/ui.py tests/test_ui_termine.py
git commit -m "feat: render_termine summary + open-slots table"
```

---

### Task 8: `termine` CLI command + registration

**Files:**
- Create: `therapy/cli/ets.py`
- Modify: `therapy/cli/__init__.py` (register the command at the end)
- Test: `tests/cli/test_termine.py` (create)

**Interfaces:**
- Consumes: `config.load_ets_config`/`load_telegram_config`, `ets.check.run_check`/`CheckResult`, `ets.client.EtsError`, `store.init_db`, `ui.render_termine`/`print_error`, `ui.console.status`.
- Produces: `therapy.cli.ets.termine` (a `click.command(name="termine")`), registered via `cli.add_command(_ets_module.termine)`.

- [ ] **Step 1: Write the failing test**

`tests/cli/test_termine.py`:

```python
from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import patch

from click.testing import CliRunner

from therapy import store
from therapy.config import EtsConfig, TelegramConfig
from therapy.cli.ets import termine

ETS = EtsConfig(code="ZS75-CLYJ-M75F", plz="04103", leistungen="G601", radius=5)
TG = TelegramConfig(bot_token="t", chat_id="c")
POPULATED = {
    "praxen": {"722211100": {"name": "Praxis Mueller", "bsnr": "722211100",
        "slots": [{"datum": "2026-07-02T10:00:00", "terminTyp": "PRAESENZTERMIN"}]}},
    "slots": {},
}


def _patches(db, search_response):
    fake_client = SimpleNamespace(
        login=lambda cfg: {"kv": "98"},
        search=lambda cfg: search_response,
        status=lambda cfg: "Bis zum 06.07.2026 ...",
    )
    return (
        patch("therapy.cli.ets.load_ets_config", return_value=ETS),
        patch("therapy.cli.ets.load_telegram_config", return_value=TG),
        patch("therapy.cli.ets.client", fake_client),
    )


def test_dry_run_writes_nothing(tmp_path):
    db = str(tmp_path / "db")
    runner = CliRunner()
    p1, p2, p3 = _patches(db, POPULATED)
    sent = []
    with p1, p2, p3, patch("therapy.cli.ets.send_telegram",
                           side_effect=lambda c, t: sent.append(t)):
        result = runner.invoke(termine, ["--db", db, "--dry-run"])
    assert result.exit_code == 0
    assert sent == []
    conn = store.init_db(db)
    assert store.select_open_ets_slots(conn) == []


def test_live_run_records_and_notifies(tmp_path):
    db = str(tmp_path / "db")
    runner = CliRunner()
    p1, p2, p3 = _patches(db, POPULATED)
    sent = []
    with p1, p2, p3, patch("therapy.cli.ets.send_telegram",
                           side_effect=lambda c, t: sent.append(t)):
        result = runner.invoke(termine, ["--db", db])
    assert result.exit_code == 0
    assert len(sent) == 1
    conn = store.init_db(db)
    assert len(store.select_open_ets_slots(conn)) == 1


def test_rejected_code_exits_nonzero(tmp_path):
    from therapy.ets.client import EtsError
    db = str(tmp_path / "db")
    runner = CliRunner()
    fake_client = SimpleNamespace(login=lambda cfg: (_ for _ in ()).throw(EtsError("rejected", status=401)))
    with patch("therapy.cli.ets.load_ets_config", return_value=ETS), \
         patch("therapy.cli.ets.load_telegram_config", return_value=TG), \
         patch("therapy.cli.ets.client", fake_client):
        result = runner.invoke(termine, ["--db", db])
    assert result.exit_code == 1
    assert "rejected" in result.output.lower() or "401" in result.output
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_termine.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.cli.ets'`

- [ ] **Step 3: Implement the CLI**

`therapy/cli/ets.py`:

```python
from __future__ import annotations

import click

from therapy import ui
from therapy.config import load_ets_config, load_telegram_config
from therapy.ets import check as _check
from therapy.ets import client
from therapy.ets.check import run_check
from therapy.ets.client import EtsError
from therapy.ets.notify import send_telegram
from therapy.store import init_db

DEFAULT_DB = "data/outreach.db"


@click.command(name="termine")
@click.option("--db", default=DEFAULT_DB, envvar="OUTREACH_DB", show_default=True,
              help="SQLite database to record slots in.")
@click.option("--dry-run", is_flag=True, help="Check and print only; no DB write, no Telegram.")
@click.option("--no-notify", is_flag=True, help="Record to the DB but send no Telegram message.")
@click.option("--code", default=None, help="Override ETS_CODE (Vermittlungscode).")
@click.option("--plz", default=None, help="Override ETS_PLZ.")
@click.option("--radius", default=None, type=int, help="Override ETS_RADIUS (km).")
def termine(db: str, dry_run: bool, no_notify: bool,
            code: str | None, plz: str | None, radius: int | None) -> None:
    """Check eTerminservice for available appointments for your Vermittlungscode."""
    try:
        ets_cfg = load_ets_config()
    except ValueError as e:
        ui.print_error(str(e), hint="Set ETS_CODE / ETS_PLZ / ETS_LEISTUNGEN in .env.")
        raise SystemExit(1)

    # Apply ad-hoc overrides (frozen dataclass → rebuild via dataclasses.replace).
    import dataclasses
    overrides = {k: v for k, v in {"code": code, "plz": plz, "radius": radius}.items()
                 if v is not None}
    if overrides:
        ets_cfg = dataclasses.replace(ets_cfg, **overrides)

    telegram_cfg = None
    if not dry_run and not no_notify:
        try:
            telegram_cfg = load_telegram_config()
        except ValueError as e:
            ui.print_error(str(e), hint="Set TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID, or use --no-notify.")
            raise SystemExit(1)

    conn = init_db(db)
    try:
        with ui.console.status("[label]Checking eTerminservice…", spinner="dots"):
            result = run_check(
                ets_cfg, telegram_cfg, conn,
                dry_run=dry_run, notify=not no_notify,
                client=client, notifier=send_telegram,
            )
    except EtsError as e:
        hint = "The Vermittlungscode may have expired." if e.status == 401 else None
        ui.print_error(f"eTerminservice check failed: {e}", hint=hint)
        raise SystemExit(1)
    finally:
        conn.close()

    ui.render_termine(result, dry_run=dry_run)
```

> Note: `run_check`'s default `notifier` is `send_telegram`, but the CLI passes it explicitly so `tests` can patch `therapy.cli.ets.send_telegram`. When `--dry-run`/`--no-notify`, `telegram_cfg` is `None`; `run_check` never calls the notifier in those branches, so `None` is safe.

- [ ] **Step 4: Register the command**

Append to `therapy/cli/__init__.py` (after the `call_list` registration):

```python
import therapy.cli.ets as _ets_module

cli.add_command(_ets_module.termine)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_termine.py -v`
Expected: PASS (3 passed)

- [ ] **Step 6: Verify registration + full suite**

Run: `uv run therapy --help`
Expected: `termine` appears in the command list.

Run: `uv run pytest`
Expected: all tests pass (existing + new).

- [ ] **Step 7: Commit**

```bash
git add therapy/cli/ets.py therapy/cli/__init__.py tests/cli/test_termine.py
git commit -m "feat: therapy termine CLI command"
```

---

### Task 9: Live smoke test + docs

**Files:**
- Create: `tests/ets/test_live.py`
- Modify: `CLAUDE.md` (Commands section + a short Architecture note)
- Modify: `.env.example` if present (add `ETS_*` / `TELEGRAM_*`); otherwise skip.

**Interfaces:**
- Consumes: `config.load_ets_config`, `ets.client`.

- [ ] **Step 1: Write the live test (marked, excluded by default)**

`tests/ets/test_live.py`:

```python
from __future__ import annotations

import pytest

from therapy.config import load_ets_config
from therapy.ets import client


@pytest.mark.live
def test_live_login_and_search():
    """Hits the real eTerminservice API. Requires ETS_* in the environment.
    Run explicitly with: uv run pytest -m live tests/ets/test_live.py
    """
    cfg = load_ets_config()
    info = client.login(cfg)
    assert "qualifikationen" in info
    resp = client.search(cfg)
    assert "praxen" in resp        # shape sanity; may legitimately be empty
```

- [ ] **Step 2: Verify it is excluded by default and passes live**

Run: `uv run pytest tests/ets/test_live.py`
Expected: `1 deselected` (the `-m 'not live'` default in `pyproject.toml` excludes it).

Run (only if `.env` holds a valid `ETS_*`): `uv run pytest -m live tests/ets/test_live.py -v`
Expected: PASS — confirms the real API still matches the client. **If `search` returns a non-empty `praxen`, capture it and tighten `parse.py` + `search_populated.json` against the real shape.**

- [ ] **Step 3: Update CLAUDE.md**

In the `## Commands` section, after the KVS block, add:

```bash
# eTerminservice (TSS appointment poller — Vermittlungscode required)
uv run therapy termine --dry-run        # check now; print only, no DB write, no Telegram
uv run therapy termine                  # check, record new slots, Telegram-alert on new ones
uv run therapy termine --no-notify      # record to DB but send no Telegram
uv run therapy termine --code X --plz 04103 --radius 10   # ad-hoc overrides
```

In `## Architecture`, after the KVS section, add a short paragraph:

```markdown
### Third source — eTerminservice (`therapy/ets/`)
A TSS appointment poller for a held **Vermittlungscode**. The KBV eTerminservice site
exposes a clean JSON API (HTTP Basic auth, code as password — no browser, unlike KVS):
`ets/client.py` calls `/login` (validate) + `/search` (availability) + `/status` (booking
deadline); `ets/parse.py` flattens the response into `Slot`s with a stable `slot_identity`;
`ets/check.py` reconciles against the upsert-only `ets_slots` table (dedupe: alert only on
NEW openings, re-alert if a slot vanished and reappeared); `ets/notify.py` sends a Telegram
message on new slots. Config: `ETS_CODE`/`ETS_PLZ`/`ETS_LEISTUNGEN`/`ETS_RADIUS` and
`TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` in `.env`. Designed for cron; the `ets_slots` table
is the substrate for a future auto-booker.
```

- [ ] **Step 4: Run full suite once more**

Run: `uv run pytest`
Expected: all pass; live test deselected.

- [ ] **Step 5: Commit**

```bash
git add tests/ets/test_live.py CLAUDE.md
git commit -m "test: live ets smoke test + docs for termine"
```

---

## Self-Review

**Spec coverage:**
- Reverse-engineered API (login/search/status, Basic auth) → Task 4. ✓
- Slot extraction + identity/dedupe → Tasks 3, 1, 6. ✓
- `ets_slots` table (all spec columns) → Task 1. ✓
- `EtsConfig`/`TelegramConfig` (+ CLI overrides) → Tasks 2, 8. ✓
- Telegram notify + message content → Task 5. ✓
- Orchestration, re-alert policy, dry-run/no-notify, Telegram-failure-keeps-unnotified → Task 6. ✓
- CLI `termine`, error handling (401/network/missing config) → Task 8. ✓
- UI summary → Task 7. ✓
- Live test (marked) + docs → Task 9. ✓
- Known-unknown handling (defensive parse, raw kept, validate-on-first-hit) → Task 3 note + Task 9 Step 2. ✓

**Placeholder scan:** No TBD/TODO; every code step has full code. The only intentionally-inferred artifact is `search_populated.json`, explicitly flagged for validation in Task 3 and Task 9.

**Type consistency:** `Slot` fields, `slot_identity`, `upsert_ets_slot` boolean contract, `CheckResult` fields, `run_check` signature, and the `client`/`notifier` injection points are referenced identically across Tasks 1–9. The `notify`-bool vs `notify`-module shadowing is resolved via the `_notify`/`_format` aliases (Task 6 note).
