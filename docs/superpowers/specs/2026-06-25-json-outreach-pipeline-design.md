# JSON-backed outreach pipeline — design

**Date:** 2026-06-25
**Status:** Implemented
**Branch:** `feat/json-outreach-pipeline`

> **Correction during implementation.** The original plan keyed `contact_log` on
> `praxis_id`. While verifying the migration we found the 116117 `id` is *positional*, not
> stable: removing the children-only entries renumbered every record, so all 41 already-sent
> ids pointed at different people in the new scrape. Keying the send-log on `praxis_id` would
> therefore have skipped the wrong providers and risked emailing someone twice. The contact
> log is keyed on the **(normalized) email address** instead — the only identifier stable
> across re-scrapes — which is what actually backs the "never email twice" guarantee. The
> sections below are updated to match what was built.

## Problem

The provider list was built by parsing a saved 116117.de HTML search page in a Jupyter
notebook, exporting `data/providers.{csv,json,xlsx}`. That dataset accidentally included
children-only practitioners. A reverse-engineered JSON endpoint
(`data/search_results.json`) now returns clean, structured data (no children-only entries).
We replace the HTML/notebook/CSV pipeline with a JSON → SQLite pipeline that integrates
directly with the existing `outreach/` sender.

## Goals

- Ingest `data/search_results.json` (and future paginated pages) into a new SQLite database.
- **Never lose send history.** Migrate the existing `data/contact_log.db` (41 `sent` rows)
  into the new DB *before* anything else, so we never email an address twice — including the
  one already-contacted children-only practice (praxis_id 90) that is absent from the clean
  JSON.
- Rewire `outreach/runner.py` to read providers from the DB instead of `providers.csv`.
- Clean module seams so a CLI can be added later.
- Delete the obsolete artifacts (notebook, `providers.{csv,json,xlsx}`, old `contact_log.db`)
  **only after** the send-log migration is verified.

## Non-goals (YAGNI)

- Building the CLI front-end (`cli.py`).
- Automatic pagination/fetching of additional pages (done manually; ingestion accepts extra
  files). `moreResults: true` in the response confirms more pages exist.

## Data source

Top level of `search_results.json`: `{ arztPraxisDatas: [...120], suggestions: [...], moreResults: bool }`.
Each `arztPraxisData` record (key fields):

- `id` → `praxis_id` (stable primary key, matches the old dataset)
- `anrede, titel, vorname, name, namezusatz, geschlecht` — structured name → salutation
  without regex parsing
- `email, tel, fax, handy, web`
- `strasse, hausnummer, plz, ort, lat, lon, distance` (distance in metres), `geoeffnet`
- `fg` (Fachgebiete), `psy` (therapy methods), `tsz` (Sprechzeiten) — nested arrays

## Database — `data/outreach.db` (new file)

Two independent tables.

### `providers` — synced from JSON, keyed by `praxis_id`, **upsert-only, never DELETE**

Flat columns: `praxis_id` (PK), `anrede, titel, vorname, name, namezusatz, geschlecht,
email, tel, fax, handy, web, strasse, hausnummer, plz, ort, lat, lon, distance_m,
geoeffnet`. JSON-text columns: `fachgebiete, psy, sprechzeiten`. Lossless `raw_json`.
Timestamps `first_seen_at, last_seen_at, last_synced_at` —
`ON CONFLICT(praxis_id) DO UPDATE` refreshes fields + `last_seen_at`/`last_synced_at`,
preserves `first_seen_at`.

### `contact_log` — send log, keyed by (normalized) email

Columns `email` (PK, trimmed + lower-cased), `praxis_id` (informational; the scrape-time id,
which may later drift), `name, status, error_msg, contacted_at`. **Decoupled from
`providers`**: a `sent` row persists even when its practice is no longer in the JSON, and the
email key stays valid even though `praxis_id` is not stable across scrapes. Migration re-keys
the legacy `praxis_id`-keyed log onto email, collapsing a shared inbox contacted under several
ids into one row.

## Modules (inside `outreach/`)

- **`models.py`** — frozen `Provider` dataclass + `Provider.from_json(record)`; builds the
  salutation from structured fields. Retires the brittle `parse_salutation()` regex for the
  JSON path.
- **`ingest.py`** — `load_providers(*json_paths)`: parse `arztPraxisDatas`, dedupe/merge by
  `praxis_id`, assert distinct ids, warn on `moreResults: true`.
- **`store.py`** — single DB layer: `init_db, upsert_providers, iter_emailable, is_sent,
  record`. Replaces `db.py` (deleted; imports updated).
- **`migrate.py`** — one-shot, idempotent: copy all rows from old `data/contact_log.db` into
  the new DB's `contact_log` via `INSERT OR IGNORE` (never overwrites a newer row). Old DB
  opened read-only.
- **`runner.py`** — rewired: ingest JSON → upsert providers → iterate emailable from DB →
  send → record. Keeps the `is_sent` gate, the dry-run/test-email no-write rule, and the
  randomized throttle. Salutation comes from the model.
- **`send_outreach.py`** — same flags; optional `--json` (default `data/search_results.json`,
  accepts multiple paginated files).

## Data flow

`search_results*.json → ingest.load_providers → [Provider] → store.upsert_providers →
providers table`. Then `runner` iterates emailable providers, gated by `is_sent` (migrated
history), sends via `mailer`, and records into `contact_log`.

## Safety guarantees

1. **Migrate-first ordering:** send-log migration runs and is verified (41 rows) before any
   deletion or send.
2. Old `contact_log.db` opened read-only during migration.
3. `providers` upsert-only — no deletes; children-only simply never reappear.
4. Migration `INSERT OR IGNORE` — idempotent, never clobbers a newer send.
5. Deletion of obsolete files happens last, after verification.

## Testing

- `models.from_json`: field mapping + salutation from a fixture record.
- `ingest`: multi-file dedupe/merge, `moreResults` warning.
- `store`: upsert preserves `first_seen_at` and never deletes; `is_sent`/`record` behaviour.
- `migrate`: copies all old rows, idempotent, does not overwrite an existing newer row.
- Existing template test stays green (or is updated alongside the salutation move).

## Cleanup (last step, after verification)

Delete `notebooks/01_parse_arztsuche.ipynb`, `data/providers.{csv,json,xlsx}`, the old
`data/contact_log.db`, and `outreach/db.py`. Update `CLAUDE.md` to describe the new pipeline.
