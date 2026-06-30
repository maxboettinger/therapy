# Auto-import scrapes + rich change summary — design

_Date: 2026-06-30_

## Background

A KVS ingest appeared to "do nothing": `therapy status` showed more providers but the
`Emailable` count was unchanged, even though the scrape reportedly found 110+ providers
with emails. Investigation showed **no data bug**:

- The DB held only `116117` providers; **no KVS rows existed** and
  `data/kvs/kvs_results.json` was never written (only a manual `.har` browser archive).
- The "218 providers" / "110+ with emails" numbers were the **116117** pipeline
  (`data/search_results.json` has 218 records / 115 emails; the "(N with email)" line is
  printed by `therapy scrape`, not `scrape-kvs`, which cannot report emails since
  `Provider.from_kvs()` hard-codes `email=""`).
- `Emailable 109` is correct: 130 provider rows resolve to **109 distinct inboxes**
  (14 shared practice inboxes, e.g. one used by 6 providers); `select_emailable()`
  dedupes by inbox.

So the user re-ingested the **116117** dataset believing it was KVS. Two root usability
gaps caused the confusion and motivate this change:

1. **`ingest`/scrape output is opaque** — it reports "Ingested N providers from M file(s)"
   with no sense of what actually changed (new vs. updated vs. unchanged) or whether the
   emailable set moved.
2. **The scrape → ingest handoff is manual** — a successful scrape writes only a JSON file;
   the user must remember a separate `ingest` step, and a silently-failed scrape (KVS)
   leaves no file to ingest, which is easy to miss.

## Goals

1. Report the **actual** catalogue change after any import: new / updated / unchanged rows,
   input composition by source, and the emailable-inbox delta.
2. Make `therapy scrape` and `therapy scrape-kvs` **auto-import** their results into the DB
   (still writing the JSON file as an audit/re-ingestable artifact), with a `--no-db`
   opt-out. After this change, `therapy ingest` is needed only for **hand-saved** JSON files.

## Non-goals

- Fixing the KVS scraper's search → list failure. Tracked as a follow-up (see below).
- Changing the dedup/merge semantics, the contact-log keying, or availability handling.

## Decisions (from brainstorming)

- **Keep the JSON file AND upsert** on every non-`--no-db` scrape. The file remains an
  audit trail and a re-ingestable artifact; the existing `.backup` safety net stays.
- **Add a `--no-db` opt-out** on both scrape commands (auto-import is the default). Useful
  for safely testing a live scrape — especially the flaky KVS one — without mutating the DB.
- **Auto-import + summary now; KVS site bug as a separate follow-up.**

## Design

### 1. `upsert_providers` returns an `UpsertStats` report

`therapy/store.py` gains a frozen dataclass and `upsert_providers` returns it (today it
returns `None`):

```python
@dataclass(frozen=True)
class UpsertStats:
    total: int                  # providers processed (new + updated + unchanged)
    new: int                    # provider_uid not previously in the DB
    updated: int                # existed, but merged content differs from stored
    unchanged: int              # existed, merged content identical to stored
    by_source: dict[str, int]   # incoming composition, e.g. {"116117": 218}
    emailable_before: int       # distinct emailable inboxes in the DB before the upsert
    emailable_after: int        # distinct emailable inboxes in the DB after the upsert
```

Computation:

- The loop already fetches `existing_row` per provider. Classify **before** writing:
  - no existing row → `new`
  - existing row → reconstruct the existing `Provider`, merge, and compare
    `_provider_params(merged) == _provider_params(existing)` (this dict excludes
    timestamps): equal → `unchanged`, else → `updated`.
- `by_source` = `Counter(p.source for p in providers)`.
- `emailable_before` / `emailable_after` = `len(emailable_providers(conn))` snapshotted
  before the loop and after the final commit.
- **Write behavior is unchanged** — every sighting still bumps `last_seen_at` /
  `last_synced_at`. Only the classification is added; we do not skip writes for unchanged
  rows (a re-sighting is still a sighting).

