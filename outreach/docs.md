# Noridoc: outreach

Path: @/outreach

### Overview

The `outreach` package ingests a saved 116117 JSON search response into a SQLite database and
sends personalised German outreach emails to psychotherapy practices ("Praxen") in order to
find a placement. It parses the JSON into typed `Provider` objects, syncs them into a
`providers` table, renders a per-recipient German salutation into a fixed message body, sends
each email over STARTTLS SMTP, and logs the outcome to an email-keyed `contact_log` table so a
run can be stopped and resumed without re-contacting anyone.

### How it fits into the larger codebase

This package is the whole pipeline. The input is `data/search_results.json` (a
reverse-engineered 116117 endpoint response); the outputs are real email to real people and
rows in `data/outreach.db`. The only public entry point is
`/Users/max/github/therapy/send_outreach.py`, a CLI that loads `Config` and calls
`outreach.runner.run`. Nothing imports back into `outreach`; it is a terminal leaf.

```
data/search_results.json ──► ingest.load_providers ──► [Provider]
                                                          │
                                       (live) store.upsert_providers ──► data/outreach.db
                                                          │                  (providers)
                              store.select_emailable ─────┤
                                                          ▼
                                     runner.run ──► SMTP (real email)
                                          │   is_sent? (email-keyed)
                                          └──► data/outreach.db (contact_log)
```

### Core Implementation

Single-responsibility modules wired together by `runner.run`:

| Module | Responsibility |
|--------|----------------|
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

- **The contact log is keyed by email, not `praxis_id`.** The 116117 `id` is positional and
  renumbers whenever the result set changes (e.g. after children-only practices were removed,
  every id shifted). Email is the only identifier stable across re-scrapes, so it is the key
  that guarantees we never email an address twice. `record()`/`is_sent()` normalize the email
  (trim + lower-case) to match the shared-inbox dedup in `select_emailable`.
- **`providers` is an upsert-only snapshot.** Keyed by `praxis_id` for the latest scrape;
  re-ingesting refreshes fields and `last_seen_at` while preserving `first_seen_at`, and never
  deletes. Nested `fg`/`psy`/`tsz` arrays and the full `raw_json` are retained.
- **Idempotency / resumability.** `is_sent()` counts only `status='sent'`, so a provider that
  previously `failed` is retried next run. `record()` uses `INSERT OR REPLACE`, so a later
  `sent` upserts over an earlier `failed` for the same email.
- **`send_with_retry` returns the connection.** On a dropped connection it reconnects once and
  returns the possibly-new `smtplib.SMTP`; callers must reassign. Reconnect triggers on
  `SMTPServerDisconnected`, `ConnectionError`, and `TimeoutError`. Because
  `smtplib.SMTPException` subclasses `OSError`, bare `OSError` is deliberately *not* caught —
  application errors like `SMTPRecipientsRefused` propagate and are recorded as `failed`.
- **`Provider.salutation` is strict.** It raises `ValueError` if `anrede` is neither `Frau`
  nor `Herr`; the runner catches this per-provider so one unaddressable record is recorded as
  a failure rather than aborting the batch.
- **Sleeps happen between sends, not after the last;** a delay of `0` is skipped.
- **Only normal runs write to the DB.** `--dry-run` and `--test-email` are non-persisting by
  design. Because this sends real email to real people, default verification to those modes.
- **Pagination.** `moreResults: true` in the JSON means more pages exist; pass several files
  to `--json` (or override `SEARCH_JSON`) and `ingest` merges them by `praxis_id`.
- **Exit code.** `RunResult.failed > 0` makes the CLI exit non-zero. A `KeyboardInterrupt`
  mid-run is caught so the SMTP connection and DB close cleanly, preserving recorded progress.

Created and maintained by Nori.
