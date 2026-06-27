# Noridoc: therapy

Path: @/therapy

### Overview

The `therapy` package has two responsibilities: crawling the 116117 therapist-search API to
produce a complete local JSON snapshot, and reading that snapshot into a SQLite database to
send personalised German outreach emails to psychotherapy practices ("Praxen"). It parses the
JSON into typed `Provider` objects, syncs them into a `providers` table, renders a per-recipient
German salutation into a fixed message body, sends each email over STARTTLS SMTP, and logs the
outcome to an email-keyed `contact_log` table so a run can be stopped and resumed without
re-contacting anyone.

### How it fits into the larger codebase

The package is the entire pipeline. `scrape.py` produces `data/search_results.json`; the ingest
→ store → mailer modules consume it. All CLI entry points are exposed via the unified `therapy`
console script (`therapy/cli/`): `therapy scrape` (crawl stage) and `therapy send` (email
stage). Nothing imports back into `therapy`; it is a terminal leaf.

```
therapy scrape ──► scrape.crawl_area ──► scrape.finalize ──► data/search_results.json
  (cli/scrape.py)   (adaptive quadtree,                              │
                     defeats 120-cap)                               │
                                                                    ▼
                                          ingest.load_providers ◄───┘
                                                    │
                                     store.upsert_providers ──► data/outreach.db (providers)
                                                    │
                                     store.select_emailable
                                                    │
                                              runner.run ──► SMTP (real email)
                                                    │   is_sent? (email-keyed)
                                                    └──► data/outreach.db (contact_log)
```

### Core Implementation

Single-responsibility modules wired together by `runner.run` (email stage) and `crawl_area` /
`finalize` (crawl stage):

| Module | Responsibility |
|--------|----------------|
| `scrape.py` | Token generation (`req_val_plz`, `req_val_latlon`), geometry helpers, `provider_key` dedupe, adaptive `crawl_area` quadtree, polite retrying `SearchClient`, and `finalize()`. |
| `config.py` | Frozen `Config`; `load_config()` reads every field from `.env` via `_require()` (raises `ValueError` on any missing/empty var). Paths: `SEARCH_JSON`, `OUTREACH_DB`, `EMAIL_TEMPLATE`. |
| `models.py` | Frozen `Provider` + `Provider.from_json()`; `.salutation` built from structured `anrede/titel/name`; `.is_emailable`; `.raw` keeps the full record. |
| `ingest.py` | `load_providers(*json_paths)` parses `arztPraxisDatas`, merges/dedupes by `praxis_id` (later file wins), sorts, warns on `moreResults`. |
| `store.py` | SQLite layer: `init_db`, `upsert_providers` (never deletes), `select_emailable`/`emailable_providers`, email-keyed `is_sent`/`record`, `normalize_email`. |
| `migrate.py` | One-shot `migrate_contact_log()` re-keys a legacy `contact_log.db` onto email and copies it in (read-only source, `INSERT OR IGNORE`). |
| `template.py` | `load_template()`, and `render()` = pure `{anrede}` substitution of a ready-made salutation. |
| `mailer.py` | `connect()` (STARTTLS login), `build_message()`, `send_with_retry()`. |
| `runner.py` | Orchestration, mode branching, sleeps, and the `RunResult` tally. |

`runner.run` loads the template and ingests the JSON. In dry-run / test-email modes it works
purely in memory (`select_emailable` over the freshly parsed providers) and touches no DB. In
a normal run it `upsert_providers` into the catalogue, reads back `emailable_providers`,
optionally truncates to `limit`, then iterates: skip anything whose email `is_sent`, send the
rest, record `sent`/`failed`.

### Things to Know

- **The 120-result cap is defeated by `scrape.py`.** The 116117 API returns at most 120 results
  per query and does not paginate. `crawl_area` tiles the target area as an adaptive quadtree:
  each tile is queried, and wherever the cap bit (the tile's "reach" doesn't cover its full
  diagonal) the tile is split into four quadrants and recursed. `finalize()` recomputes
  distances from the home centre and renumbers `id` so the output is identical in shape to a
  single-query `search_results.json`. See `@/docs/116117-api.md` for full protocol details.
- **The `req-val` header is clock-derived obfuscation, not a server token.** `req_val_latlon`
  and `req_val_plz` reproduce the SPA's client-side algorithm. The server re-derives the
  expected value from the body and rejects mismatches with HTTP 500. A fresh token is generated
  per request attempt.
- **`provider_key` is the dedupe key across tiles**, not `id` (positional, renumbers per query)
  or `distance` (relative to each tile's query centre). The key is normalised name + address.
- **The contact log is keyed by email, not `praxis_id`.** The 116117 `id` is positional and
  renumbers whenever the result set changes. Email is the only identifier stable across
  re-scrapes, so it is the key that guarantees we never email an address twice.
  `record()`/`is_sent()` normalize the email (trim + lower-case) to match the shared-inbox
  dedup in `select_emailable`.
- **`providers` is an upsert-only snapshot.** Keyed by `praxis_id` for the latest scrape;
  re-ingesting refreshes fields and `last_seen_at` while preserving `first_seen_at`, and never
  deletes. Nested `fg`/`psy`/`tsz` arrays and the full `raw_json` are retained.
- **Idempotency / resumability.** `is_sent()` counts only `status='sent'`, so a provider that
  previously `failed` is retried next run. `record()` uses `INSERT ... ON CONFLICT(email) DO UPDATE`,
  so a later `sent` upserts over an earlier `failed` for the same email while preserving
  `response_status` and (via COALESCE) an already-stored `sent_message_id`.
- **`send_with_retry` returns the connection.** On a dropped connection it reconnects once and
  returns the possibly-new `smtplib.SMTP`; callers must reassign. Reconnect triggers on
  `SMTPServerDisconnected`, `ConnectionError`, and `TimeoutError`. Because
  `smtplib.SMTPException` subclasses `OSError`, bare `OSError` is deliberately *not* caught —
  application errors like `SMTPRecipientsRefused` propagate and are recorded as `failed`.
- **`Provider.salutation` is strict.** It raises `ValueError` if `anrede` is neither `Frau`
  nor `Herr`; the runner catches this per-provider so one unaddressable record is recorded as
  a failure rather than aborting the batch.
- **Sleeps happen between sends, not after the last;** a delay of `0` is skipped.
- **Only normal email runs write to the DB.** `--dry-run` and `--test-email` are non-persisting
  by design. Because this sends real email to real people, default verification to those modes.
- **Exit code.** `RunResult.failed > 0` makes the CLI exit non-zero. A `KeyboardInterrupt`
  mid-run is caught so the SMTP connection and DB close cleanly, preserving recorded progress.

Created and maintained by Nori.
