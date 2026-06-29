# Spec B — Structured Availability — Design Spec

> Sub-spec B of the KVS + multi-channel architecture
> (`2026-06-29-kvs-multichannel-architecture-design.md`). Builds on Spec A
> (unified `provider_uid` catalogue + KVS source, already merged to `main`).

## Goal

Turn the three sources' messy availability data into **one normalized, queryable model**
so the owner can answer **"who can I phone right now / today / at 14:30?"**. Callable matches
**telephone windows only** (the strict, no-false-positive choice). Consultation and
appointment-only hours are still captured for completeness and future use, but do not make a
provider "callable".

## Decisions (locked with the owner)

1. **Callable = telephone windows only.** `116117 typ=07`, KVS "Telefonische Erreichbarkeit",
   and reply-extracted telephone slots. Office/consultation hours are stored but never count
   as callable.
2. **`analyze` re-analyzes ALL past replies** to backfill structured availability (worth the
   OpenRouter spend for uniform data).
3. **`callable` is read-only in Spec B.** Logging call attempts/outcomes, the
   `contact_attempts` table, and uncontacted-first worklist prioritization remain in Spec C.

## Reference — the 116117 `typ` legend (authoritative)

Extracted from the 116117 SPA (`mapSprechzeitTypCodeToLabel`):

| `typ` | label | → `kind` |
|------|-------|---------|
| 01 | Sprechstunde | consultation |
| 02 | Sprechstunde ohne Termin | consultation |
| 03 | Sprechstunde mit Termin | consultation |
| 04 | Sprechstunde der Arztgruppe | consultation |
| 05 | Psych. Sprechstunde mit Termin | consultation |
| 06 | Psych. Sprechstunde ohne Termin | consultation |
| **07** | **Telefonische Erreichbarkeit** | **telephone** |
| 08 | Hausbesuche/Pflegeheim | *(skipped)* |

In the saved data `typ=07` occurs 3052 times, so 116117 providers already carry usable
telephone windows. The 116117 `tsz` is a **date-keyed rolling calendar** (`{"d":"2026-06-29",
"typTsz":[{"typ":"07","sprechzeiten":[{"z":"09:20 - 11:00"}]}]}`); KVS gives weekday-labelled
text blocks (`"Montag 12:00-13:10 Uhr Mittwoch 12:00-13:00 Uhr"`).

## Hard constraints

- Python `>=3.14`, run via `uv`; `from __future__ import annotations`; modern type hints.
- All user-facing output via `therapy/ui.py` (rich). `data/outreach.db`/`.env` gitignored.
- TDD; pure parsing logic separated from I/O and unit-tested offline.
- Times are local German wall-clock (Europe/Berlin); `callable --now` uses Berlin time.
- Reuse Spec A's `provider_uid` identity and the `sources` stored on each provider.

## Architecture

### 1 · `availability` table (`therapy/store.py`)

```sql
CREATE TABLE IF NOT EXISTS availability (
    id           INTEGER PRIMARY KEY,
    provider_uid TEXT NOT NULL,
    kind         TEXT NOT NULL,      -- 'telephone' | 'consultation' | 'appointment_only'
    weekday      INTEGER,            -- 0=Mon..6=Sun; NULL for appointment_only
    start        TEXT,               -- 'HH:MM'; NULL for appointment_only
    end          TEXT,               -- 'HH:MM'; NULL for appointment_only
    source       TEXT NOT NULL,      -- '116117' | 'kvs' | 'email_reply'
    note         TEXT,               -- raw original fragment
    UNIQUE(provider_uid, kind, weekday, start, end, source)
);
CREATE INDEX IF NOT EXISTS idx_availability_lookup
    ON availability(kind, weekday);
```

The UNIQUE key makes (re)population idempotent (`INSERT OR IGNORE`). Availability is derived
data: a provider's rows for a given `source` are rebuilt by deleting that
`(provider_uid, source)` slice and re-inserting, so re-ingest/re-analyze refreshes cleanly
without touching other sources' rows.

### 2 · `therapy/availability.py` (pure parsers + helpers)

A small dataclass and pure functions — no DB, no network:

```python
@dataclass(frozen=True)
class Slot:
    kind: str                # 'telephone' | 'consultation' | 'appointment_only'
    weekday: int | None
    start: str | None        # 'HH:MM'
    end: str | None
    note: str = ""
```

- `TYP_KIND: dict[str, str]` — the legend table above (08 absent → skipped).
- `WEEKDAYS: dict[str, int]` — `Montag…Sonntag` → 0…6 (lowercased keys).
- `parse_time_range(text) -> tuple[str, str] | None` — tolerant of `"08:00 - 13:00"`,
  `"09:00-12:00"`, trailing `"Uhr"`; normalizes to `("08:00", "13:00")`.
- `parse_116117_tsz(tsz: list[dict]) -> list[Slot]` — for each date entry, `weekday =
  date.fromisoformat(d).weekday()`; for each `typTsz` map `typ`→kind (skip 08 and unknown),
  parse each `z`; emit slots and dedupe identical `(kind, weekday, start, end)` across the
  rolling window. `note` = the original `z`.