### 2. Shared renderer `ui.render_import_summary`

`therapy/ui.py` gains one renderer used by all three entry points, so output never drifts:

```
╭─ catalogue updated ──────────────────────╮
│ In file(s)   218  (116117 218)           │
│ New            0                          │
│ Updated        4                          │
│ Unchanged    214                          │
│ Emailable    109 → 109  (+0)              │
│ Database     data/outreach.db            │
╰──────────────────────────────────────────╯
```

- Uses the existing semantic Theme (label/value styles); the emailable delta is styled
  green when it increases, muted when `+0`.
- Dynamic strings wrapped in `rich.text.Text` per the project convention.

### 3. Coordinator `apply_providers_to_db`

To avoid duplicating open/upsert/close across three CLIs, add to `therapy/ingest.py`:

```python
def apply_providers_to_db(providers: list[Provider], db: str) -> UpsertStats:
    conn = init_db(db)
    try:
        return upsert_providers(conn, providers)
    finally:
        conn.close()
```

### 4. CLI changes

- **`ingest`** (`cli/ingest.py`): call `apply_providers_to_db`, then
  `ui.render_import_summary(stats, db_path=db)` instead of the one-line success. Role
  unchanged (hand-saved files).
- **`scrape`** (`cli/scrape.py`): after writing the JSON (+ `.backup`), unless `--no-db`:
  `providers = load_providers(out_path)` → `apply_providers_to_db(providers, db)` →
  `render_import_summary`. New options: `--db` (default `data/outreach.db`, envvar
  `OUTREACH_DB`) and `--no-db`. Reusing `load_providers(out_path)` keeps the parse/dedup
  path identical to `ingest` (no drift).
- **`scrape-kvs`** (`cli/scrape_kvs.py`): identical treatment on `kvs_results.json`; same
  `--db` / `--no-db` options. The closing hint changes from "Run `therapy ingest …`" to a
  confirmation that the catalogue was updated (or, under `--no-db`, the manual-ingest hint).

### 5. Error handling

The scrape writes its JSON file **before** the DB step. If the upsert fails, the file is
safely on disk; the command prints the error and tells the user they can recover with
`therapy ingest <file>`. Scrape work is never lost.

### 6. Testing (TDD)

- **`store`**: `upsert_providers` returns correct `new` / `updated` / `unchanged` across
  fresh insert, identical re-insert (→ unchanged), and content-changed re-insert
  (→ updated); `by_source` and `emailable_before/after` correct (including a shared-inbox
  case so the emailable delta is exercised).
- **`ingest` CLI**: summary Panel shows the counts (temp DB, `CliRunner`).
- **`scrape` / `scrape-kvs` CLI**: monkeypatch the crawl / `scrape_kvs` to return fixed
  records (no network / no browser); assert `--no-db` writes the file but leaves the DB
  untouched, and the default path imports and renders the summary.

## Follow-up (separate change): KVS search → list failure

Out of scope here, documented so it isn't lost. Evidence:

- Chromium **is** installed (`~/Library/Caches/ms-playwright/chromium-1223`), so a missing
  browser is not the cause.
- The manual `.har` made 27 requests to `search.jsf` and **zero** to `list.jsf` /
  `detail.jsf` — the session never advanced past search. `scrape_kvs` does
  `page.wait_for_url("**/list.jsf")` after clicking "Arztsuche starten"; if the submit
  doesn't navigate it waits 60s, throws, prints a red error, exits 1, and writes no file —
  matching the "I ran it but got nothing" symptom.

Likely cause: the JS `evaluate` that sets the "Psychotherapeut" radio + `distance` value
doesn't "take" before submit, or a JSF validation error keeps the page on `search.jsf`.
Diagnosis needs a live `--no-headless` run to capture the real exception. The new `--no-db`
flag makes that run safe (no DB mutation).
