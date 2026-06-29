# Spec B — Structured Availability Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build one normalized, queryable availability model (fed by 116117 `tsz`, KVS raw weekday blocks, and email replies) that powers a read-only `therapy callable` query for "who can I phone now/today/at a time", matching telephone windows only.

**Architecture:** A pure parser module (`therapy/availability.py`) converts each source's messy availability into a common `Slot`; the store persists slots in an idempotent `availability` table (rebuilt per `(provider_uid, source)` on ingest/analyze, plus a one-time backfill for Spec A's already-loaded providers); `analyze` is upgraded to emit structured slots (with `--reanalyze` to backfill history); and a `callable` query + CLI surface telephone-reachable providers.

**Tech Stack:** Python 3.14, uv, Click, rich, SQLite (stdlib `sqlite3`), Pydantic, OpenAI SDK (OpenRouter), `zoneinfo`, pytest.

## Global Constraints

- Python `>=3.14`; run everything via `uv run`.
- Every module starts with `from __future__ import annotations`; modern type hints (`X | None`).
- All user-facing output via `therapy/ui.py` (rich) — never bare `print`/`click.echo`; wrap dynamic data in `rich.text.Text`; reference Theme style names.
- `data/outreach.db` and `.env` stay gitignored.
- TDD: failing test first; pure logic separated from I/O and unit-tested offline.
- `kind` values are exactly `'telephone' | 'consultation' | 'appointment_only'`. `source` values exactly `'116117' | 'kvs' | 'email_reply'`. `weekday` is `0=Mon … 6=Sun`. Times are zero-padded `'HH:MM'` local German wall-clock (Europe/Berlin).
- **Callable = telephone only.** `consultation`/`appointment_only` are stored but never returned by `callable`.
- The 116117 `typ`→kind legend: `07 → telephone`; `01,02,03,04,05,06 → consultation`; `08` and any unknown `typ` → **skipped**.
- Malformed availability fragments are skipped with a logged warning, never raised.
- Reuse Spec A: `Provider` (with `.sources`, `.provider_uid`), `provider_uid`, the email-keyed contact log.

---

### Task 1: `availability.py` — `Slot`, legend/weekday maps, `parse_time_range`

**Files:**
- Create: `therapy/availability.py`
- Test: `tests/test_availability.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) Slot(kind: str, weekday: int | None, start: str | None, end: str | None, note: str = "")`
  - `TYP_KIND: dict[str, str]` (116117 typ code → kind; only telephone/consultation entries)
  - `WEEKDAYS: dict[str, int]` (lowercased German weekday name → 0..6)
  - `parse_time_range(text: str) -> tuple[str, str] | None`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_availability.py
from therapy.availability import TYP_KIND, WEEKDAYS, Slot, parse_time_range


def test_typ_legend_telephone_and_consultation():
    assert TYP_KIND["07"] == "telephone"
    assert TYP_KIND["01"] == "consultation"
    assert TYP_KIND["06"] == "consultation"
    assert "08" not in TYP_KIND  # home visits skipped


def test_weekday_map_german():
    assert WEEKDAYS["montag"] == 0
    assert WEEKDAYS["sonntag"] == 6


def test_parse_time_range_variants():
    assert parse_time_range("08:00 - 13:00") == ("08:00", "13:00")
    assert parse_time_range("09:00-12:00") == ("09:00", "12:00")
    assert parse_time_range("12:00-13:10 Uhr") == ("12:00", "13:10")
    assert parse_time_range("9:00 - 9:30") == ("09:00", "09:30")  # zero-pad


def test_parse_time_range_rejects_garbage():
    assert parse_time_range("nach Vereinbarung") is None
    assert parse_time_range("") is None


def test_slot_is_frozen_with_defaults():
    s = Slot("telephone", 0, "12:00", "13:00")
    assert s.note == ""
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_availability.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.availability'`.

- [ ] **Step 3: Write minimal implementation**

```python
# therapy/availability.py
from __future__ import annotations

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# 116117 Sprechzeit type codes → our availability kind (from the SPA's
# mapSprechzeitTypCodeToLabel). 07 is the telephone window; 01-06 are office/psych
# consultation hours; 08 (Hausbesuche/Pflegeheim) and anything unknown are skipped.
TYP_KIND: dict[str, str] = {
    "01": "consultation", "02": "consultation", "03": "consultation",
    "04": "consultation", "05": "consultation", "06": "consultation",
    "07": "telephone",
}

WEEKDAYS: dict[str, int] = {
    "montag": 0, "dienstag": 1, "mittwoch": 2, "donnerstag": 3,
    "freitag": 4, "samstag": 5, "sonnabend": 5, "sonntag": 6,
}

_TIME_RANGE = re.compile(r"(\d{1,2}):(\d{2})\s*[-–]\s*(\d{1,2}):(\d{2})")


@dataclass(frozen=True)
class Slot:
    kind: str
    weekday: int | None
    start: str | None
    end: str | None
    note: str = ""


def parse_time_range(text: str) -> tuple[str, str] | None:
    """Parse "HH:MM - HH:MM" (any spacing, optional 'Uhr') into zero-padded ('HH:MM','HH:MM')."""
    m = _TIME_RANGE.search(text or "")
    if not m:
        return None
    sh, sm, eh, em = m.groups()
    return f"{int(sh):02d}:{sm}", f"{int(eh):02d}:{em}"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_availability.py -v`
Expected: PASS (5 passed).

- [ ] **Step 5: Commit**

```bash
git add therapy/availability.py tests/test_availability.py
git commit -m "feat: availability Slot, 116117 typ legend, German weekday + time-range parsing"
```

---

### Task 2: `parse_116117_tsz` — rolling calendar → weekly slots

**Files:**
- Modify: `therapy/availability.py`
- Test: `tests/test_availability.py`