- `parse_kvs_blocks(consultation_raw, phone_hours_raw, appointment_only) -> list[Slot]` —
  split each weekday-labelled block on German weekday names, parse each day's one-or-more
  time ranges; `phone_hours_raw`→telephone, `consultation_raw`→consultation. When
  `appointment_only` is true, append one `Slot('appointment_only', None, None, None)`.
- `slots_from_provider(provider) -> dict[str, list[Slot]]` — dispatch on the provider's
  `sources`: parse `sources["116117"]["tsz"]` and/or the `sources["kvs"]` raw blocks, returning
  slots grouped by source string for the store to persist.

### 3 · `analyze` upgrade (`therapy/analysis.py` + `store.py`)

- `ResponseAnalysis.phone_call_times: str` is replaced by
  `availability: list[AvailabilitySlot]`, where `AvailabilitySlot` is a Pydantic model:
  `kind: Literal['telephone','consultation','appointment_only']`, `weekday: int | None`,
  `start: str | None`, `end: str | None`, `raw: str`. `RESPONSE_SCHEMA` gains the array (strict
  json_schema: array of objects, all properties required, `additionalProperties:false`).
- The system prompt is extended to extract phone/consultation times into that structure
  (German weekday → 0–6; "nach Vereinbarung" → an `appointment_only` entry; only what the
  email states).
- On analyze, after storing the row, the extracted slots are written to `availability`
  (`source='email_reply'`, `provider_uid` from the reply's linked contact). The legacy
  `responses.phone_call_times` column is retained (now stores a compact rendering for the
  responses view), so the responses UI is unaffected.
- **`therapy analyze --reanalyze`** re-runs the LLM over already-analyzed replies
  (`analyzed_at IS NOT NULL`), refreshing their analysis and their `email_reply` availability
  slices. Without the flag, `analyze` processes only unanalyzed replies as today.

### 4 · Population & backfill

- `upsert_providers` calls `slots_from_provider` and persists each provider's
  `116117`/`kvs` availability (delete-its-source-rows-then-insert), so every `ingest`
  keeps availability in sync with the catalogue.
- `init_db` runs a **one-time idempotent backfill**: when the `availability` table is created
  for the first time (it did not exist before) and `providers` is non-empty, it parses every
  stored provider's sources into availability. This populates the data already loaded in
  Spec A without requiring a re-ingest. (Guarded so it never re-runs on subsequent opens.)

### 5 · `callable` query + CLI

- `store.callable(conn, *, weekday: int, time_hhmm: str) -> list[CallableHit]` — providers
  with a `telephone` slot where `weekday` matches and `start <= time_hhmm <= end` (string
  compare is valid for zero-padded `HH:MM`). Returns the provider plus the matching slot(s).
  Deduped per provider.
- `therapy callable` (`therapy/cli/callable_cmd.py`): default = **now** in Europe/Berlin;
  `--day {mon..sun}` and/or `--at HH:MM` override the weekday/time; combinable. Renders a rich
  table via `ui` (name, phone, the matching window, source). Read-only — no DB writes.
- A `ui.render_callable(hits)` renderer added to `therapy/ui.py` (table; phone emphasized).

### 6 · Error handling

- Unparseable time fragments / unknown `typ` / unknown weekday are **skipped with a logged
  warning**, never raising — a malformed availability fragment must not abort an ingest or a
  reply analysis. The provider/reply is still stored; only the bad slot is dropped.
- `callable` with no matches prints a friendly "no providers reachable by phone at <when>"
  via `ui`, exit 0.

### 7 · Testing (all offline)

- `availability.py`: `parse_time_range` (the format variants), `parse_116117_tsz` (rolling
  calendar → deduped weekly slots; 07→telephone, 08 skipped), `parse_kvs_blocks` (real KVS
  raw text incl. `appointment_only`), `slots_from_provider` dispatch.
- `store`: availability upsert idempotency (UNIQUE), per-source refresh, `callable` query
  (boundary times, weekday match, telephone-only filtering), one-time backfill guard.
- `analysis`: the new `ResponseAnalysis` schema validates; `--reanalyze` selects analyzed rows
  (logic-level, LLM client faked).
- CLI: `therapy callable` with frozen "now", `--day`, `--at` (CliRunner, offline).

## Modules touched

- New: `therapy/availability.py`, `therapy/cli/callable_cmd.py`,
  `tests/test_availability.py`, `tests/cli/test_callable.py`.
- Modified: `therapy/store.py` (table, populate-on-upsert, backfill, `callable`),
  `therapy/analysis.py` (schema + prompt), `therapy/cli/analyze.py` (`--reanalyze` +
  availability write), `therapy/ui.py` (`render_callable`), `therapy/cli/__init__.py`
  (register `callable`), `therapy/runner.py`/`responses.py` only as needed for the analyze
  availability write, plus docs.

## Out of scope (→ Spec C)

`contact_attempts` event log, `log-call`, phone outcome taxonomy, uncontacted-first
`call-list` prioritization, the unified multi-channel funnel.