**Interfaces:**
- Consumes: `Slot`, `TYP_KIND`, `parse_time_range`.
- Produces: `parse_116117_tsz(tsz: list[dict]) -> list[Slot]`

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_availability.py
from therapy.availability import parse_116117_tsz


def test_parse_tsz_maps_typ_and_weekday_and_dedupes():
    # 2026-06-29 is a Monday. Two dates one week apart with identical hours must dedupe.
    tsz = [
        {"d": "2026-06-29", "typTsz": [
            {"typ": "01", "sprechzeiten": [{"z": "09:00 - 13:00"}, {"z": "14:00 - 19:00"}]},
            {"typ": "07", "sprechzeiten": [{"z": "09:20 - 11:00"}]},
        ]},
        {"d": "2026-07-06", "typTsz": [  # next Monday, same office hours
            {"typ": "01", "sprechzeiten": [{"z": "09:00 - 13:00"}, {"z": "14:00 - 19:00"}]},
        ]},
        {"d": "2026-06-30"},  # Tuesday, no hours -> nothing
    ]
    slots = parse_116117_tsz(tsz)
    tel = [s for s in slots if s.kind == "telephone"]
    con = [s for s in slots if s.kind == "consultation"]
    assert Slot("telephone", 0, "09:20", "11:00", "09:20 - 11:00") in tel
    # Monday 09:00-13:00 appears on two dates but only once after dedupe
    assert sum(1 for s in con if s.weekday == 0 and s.start == "09:00") == 1
    assert all(s.weekday == 0 for s in slots)  # only Mondays had hours


def test_parse_tsz_skips_typ_08_and_unknown():
    tsz = [{"d": "2026-06-29", "typTsz": [
        {"typ": "08", "sprechzeiten": [{"z": "08:00 - 09:00"}]},
        {"typ": "99", "sprechzeiten": [{"z": "08:00 - 09:00"}]},
    ]}]
    assert parse_116117_tsz(tsz) == []
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_availability.py -k tsz -v`
Expected: FAIL (`cannot import name 'parse_116117_tsz'`).

- [ ] **Step 3: Write minimal implementation**

```python
# add to therapy/availability.py
import datetime as _dt


def parse_116117_tsz(tsz: list[dict]) -> list[Slot]:
    """Collapse the 116117 date-keyed rolling calendar into a deduped weekly slot list."""
    seen: set[tuple[str, int, str, str]] = set()
    out: list[Slot] = []
    for entry in tsz or []:
        d = entry.get("d")
        try:
            weekday = _dt.date.fromisoformat(d).weekday()
        except (TypeError, ValueError):
            logger.warning("116117 tsz: unparseable date %r, skipping", d)
            continue
        for typ_block in entry.get("typTsz", []) or []:
            kind = TYP_KIND.get(str(typ_block.get("typ")))
            if kind is None:
                continue  # 08 / unknown
            for sz in typ_block.get("sprechzeiten", []) or []:
                raw = str(sz.get("z", ""))
                rng = parse_time_range(raw)
                if rng is None:
                    logger.warning("116117 tsz: unparseable time %r, skipping", raw)
                    continue
                start, end = rng
                key = (kind, weekday, start, end)
                if key not in seen:
                    seen.add(key)
                    out.append(Slot(kind, weekday, start, end, raw.strip()))
    return out
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_availability.py -k tsz -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add therapy/availability.py tests/test_availability.py
git commit -m "feat: parse 116117 tsz rolling calendar into deduped weekly slots"
```

---

### Task 3: `parse_kvs_blocks` — German weekday text → slots

**Files:**
- Modify: `therapy/availability.py`
- Test: `tests/test_availability.py`

**Interfaces:**
- Consumes: `Slot`, `WEEKDAYS`, `parse_time_range`.
- Produces: `parse_kvs_blocks(consultation_raw: str, phone_hours_raw: str, appointment_only: bool) -> list[Slot]`

**Reference — real KVS raw text** (verified live): phone block = `"Montag 12:00-13:10 Uhr Mittwoch 12:00-13:00 Uhr Donnerstag 12:00-13:10 Uhr"`; consultation block = `"Montag 09:00-12:00 Uhr 13:00-18:00 Uhr Dienstag 09:00-12:00 Uhr 13:00-18:00 Uhr …"` (a weekday may carry several ranges).

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_availability.py
from therapy.availability import parse_kvs_blocks


def test_parse_kvs_phone_block():
    slots = parse_kvs_blocks("", "Montag 12:00-13:10 Uhr Mittwoch 12:00-13:00 Uhr", False)
    assert Slot("telephone", 0, "12:00", "13:10", "Montag 12:00-13:10 Uhr") in slots
    assert Slot("telephone", 2, "12:00", "13:00", "Mittwoch 12:00-13:00 Uhr") in slots
    assert all(s.kind == "telephone" for s in slots)


def test_parse_kvs_consultation_multiple_ranges_per_day():
    slots = parse_kvs_blocks("Montag 09:00-12:00 Uhr 13:00-18:00 Uhr", "", False)
    mondays = [s for s in slots if s.weekday == 0 and s.kind == "consultation"]
    assert ("09:00", "12:00") in [(s.start, s.end) for s in mondays]
    assert ("13:00", "18:00") in [(s.start, s.end) for s in mondays]


def test_parse_kvs_appointment_only_flag():
    slots = parse_kvs_blocks("", "", True)
    assert Slot("appointment_only", None, None, None, "nach Vereinbarung") in slots
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_availability.py -k kvs -v`
Expected: FAIL (`cannot import name 'parse_kvs_blocks'`).

- [ ] **Step 3: Write minimal implementation**

```python
# add to therapy/availability.py
_DAY_TOKEN = re.compile(
    r"(montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonnabend|sonntag)",
    re.IGNORECASE,
)


def _parse_weekday_block(text: str, kind: str) -> list[Slot]:
    """Parse "Montag 09:00-12:00 Uhr 13:00-18:00 Uhr Dienstag …" into slots."""
    if not text:
        return []
    out: list[Slot] = []
    # Split into (weekday, segment) pieces by the weekday tokens.
    parts = _DAY_TOKEN.split(text)
    # parts = ['', 'Montag', ' 09:00-12:00 Uhr 13:00 ...', 'Dienstag', ' ...', ...]
    for i in range(1, len(parts) - 1, 2):
        day = parts[i].lower()
        weekday = WEEKDAYS.get(day)
        segment = parts[i + 1]
        if weekday is None:
            continue
        for m in _TIME_RANGE.finditer(segment):
            start = f"{int(m.group(1)):02d}:{m.group(2)}"
            end = f"{int(m.group(3)):02d}:{m.group(4)}"
            out.append(Slot(kind, weekday, start, end, f"{parts[i]} {start}-{end} Uhr"))
    return out


def parse_kvs_blocks(
    consultation_raw: str, phone_hours_raw: str, appointment_only: bool
) -> list[Slot]:
    """Parse KVS detail weekday-labelled blocks into slots (telephone + consultation)."""
    slots = _parse_weekday_block(phone_hours_raw, "telephone")
    slots += _parse_weekday_block(consultation_raw, "consultation")
    if appointment_only:
        slots.append(Slot("appointment_only", None, None, None, "nach Vereinbarung"))
    return slots
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_availability.py -k kvs -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add therapy/availability.py tests/test_availability.py
git commit -m "feat: parse KVS weekday availability blocks into slots"
```

---

### Task 4: `slots_from_provider` — dispatch on a Provider's sources

**Files:**
- Modify: `therapy/availability.py`
- Test: `tests/test_availability.py`

**Interfaces:**
- Consumes: `parse_116117_tsz`, `parse_kvs_blocks`, `therapy.models.Provider`.
- Produces: `slots_from_provider(provider: Provider) -> dict[str, list[Slot]]` — keys are the source strings present (`'116117'` and/or `'kvs'`), values their parsed slots. (Email replies are handled separately in Task 10.)

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_availability.py
from therapy.availability import slots_from_provider
from therapy.models import Provider


def test_slots_from_provider_116117():
    p = Provider.from_json({
        "id": "1", "anrede": "Frau", "name": "X", "plz": "04103",
        "tsz": [{"d": "2026-06-29", "typTsz": [
            {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]}]}],
    })
    by_source = slots_from_provider(p)
    assert by_source["116117"] == [Slot("telephone", 0, "12:00", "13:00", "12:00 - 13:00")]


def test_slots_from_provider_kvs():
    p = Provider.from_kvs({
        "anrede": "Herr", "name": "Y", "plz": "04103",
        "phone_hours_raw": "Montag 12:00-13:10 Uhr", "consultation_raw": "",
        "appointment_only": True,
    })
    by_source = slots_from_provider(p)
    kinds = {s.kind for s in by_source["kvs"]}
    assert kinds == {"telephone", "appointment_only"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_availability.py -k from_provider -v`
Expected: FAIL (`cannot import name 'slots_from_provider'`).

- [ ] **Step 3: Write minimal implementation**

```python
# add to therapy/availability.py
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from therapy.models import Provider


def slots_from_provider(provider: "Provider") -> dict[str, list[Slot]]:
    """Parse availability slots from each source record stored on a provider."""
    out: dict[str, list[Slot]] = {}
    rec116 = provider.sources.get("116117")
    if rec116:
        out["116117"] = parse_116117_tsz(rec116.get("tsz", []))
    reckvs = provider.sources.get("kvs")
    if reckvs:
        out["kvs"] = parse_kvs_blocks(
            reckvs.get("consultation_raw", ""),
            reckvs.get("phone_hours_raw", ""),
            bool(reckvs.get("appointment_only")),
        )
    return out
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_availability.py -k from_provider -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add therapy/availability.py tests/test_availability.py
git commit -m "feat: slots_from_provider dispatch over a provider's source records"
```

---

### Task 5: `availability` table + `replace_availability`

**Files:**
- Modify: `therapy/store.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Consumes: `therapy.availability.Slot`.
- Produces:
  - `availability` table (DDL below) created in `init_db`.
  - `replace_availability(conn, provider_uid: str, source: str, slots: list[Slot]) -> None` — deletes that `(provider_uid, source)` slice then inserts the slots (idempotent via UNIQUE).
  - `count_availability(conn) -> int` (helper for the Task 6 backfill guard + tests).

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_store.py
from therapy.availability import Slot


def test_replace_availability_is_idempotent_and_per_source(tmp_path):
    from therapy import store
    conn = store.init_db(str(tmp_path / "a.db"))
    uid = "abc123"
    store.replace_availability(conn, uid, "116117", [Slot("telephone", 0, "12:00", "13:00")])
    store.replace_availability(conn, uid, "kvs", [Slot("telephone", 2, "09:00", "10:00")])
    # re-running the same source slice does not duplicate or touch the other source
    store.replace_availability(conn, uid, "116117", [Slot("telephone", 0, "12:00", "13:00")])
    rows = conn.execute(
        "SELECT kind,weekday,start,end,source FROM availability WHERE provider_uid=? "
        "ORDER BY source, weekday", (uid,)
    ).fetchall()
    assert [tuple(r) for r in rows] == [
        ("telephone", 0, "12:00", "13:00", "116117"),
        ("telephone", 2, "09:00", "10:00", "kvs"),
    ]
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_store.py -k availability -v`
Expected: FAIL (no `availability` table / `replace_availability`).

- [ ] **Step 3: Write minimal implementation**

Add the DDL constant near the other `_CREATE_*` constants in `store.py`:

```python
_CREATE_AVAILABILITY = """
CREATE TABLE IF NOT EXISTS availability (
    id           INTEGER PRIMARY KEY,
    provider_uid TEXT NOT NULL,
    kind         TEXT NOT NULL,
    weekday      INTEGER,
    start        TEXT,
    end          TEXT,
    source       TEXT NOT NULL,
    note         TEXT,
    UNIQUE(provider_uid, kind, weekday, start, end, source)
);
"""
_CREATE_AVAILABILITY_INDEX = (
    "CREATE INDEX IF NOT EXISTS idx_availability_lookup ON availability(kind, weekday)"
)
```

In `init_db`, after the other `conn.execute(_CREATE_*)` lines and before `conn.commit()`:

```python
    conn.execute(_CREATE_AVAILABILITY)
    conn.execute(_CREATE_AVAILABILITY_INDEX)
```

Add the functions (import `Slot` lazily inside the function to avoid any import cycle, or at top — `therapy.availability` imports only stdlib + TYPE_CHECKING models, so a top-level import is safe):

```python
from therapy.availability import Slot  # add near the top imports


def replace_availability(
    conn: sqlite3.Connection, provider_uid: str, source: str, slots: list[Slot]
) -> None:
    """Replace a provider's availability for one source (delete-then-insert; idempotent)."""
    conn.execute(
        "DELETE FROM availability WHERE provider_uid=? AND source=?", (provider_uid, source)
    )
    conn.executemany(
        """INSERT OR IGNORE INTO availability
           (provider_uid, kind, weekday, start, end, source, note)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        [(provider_uid, s.kind, s.weekday, s.start, s.end, source, s.note) for s in slots],
    )
    conn.commit()


def count_availability(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM availability").fetchone()[0]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_store.py -k availability -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add therapy/store.py tests/test_store.py
git commit -m "feat: availability table + idempotent per-source replace_availability"
```

---

### Task 6: Populate availability on upsert + one-time backfill

**Files:**
- Modify: `therapy/store.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Consumes: `slots_from_provider`, `replace_availability`, `count_availability`, `provider_from_row`.
- Produces:
  - `upsert_providers` also writes each provider's `116117`/`kvs` availability.
  - `_backfill_availability(conn)` invoked by `init_db` only when the `availability` table was just created and `providers` already has rows.

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_store.py
def test_upsert_populates_availability(tmp_path):
    from therapy import store
    from therapy.models import Provider
    conn = store.init_db(str(tmp_path / "b.db"))
    p = Provider.from_json({
        "id": "1", "anrede": "Frau", "name": "Behrens", "vorname": "A", "plz": "04103",
        "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
        "tsz": [{"d": "2026-06-29", "typTsz": [
            {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]}]}],
    })
    store.upsert_providers(conn, [p])
    rows = conn.execute(
        "SELECT kind,weekday,start,end,source FROM availability WHERE provider_uid=?",
        (p.provider_uid,)).fetchall()
    assert ("telephone", 0, "12:00", "13:00", "116117") in [tuple(r) for r in rows]
    conn.close()


def test_backfill_runs_once_for_preexisting_providers(tmp_path):
    import sqlite3
    from therapy import store
    from therapy.models import Provider
    db = str(tmp_path / "c.db")
    # First open + upsert with availability present.
    conn = store.init_db(db)
    p = Provider.from_json({"id": "1", "anrede": "Frau", "name": "Z", "plz": "04103",
                            "tsz": [{"d": "2026-06-29", "typTsz": [
                                {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]}]}]})
    store.upsert_providers(conn, [p])
    conn.close()
    # Simulate a Spec-A DB that has providers but NO availability table yet.
    raw = sqlite3.connect(db)
    raw.execute("DROP TABLE availability")
    raw.commit(); raw.close()
    # Re-open: init_db must recreate the table AND backfill from existing providers.
    conn2 = store.init_db(db)
    assert store.count_availability(conn2) >= 1
    conn2.close()
    # Idempotent: a third open does not double-count.
    conn3 = store.init_db(db)
    n = store.count_availability(conn3)
    conn4 = store.init_db(db)
    assert store.count_availability(conn4) == n
    conn3.close(); conn4.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_store.py -k "populates_availability or backfill" -v`
Expected: FAIL (availability not populated; no backfill).

- [ ] **Step 3: Write minimal implementation**

In `upsert_providers`, after the merged provider is written for each provider, persist its availability. The cleanest spot: after the `executemany`/commit loop, iterate the (already merged) providers and write availability. Since `upsert_providers` merges in-memory then writes, compute availability from the **merged** provider. Adjust the function so it keeps the merged providers and, after committing the upserts, writes availability:

```python
    # ... after the existing upsert loop/commit that writes providers ...
    from therapy.availability import slots_from_provider
    for p in providers_to_write:  # the merged Provider objects actually written
        for source, slots in slots_from_provider(p).items():
            replace_availability(conn, p.provider_uid, source, slots)
```

(If `upsert_providers` currently writes incoming providers directly, capture the merged
result list as `providers_to_write` when building params so availability reflects what was
stored. Keep one `conn.commit()` semantics — `replace_availability` commits per call, which
is fine.)

Add the backfill and call it from `init_db`:

```python
def _backfill_availability(conn: sqlite3.Connection) -> None:
    """Populate availability for providers already stored before this table existed."""
    from therapy.availability import slots_from_provider
    rows = conn.execute("SELECT * FROM providers").fetchall()
    for row in rows:
        p = provider_from_row(row)
        for source, slots in slots_from_provider(p).items():
            replace_availability(conn, p.provider_uid, source, slots)
```

In `init_db`, detect whether the `availability` table pre-existed, create it, then backfill
only when it was freshly created and providers exist:

```python
    had_availability = "availability" in {
        r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    conn.execute(_CREATE_AVAILABILITY)
    conn.execute(_CREATE_AVAILABILITY_INDEX)
    conn.commit()
    if not had_availability and conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] > 0:
        _backfill_availability(conn)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_store.py -k "populates_availability or backfill" -v`
Expected: PASS. Then run the whole store file: `uv run pytest tests/test_store.py -v` — all pass.

- [ ] **Step 5: Commit**

```bash
git add therapy/store.py tests/test_store.py
git commit -m "feat: populate availability on upsert + one-time backfill for existing providers"
```

---

### Task 7: `callable` store query + `ui.render_callable`

**Files:**
- Modify: `therapy/store.py`, `therapy/ui.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Produces:
  - `callable_providers(conn, weekday: int, time_hhmm: str) -> list[sqlite3.Row]` — one row per provider with a `telephone` slot where `weekday` matches and `start <= time_hhmm <= end`; columns: `provider_uid, name, vorname, titel, anrede, tel, plz, ort, start, end, source, note`. Deduped per provider (earliest `start` wins).
  - `ui.render_callable(rows: Iterable[Mapping[str, Any]], *, when: str) -> None`.

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_store.py
def test_callable_returns_only_matching_telephone_slots(tmp_path):
    from therapy import store
    from therapy.models import Provider
    conn = store.init_db(str(tmp_path / "d.db"))
    p = Provider.from_json({
        "id": "1", "anrede": "Frau", "name": "Behrens", "vorname": "A", "tel": "0341 1",
        "plz": "04103", "ort": "Leipzig",
        "tsz": [{"d": "2026-06-29", "typTsz": [   # Monday telephone 12:00-13:00
            {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]},
            {"typ": "01", "sprechzeiten": [{"z": "09:00 - 11:00"}]},  # office, must NOT match
        ]}]})
    store.upsert_providers(conn, [p])
    # Monday 12:30 -> the telephone slot matches; office hours never count.
    hits = store.callable_providers(conn, weekday=0, time_hhmm="12:30")
    assert len(hits) == 1 and hits[0]["tel"] == "0341 1" and hits[0]["start"] == "12:00"
    # Monday 09:30 is within office hours but not a telephone window -> no hit.
    assert store.callable_providers(conn, weekday=0, time_hhmm="09:30") == []
    # Tuesday -> no hit.
    assert store.callable_providers(conn, weekday=1, time_hhmm="12:30") == []
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_store.py -k callable -v`
Expected: FAIL (`callable_providers` undefined).

- [ ] **Step 3: Write minimal implementation**

In `store.py`:

```python
def callable_providers(
    conn: sqlite3.Connection, weekday: int, time_hhmm: str
) -> list[sqlite3.Row]:
    """Providers with a telephone window covering (weekday, time). Deduped, earliest first."""
    return conn.execute(
        """SELECT p.provider_uid, p.name, p.vorname, p.titel, p.anrede, p.tel,
                  p.plz, p.ort, a.start, a.end, a.source, a.note
           FROM availability a JOIN providers p ON p.provider_uid = a.provider_uid
           WHERE a.kind = 'telephone' AND a.weekday = ?
             AND a.start <= ? AND a.end >= ?
           GROUP BY p.provider_uid
           ORDER BY a.start, p.name""",
        (weekday, time_hhmm, time_hhmm),
    ).fetchall()
```

In `ui.py` (mirror `render_providers`):

```python
def render_callable(rows: Iterable[Mapping[str, Any]], *, when: str) -> None:
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True,
                  caption_style="table.caption")
    table.add_column("Name", no_wrap=True, overflow="ellipsis", ratio=2)
    table.add_column("Phone", style="success", no_wrap=True)
    table.add_column("Window", no_wrap=True)
    table.add_column("Location", style="muted", no_wrap=True, overflow="ellipsis", ratio=1)
    table.add_column("Src", style="muted", no_wrap=True)
    n = 0
    for r in rows:
        n += 1
        name = ", ".join(part for part in (_get(r, "name"), _get(r, "vorname")) if part)
        loc = " ".join(p for p in (str(_get(r, "plz") or "").strip(), _get(r, "ort") or "") if p)
        window = f"{_get(r, 'start')}–{_get(r, 'end')}"
        table.add_row(_txt(name), _txt(_get(r, "tel") or "—"), _txt(window), _txt(loc),
                      _txt(_get(r, "source")))
    table.caption = f"{n} reachable by phone {when}"
    console.print(table)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_store.py -k callable -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add therapy/store.py therapy/ui.py tests/test_store.py
git commit -m "feat: callable_providers telephone-window query + render_callable"
```

---

### Task 8: `therapy callable` CLI command

**Files:**
- Create: `therapy/cli/callable_cmd.py`
- Modify: `therapy/cli/__init__.py`
- Test: `tests/cli/test_callable.py`

**Interfaces:**
- Consumes: `store.callable_providers`, `ui.render_callable`.
- Produces: a `callable` Click command (default = now in Europe/Berlin; `--day`, `--at` overrides).

- [ ] **Step 1: Write the failing test**

```python
# tests/cli/test_callable.py
from click.testing import CliRunner

from therapy.cli import cli


def test_callable_with_explicit_day_and_time(tmp_path, monkeypatch):
    from therapy import store
    from therapy.models import Provider
    db = str(tmp_path / "e.db")
    conn = store.init_db(db)
    store.upsert_providers(conn, [Provider.from_json({
        "id": "1", "anrede": "Frau", "name": "Behrens", "vorname": "A", "tel": "0341 1",
        "plz": "04103", "ort": "Leipzig",
        "tsz": [{"d": "2026-06-29", "typTsz": [
            {"typ": "07", "sprechzeiten": [{"z": "12:00 - 13:00"}]}]}]})])
    conn.close()
    r = CliRunner().invoke(cli, ["callable", "--db", db, "--day", "mon", "--at", "12:30"])
    assert r.exit_code == 0, r.output
    assert "Behrens" in r.output and "0341 1" in r.output


def test_callable_no_matches_is_friendly(tmp_path):
    from therapy import store
    store.init_db(str(tmp_path / "f.db")).close()
    r = CliRunner().invoke(cli, ["callable", "--db", str(tmp_path / "f.db"),
                                 "--day", "sun", "--at", "03:00"])
    assert r.exit_code == 0
    assert "no providers" in r.output.lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_callable.py -v`
Expected: FAIL (`No such command 'callable'`).

- [ ] **Step 3: Write minimal implementation**

```python
# therapy/cli/callable_cmd.py
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import click

from therapy import ui
from therapy.store import callable_providers, init_db

_DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
_BERLIN = ZoneInfo("Europe/Berlin")


@click.command(name="callable")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True,
              help="SQLite database path.")
@click.option("--day", type=click.Choice(list(_DAYS)), help="Weekday (default: today).")
@click.option("--at", "at_time", metavar="HH:MM", help="Time of day (default: now).")
def callable_cmd(db: str, day: str | None, at_time: str | None) -> None:
    """Show providers reachable by phone now (or on a given day/time), Europe/Berlin."""
    now = dt.datetime.now(_BERLIN)
    weekday = _DAYS[day] if day else now.weekday()
    time_hhmm = at_time if at_time else now.strftime("%H:%M")
    label = f"{day or now.strftime('%a').lower()} {time_hhmm}"

    conn = init_db(db)
    try:
        hits = callable_providers(conn, weekday=weekday, time_hhmm=time_hhmm)
    finally:
        conn.close()

    if not hits:
        ui.info(f"No providers reachable by phone at {label}.")
        return
    ui.render_callable(hits, when=f"at {label}")
```

Register in `therapy/cli/__init__.py` (append):

```python
import therapy.cli.callable_cmd as _callable_module

cli.add_command(_callable_module.callable_cmd)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/cli/test_callable.py -v`
Expected: PASS. Then `uv run therapy callable --help` lists the command.

- [ ] **Step 5: Commit**

```bash
git add therapy/cli/callable_cmd.py therapy/cli/__init__.py tests/cli/test_callable.py
git commit -m "feat: therapy callable command (telephone reachability now/day/time)"
```

---

### Task 9: `analyze` structured availability — `ResponseAnalysis` schema + prompt

**Files:**
- Modify: `therapy/analysis.py`
- Test: `tests/test_analysis.py`

**Interfaces:**
- Produces:
  - `AvailabilitySlot` Pydantic model: `kind: Literal['telephone','consultation','appointment_only']`, `weekday: int | None`, `start: str | None`, `end: str | None`, `raw: str`.
  - `ResponseAnalysis.phone_call_times: str` **replaced by** `availability: list[AvailabilitySlot]`.
  - `RESPONSE_SCHEMA` updated (strict json_schema array of closed objects).

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_analysis.py
from therapy.analysis import AvailabilitySlot, ResponseAnalysis, RESPONSE_SCHEMA


def test_response_analysis_has_structured_availability():
    assert "availability" in ResponseAnalysis.model_fields
    assert "phone_call_times" not in ResponseAnalysis.model_fields


def test_availability_slot_validates():
    s = AvailabilitySlot(kind="telephone", weekday=0, start="12:00", end="13:00", raw="Mo 12-13")
    assert s.kind == "telephone"


def test_schema_lists_availability_as_required_array():
    props = RESPONSE_SCHEMA["properties"]
    assert props["availability"]["type"] == "array"
    assert "availability" in RESPONSE_SCHEMA["required"]
    assert "phone_call_times" not in RESPONSE_SCHEMA["required"]
    item = props["availability"]["items"]
    assert item["additionalProperties"] is False
    assert set(item["required"]) == {"kind", "weekday", "start", "end", "raw"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_analysis.py -k availability_or_schema -v` (or `-k "availability or schema"`)
Expected: FAIL (`AvailabilitySlot` undefined / field still `phone_call_times`).

- [ ] **Step 3: Write minimal implementation**

In `therapy/analysis.py`:

```python
class AvailabilitySlot(BaseModel):
    kind: Literal["telephone", "consultation", "appointment_only"]
    weekday: int | None
    start: str | None
    end: str | None
    raw: str
```

Replace the `phone_call_times: str | None` field in `ResponseAnalysis` with:

```python
    availability: list[AvailabilitySlot]
```

In `RESPONSE_SCHEMA["properties"]`, replace the `"phone_call_times": _nullable("string")` entry with:

```python
        "availability": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "kind": {"type": "string",
                             "enum": ["telephone", "consultation", "appointment_only"]},
                    "weekday": _nullable("integer"),
                    "start": _nullable("string"),
                    "end": _nullable("string"),
                    "raw": {"type": "string"},
                },
                "required": ["kind", "weekday", "start", "end", "raw"],
            },
        },
```

In `RESPONSE_SCHEMA["required"]`, replace `"phone_call_times"` with `"availability"`.

Extend `_SYSTEM_PROMPT` with a sentence:

```
" For any phone or office hours the email mentions, fill `availability`: one entry per "
"weekday+time range with kind 'telephone' (telefonische Erreichbarkeit) or 'consultation', "
"weekday as 0=Monday..6=Sunday, start/end as 'HH:MM' (24h), and raw as the original text; "
"use a single entry with kind 'appointment_only' and null weekday/start/end for "
"'nach Vereinbarung'. Empty list if no times are stated."
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_analysis.py -v`
Expected: PASS (update any existing analysis test that referenced `phone_call_times` to use `availability=[]` in its fixture).

- [ ] **Step 5: Commit**

```bash
git add therapy/analysis.py tests/test_analysis.py
git commit -m "feat: analyze emits structured availability slots (replaces phone_call_times str)"
```

---

### Task 10: Wire analyze → availability table + legacy rendering + `--reanalyze`

**Files:**
- Modify: `therapy/cli/analyze.py`, `therapy/store.py`, `therapy/availability.py`
- Test: `tests/cli/test_analyze.py` (or `tests/test_store.py` for the selector), `tests/test_availability.py`

**Interfaces:**
- Consumes: `ResponseAnalysis.availability`, `AvailabilitySlot`, `replace_availability`, `Slot`.
- Produces:
  - `availability.render_phone_times(slots: list[Slot]) -> str` — compact one-line rendering for the legacy `responses.phone_call_times` column / responses UI.
  - `availability.slots_from_analysis(slots: list[AvailabilitySlot]) -> list[Slot]` — adapt Pydantic slots to `Slot` (skip telephone/consultation entries with unparseable/missing weekday by keeping them only if weekday+start+end present; appointment_only kept as-is).
  - `store.analyzed_responses(conn, limit=None) -> list[Row]` — replies with `analyzed_at IS NOT NULL` (for `--reanalyze`).
  - `store.provider_uid_for_response(conn, row) -> str | None` — the row's `provider_uid`, else looked up by `contact_email`.
  - `store_analysis(...)` keeps its `phone_call_times` parameter (now fed the rendered string).
  - `analyze --reanalyze` flag.

- [ ] **Step 1: Write the failing tests**

```python
# add to tests/test_availability.py
from therapy.analysis import AvailabilitySlot
from therapy.availability import render_phone_times, slots_from_analysis


def test_render_phone_times_compact():
    out = render_phone_times([Slot("telephone", 0, "12:00", "13:00"),
                              Slot("appointment_only", None, None, None)])
    assert "Mo 12:00-13:00" in out
    assert "Vereinbarung" in out.lower() or "appointment" in out.lower()


def test_slots_from_analysis_adapts_and_drops_incomplete():
    aslots = [AvailabilitySlot(kind="telephone", weekday=0, start="12:00", end="13:00", raw="x"),
              AvailabilitySlot(kind="telephone", weekday=None, start=None, end=None, raw="?")]
    out = slots_from_analysis(aslots)
    assert Slot("telephone", 0, "12:00", "13:00", "x") in out
    assert len(out) == 1  # the incomplete telephone slot is dropped
```

```python
# add to tests/test_store.py
def test_analyzed_responses_selector(tmp_path):
    import datetime as dt
    from therapy import store
    conn = store.init_db(str(tmp_path / "g.db"))
    store.record(conn, "a@x.de", "A", 1, "sent")
    store.record_response(conn, contact_email="a@x.de", reply_message_id="m1", folder="INBOX",
                          from_addr="a@x.de", subject="s", received_at=dt.datetime.now(dt.timezone.utc),
                          body_text="b", matched_via="addr")
    # nothing analyzed yet
    assert store.analyzed_responses(conn) == []
    conn.close()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_availability.py -k "render_phone or from_analysis" tests/test_store.py -k analyzed_responses -v`
Expected: FAIL (functions undefined).

- [ ] **Step 3: Write minimal implementation**

In `therapy/availability.py`:

```python
_WD_ABBR = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]


def render_phone_times(slots: list[Slot]) -> str:
    """One-line human rendering of slots for the legacy phone_call_times column."""
    parts: list[str] = []
    for s in slots:
        if s.kind == "appointment_only":
            parts.append("nach Vereinbarung")
        elif s.weekday is not None and s.start and s.end:
            parts.append(f"{_WD_ABBR[s.weekday]} {s.start}-{s.end}")
    return "; ".join(parts)


def slots_from_analysis(aslots: list) -> list[Slot]:
    """Adapt LLM AvailabilitySlot objects to Slot, dropping timed slots missing weekday/times."""
    out: list[Slot] = []
    for a in aslots:
        if a.kind == "appointment_only":
            out.append(Slot("appointment_only", None, None, None, a.raw or "nach Vereinbarung"))
        elif a.weekday is not None and a.start and a.end:
            out.append(Slot(a.kind, a.weekday, a.start, a.end, a.raw or ""))
    return out
```

In `therapy/store.py`:

```python
def analyzed_responses(conn: sqlite3.Connection, limit: int | None = None) -> list[sqlite3.Row]:
    sql = "SELECT * FROM responses WHERE analyzed_at IS NOT NULL ORDER BY received_at ASC, id ASC"
    params: list[object] = []
    if limit is not None:
        sql += " LIMIT ?"; params.append(limit)
    return conn.execute(sql, params).fetchall()


def provider_uid_for_response(conn: sqlite3.Connection, row: sqlite3.Row) -> str | None:
    uid = row["provider_uid"] if "provider_uid" in row.keys() else None
    if uid:
        return uid
    r = conn.execute(
        "SELECT provider_uid FROM providers WHERE LOWER(email)=?",
        (normalize_email(row["contact_email"]),),
    ).fetchone()
    return r["provider_uid"] if r else None
```

In `therapy/cli/analyze.py`: add `--reanalyze`; select rows accordingly; pass the rendered
string to `store_analysis(phone_call_times=...)`; and write availability:

```python
from therapy.availability import render_phone_times, slots_from_analysis
from therapy.store import (
    analyzed_responses, init_db, provider_uid_for_response, replace_availability,
    store_analysis, unanalyzed_responses,
)
```

Change `analyze_pending` to accept a `reanalyze: bool` and select rows:

```python
    rows = analyzed_responses(conn, limit=limit) if reanalyze else unanalyzed_responses(conn, limit=limit)
```

In the non-dry-run write block, replace the `phone_call_times=res.phone_call_times` argument
and add the availability write:

```python
            if not dry_run:
                store_analysis(
                    conn, row["id"], model=model, analysis_json=res.model_dump_json(),
                    outcome=res.outcome, accepting_new_patients=res.accepting_new_patients,
                    appointment_offered=res.appointment_offered, contact_method=res.contact_method,
                    phone_number=res.phone_number,
                    phone_call_times=render_phone_times(slots_from_analysis(res.availability)) or None,
                    waitlist=res.waitlist, waitlist_estimate=res.waitlist_estimate,
                    decline_reason=res.decline_reason, requires_action=res.requires_action,
                    next_step=res.next_step, language=res.language, summary=res.summary,
                    relevant_excerpt=res.relevant_excerpt, confidence=res.confidence,
                )
                uid = provider_uid_for_response(conn, row)
                if uid:
                    replace_availability(conn, uid, "email_reply",
                                         slots_from_analysis(res.availability))
```

Add the flag and thread it through:

```python
@click.option("--reanalyze", is_flag=True, help="Re-run the LLM over already-analyzed replies.")
def analyze(db: str, limit: int | None, dry_run: bool, reanalyze: bool) -> None:  # noqa: F811
    ...
        analyzed, failed = analyze_pending(
            conn, client, config.openrouter_model, limit=limit, dry_run=dry_run, reanalyze=reanalyze,
        )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_availability.py tests/test_store.py tests/cli/test_analyze.py -v`
Expected: PASS. (Update any existing analyze CLI test that constructed a `ResponseAnalysis` with `phone_call_times=` to use `availability=[]`.)

- [ ] **Step 5: Commit**

```bash
git add therapy/availability.py therapy/store.py therapy/cli/analyze.py tests/
git commit -m "feat: write reply availability to the table, render legacy column, analyze --reanalyze"
```

---

### Task 11: Docs + final verification

**Files:**
- Modify: `CLAUDE.md`, `therapy/docs.md`, `README.md` (if it lists commands)

- [ ] **Step 1: Document the `callable` command and `analyze --reanalyze`**

In `CLAUDE.md` Commands, add:

```bash
uv run therapy callable                     # who can I phone right now (Europe/Berlin)
uv run therapy callable --day mon --at 14:30 # phone reachability for a specific day/time
uv run therapy analyze --reanalyze          # re-extract structured availability from past replies
```

Add a short Architecture note: a normalized `availability` table (`kind` telephone/
consultation/appointment_only, weekday, start/end, source) is parsed from 116117 `tsz`
(typ 07 = telephone), KVS weekday blocks, and email replies by `therapy/availability.py`;
populated on ingest + a one-time backfill; queried (telephone-only) by `callable`.

- [ ] **Step 2: Update `therapy/docs.md`**

Add one-line responsibilities for `therapy/availability.py` (pure slot parsers +
`slots_from_provider`/`slots_from_analysis`/`render_phone_times`) and
`therapy/cli/callable_cmd.py` (the `callable` command); note the `availability` table on the
`store.py` line and the `analyze` structured-availability change on the `analysis.py` line.

- [ ] **Step 3: Final verification**

Run: `uv run pytest -v`
Expected: PASS, output pristine.

Run: `uv run therapy --help` and `uv run therapy callable --help`
Expected: `callable` listed; `--day`/`--at` shown.

- [ ] **Step 4: Commit**

```bash
git add CLAUDE.md therapy/docs.md README.md
git commit -m "docs: document availability model, callable command, analyze --reanalyze"
```

---

## Self-Review

**1. Spec coverage:**
- `availability` table → Task 5. ✓
- `availability.py` parsers (`parse_116117_tsz`, `parse_kvs_blocks`, `parse_time_range`, `slots_from_provider`) → Tasks 1–4. ✓
- 116117 typ legend (07=telephone, 08 skipped) → Task 1/2. ✓
- analyze structured availability + prompt → Task 9; reply→table write + legacy rendering + `--reanalyze` → Task 10. ✓
- Population on upsert + one-time backfill → Task 6. ✓
- `callable` query (telephone-only, weekday/time) + CLI (now/`--day`/`--at`, Europe/Berlin) + `render_callable` → Tasks 7–8. ✓
- Error handling (skip+warn malformed; friendly no-match) → Tasks 2/3 (warnings), Task 8 (friendly). ✓
- Tests offline → every task. ✓
- Out of scope (contact_attempts/log-call) → not built. ✓

**2. Placeholder scan:** No TBD/“add error handling”/“similar to”; every code step has complete code.

**3. Type consistency:** `Slot(kind, weekday, start, end, note="")` used identically across Tasks 1–10; `kind`/`source`/`weekday`/`HH:MM` conventions consistent; `slots_from_provider -> dict[str,list[Slot]]` consumed in Task 6; `callable_providers(conn, weekday, time_hhmm)` signature matches between Task 7 (def) and Task 8 (call); `AvailabilitySlot` fields consistent between Task 9 (def) and Task 10 (use); `render_phone_times`/`slots_from_analysis` defined and used in Task 10.

**Note for the implementer — exactly which existing tests change (verified):**
- `tests/test_analysis.py:12` — a dict fixture with `"phone_call_times": ...` fed to the model: replace that key with an `"availability": [...]` list (Task 9).
- `tests/cli/test_analyze.py:22` — constructs `ResponseAnalysis(..., phone_call_times=None, ...)`: replace with `availability=[]` (Task 9/10).
- Do **NOT** change `tests/test_store.py:336` or `tests/cli/test_responses_cli.py:23`: those call `store_analysis(..., phone_call_times=None, ...)`, and `store_analysis` **keeps** its `phone_call_times` parameter (now fed a rendered string in production) — the parameter is unchanged, so these stay valid.
Update to the new contract; never weaken assertions to pass.
