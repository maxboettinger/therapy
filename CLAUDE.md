# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

Personal tooling to find a psychotherapy placement and navigate the German healthcare
system through data mining and automation. The data subject is the repo owner; treat the
contents of `data/` and `research/` as private. `research/vorgehen-plan-claude.md` holds the
domain/legal context (TK insurance, 2-year Frist, Kostenerstattung, 116117/TSS) that
motivates the pipeline.

## Commands

Python 3.11 or newer, managed by **uv**. Always run code through `uv run` so the project venv and
deps resolve correctly.

```bash
uv sync                                   # install/refresh deps
uv run pytest                             # full test suite
uv run therapy --help                     # list all commands
uvx ruff check --isolated --select E9,F therapy tests bench  # lint
uv run python bench/bench.py              # benchmark: writes bench/latest.json, compares with bench/baseline.json

uv run therapy scrape --radius 10         # crawl 116117 -> JSON + auto-import into the DB
uv run therapy scrape --radius 10 --no-db # crawl only; write JSON, leave the DB untouched
uv run therapy ingest data/page1.json     # import a HAND-SAVED JSON page (scrape auto-imports)
uv run therapy status                     # pipeline counts
uv run therapy log --status failed        # recent contact-log rows
uv run therapy providers --search müller  # search the catalogue
uv run therapy send --dry-run             # preview, no SMTP, no DB write
uv run therapy send --test-email you@x.de # one real send to your address
uv run therapy send                       # guarded live run (preview + y/N prompt)
uv run therapy send --yes                 # live run, no prompt (scripts/cron)

uv run therapy check --dry-run             # read-only IMAP scan, print matched replies
uv run therapy check                       # store matched replies, update response_status
uv run therapy analyze --dry-run           # LLM-analyze pending replies, print only
uv run therapy analyze                     # write structured analysis to the DB
uv run therapy analyze --reanalyze         # re-extract structured availability from past replies
uv run therapy responses --outcome declined # view/filter analyzed replies
uv run therapy responses --detail          # full per-reply analysis as panels

uv run therapy callable                    # who can I phone right now (Europe/Berlin)
uv run therapy callable --day mon --at 14:30 # phone reachability for a specific day/time

uv run therapy call-list                   # phone worklist, uncontacted first
uv run therapy call-list --reachable-now   # only those reachable by phone right now
uv run therapy log-call "behrens" --outcome reached_full --note "voll"  # log a call
uv run therapy calls --outcome reached_appointment  # recent logged calls

# KV-Sachsen (second source — phone-only, no email)
uv run playwright install chromium                             # one-time: browser for the KVS scraper
uv run therapy scrape-kvs --plz 04103 --radius 5             # crawl KV-Sachsen -> JSON + auto-import
uv run therapy scrape-kvs --plz 04103 --radius 5 --no-db     # crawl only; write JSON, skip DB import

# eTerminservice (TSS appointment poller — Vermittlungscode required)
uv run therapy termine --dry-run        # check now; print only, no DB write, no Telegram
uv run therapy termine                  # check, record new slots, Telegram-alert on new ones
uv run therapy termine --no-notify      # record to DB but send no Telegram
uv run therapy termine --code X --plz 04103 --radius 10   # ad-hoc overrides

uv run therapy autobook --dry-run        # detect only; show would-be slot, no pi, no DB write
uv run therapy autobook                  # auto-book the first new slot via the pi agent
```

## Architecture

One pipeline: a saved 116117 JSON response (`data/search_results.json`) is ingested into a
SQLite database (`data/outreach.db`), and the outreach sender reads providers from there.
Everything lives in `therapy/` + `therapy/cli/`; there is no notebook and no
intermediate CSV.

### Data source — `data/search_results.json`
A reverse-engineered 116117 search endpoint response: `{ arztPraxisDatas: [...],
suggestions: [...], moreResults: bool }`. Each `arztPraxisData` carries the name pre-split
into `anrede/titel/vorname/name/namezusatz`, contact fields (`email/tel/fax/handy/web`),
address + `lat`/`lon`, `distance` (metres), and nested `fg` (Fachgebiete) / `psy` (methods) /
`tsz` (Sprechzeiten). **`id` is positional, not stable** — it renumbers whenever the result
set changes, so it must never be used as a cross-scrape key (see the contact log below).
`moreResults: true` means the page is truncated; capture further pages and pass them all as
positional arguments to `therapy ingest` to merge them.

### Second source — KV-Sachsen (`data/kvs/kvs_results.json`)
KV-Sachsen (KVS) is a stateful JSF web app scraped via Playwright. **Providers found here
have no email — they are phone-only.** Raw availability text (`consultation_raw`,
`phone_hours_raw`) and Leistungen are preserved verbatim for later Specs B/C (scheduling
and callable-provider ranking).

Providers from both sources are unified by `provider_uid` (a 16-hex-char SHA-1 of
normalised name + address, computed by `provider_uid` in `therapy/models.py`). The `providers` table is
now keyed by `provider_uid` (not `praxis_id`) and carries `source` + `sources_json` columns
so multi-source records can be distinguished and merged.

To add KVS providers to the catalogue:
```bash
uv run playwright install chromium                             # one-time browser install
uv run therapy scrape-kvs --plz 04103 --radius 5              # crawl + auto-import into outreach.db
uv run therapy scrape-kvs --plz 04103 --radius 5 --no-db      # crawl only; import later via ingest
```

### Third source — eTerminservice (`therapy/ets/`)
A TSS appointment poller for a held **Vermittlungscode**. The KBV eTerminservice site
exposes a clean JSON API (HTTP Basic auth, code as password — no browser, unlike KVS):
`ets/client.py` calls `/login` (validate) + `/search` (availability) + `/status` (booking
deadline); `ets/parse.py` flattens the response into `Slot`s with a stable `slot_identity`;
`ets/check.py` reconciles against the upsert-only `ets_slots` table (dedupe: alert only on
NEW openings, re-alert if a slot vanished and reappeared); `ets/notify.py` sends a Telegram
message on new slots. Config: `ETS_CODE`/`ETS_PLZ`/`ETS_LEISTUNGEN`/`ETS_RADIUS` and
`TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` in `.env`. Designed for cron; the `ets_slots` table
is the substrate for the auto-booker (see the Auto-booker section below).

### Auto-booker (`therapy/autobook.py`, `therapy/pi_agent.py`)
`autobook` extends the poller from notify-only to notify-and-book. `run_autobook` reuses
`ets.check.run_check` to detect new slots, guards against double-booking via
`store.is_already_booked` (local `ets_bookings` record OR the portal `/status` string), and
on a new slot invokes an injected `pi_runner` — `pi_agent.run_pi`, which renders
`automations/book_prompt.md`, shells out to `pi -p` (pi writes/runs Playwright on the fly),
and parses pi's result file (fallback: a `BOOKING_RESULT:` stdout marker) into a `PiResult`, defined in `pi_agent.py`. Every effect
(`client`, `pi_runner`, `notifier`) is injectable, so `run_autobook` is unit-tested without a
browser/subprocess/network. A SUCCESS writes `ets_bookings` (self-disarm) and Telegram-pings
✅; any failure pings ❌ with the manual booking URL. A macOS **launchd LaunchAgent** drives
it via `automations/autobook.sh` (portable mkdir-lock, `.disabled` kill-switch); install/
remove with `automations/install.sh` / `uninstall.sh`. The `ets_bookings`
table books the single-use code at most once, ever.

### Modules (`therapy/`)
Each has a single responsibility:

- `config.py` — three frozen config dataclasses loaded from `.env` via `_require()`, each
  raising `ValueError` on a missing/empty var (surfaced as a friendly message by the CLI):
  `Config` (SMTP, paths, and the `DELAY_MIN_SECONDS`/`DELAY_MAX_SECONDS` throttle, via
  `load_config()`), `ImapConfig` (IMAP credentials, `load_imap_config()`), and
  `AnalysisConfig` (OpenRouter, `load_analysis_config()`). Path vars are `SEARCH_JSON`,
  `OUTREACH_DB`, `EMAIL_TEMPLATE`.
- `models.py` — frozen `Provider` dataclass + `Provider.from_json()` (116117) and
  `Provider.from_kvs()`. Builds the salutation (`Sehr geehrte Frau Dr. …,`) from structured
  `anrede/titel/name` fields; raises `ValueError` if `anrede` is neither `Frau` nor `Herr`.
  Carries `source`, `provider_uid`, and the full original record in `.raw`. `provider_uid(rec)`
  is the stable 16-hex-char identity, hashed from the normalised name and address fields by
  `normalize_identity_fields`. It keys the `providers` table across sources (116117 `id` and
  KVS row indices are both positional and unstable).
- `ingest.py` — `load_providers(*json_paths)`: parses both 116117 (`arztPraxisDatas`) and
  KVS (`{"source":"kvs","providers":[…]}`) file shapes, merges/dedupes by `provider_uid`
  (non-empty-wins; 116117 authoritative for email/geo), sorts ascending, and warns on
  `moreResults: true`. `apply_providers_to_db(providers, db)` wraps `upsert_providers` for
  the CLI; `scrape` and `scrape-kvs` call it automatically — use `ingest` only for hand-saved
  JSON files.
- `store.py` — the SQLite layer. `providers` table is upsert-only (never deletes), keyed by
  `provider_uid` with `source`/`sources_json` columns; nested arrays + `raw_json` preserved.
  **`contact_log` is keyed by (lower-cased) email** — the only identifier stable across
  re-scrapes — which is what guarantees we never email an address twice. `is_sent()` counts
  only `status='sent'`, making runs **idempotent / resumable**. `select_emailable()` filters
  to non-empty email and dedupes shared inboxes (lowest `praxis_id` wins).
  `upsert_providers` returns `UpsertStats` (new/updated/unchanged counts + emailable
  before→after delta) rendered by `ui.render_import_summary` as a "catalogue updated" Panel;
  it writes providers and availability in one transaction. `status_counts(conn)` returns the
  flat counts behind `status`.
- `kvs/parse.py` — pure HTML parsers (no browser): `parse_list_rows()` (KVS datatable),
  `parse_detail()` (detail.jsf page), and `merge_list_and_detail()`. No side effects.
- `kvs/scrape.py` — Playwright driver for the KVS JSF site. `scrape_kvs(plz, radius, *)`
  navigates search → list → detail pages and returns raw KVS records; `build_kvs_payload()`
  shapes them into the `{"source":"kvs","providers":[…]}` file that `ingest` consumes.
  `ALLOWED_RADII` enumerates the valid Umkreis values.
- `mailer.py` — STARTTLS SMTP. `send_with_retry()` reconnects once on a dropped connection
  (`SMTPServerDisconnected`, `ConnectionError`, or `TimeoutError`) and returns
  `(connection, message_id)` — callers must reassign `smtp, message_id = send_with_retry(...)`
  (the `Message-ID` is persisted to `contact_log.sent_message_id` for later reply matching).
  Note `smtplib.SMTPException` subclasses `OSError`, so application-level errors like
  `SMTPRecipientsRefused` are deliberately *not* caught here and propagate to be recorded as
  `failed`.
- `runner.py` — orchestrates: ingest JSON → (live) upsert providers → select emailable →
  branch on mode. `--dry-run` and `--test-email` work in memory and never touch the DB; only
  a normal run syncs the catalogue, records sends gated by `is_sent`, and throttles with a
  randomised `DELAY_MIN_SECONDS`/`DELAY_MAX_SECONDS` sleep between (not after) messages.
  `load_template(path)` reads the email template, and `render(template, salutation)`
  substitutes the ready-made `{anrede}` salutation by plain string replacement.
- `cli/__init__.py` — the shared `db_option`, `open_db` and `load_or_exit` helpers and the one
  block that registers every command.
- `imap_reader.py` — read-only IMAP client built on the **standard-library `imaplib`** (no
  third-party IMAP dependency). Opens folders with `select(folder, readonly=True)` — which
  issues `EXAMINE` (not a writable `SELECT`) on the wire — and fetches with `BODY.PEEK[]`, so
  the server never sees mutation verbs; no mail is marked read or moved. Note: `imaplib` has
  no `examine()` method; read-only access is `select(..., readonly=True)`.
- `responses.py` — reply matching and the CHECK orchestration. Matches incoming mail first
  by the `Message-ID` stored in `contact_log.sent_message_id`, then falls back to
  sender-address lookup. INTERNALDATE is gated against `contacted_at` so only post-send
  messages are considered. Writes matches to the `responses` table and updates
  `contact_log.response_status`; idempotent across re-runs.
- `analysis.py` — OpenRouter structured extraction into a Pydantic `ResponseAnalysis` model.
  Uses strict `json_schema` response format. Routed via ZDR with `data_collection: deny`
  for privacy; never sends PII to a training pipeline. `openai` is imported only when
  `analyze` builds its client.
- `ui.py` — the single presentation layer (built on **rich**). Owns one themed `console`
  (stdout) + `err_console` (stderr) constructed with no `file=` so rich reads the streams
  lazily (correct capture under Click's `CliRunner`, plain output when piped). Defines the
  semantic `Theme` (colour = meaning: green good / red failure / yellow pending) and every
  shared renderer: `render_status` (pipeline funnel — counts, proportional bars and step
  conversion — plus a ranked breakdown of analyzed reply outcomes),
  `render_contact_log` / `render_providers`
  / `render_responses` (tables; `--detail` switches responses to per-reply Panels via
  `_response_panel`/`_facts`), `print_error` (red Panel), `kv_panel` (the shared label and value panel), and the `make_progress` /
  `make_send_progress` factories. CLI commands and `runner.py` import `ui` and never touch
  raw `click.echo`/`print` for user-facing output. Dynamic data is wrapped in `rich.text.Text`
  so a stray `[` in a name/email can't be parsed as markup. `runner._run_live` drives a
  determinate send Progress bar; `check`/`scrape` use an indeterminate `console.status`
  spinner; `analyze` uses a determinate Progress over pending rows.

DB tables in `data/outreach.db`:
- `providers` — keyed by `provider_uid` (SHA-1 of normalised name + address, stable across
  sources and re-scrapes). Columns include `source`, `sources_json` (all per-source raw
  records), `praxis_id` (116117 only), and full `raw_json`. Upsert-only; never deletes.
- `contact_log` — keyed by lower-cased email. `sent_message_id` stores the `Message-ID`
  header for reply matching; `response_status` tracks check/analyze progress.
- `responses` — one row per matched reply, keyed by `reply_message_id`; carries body and
  all LLM-analysis fields.
- `availability` — normalised weekly slots (`kind` telephone/consultation/appointment_only,
  `weekday` 0–6, `start`/`end` HH:MM, `source`); parsed from 116117 `tsz` (typ 07 =
  telephone), KVS weekday text blocks, and email replies by `therapy/availability.py`;
  populated on ingest and via a one-time backfill; queried (telephone-only) by `callable`.
- `ets_bookings` — one row per completed auto-booking, keyed by `slot_uid`. Its presence
  permanently disarms `autobook` (the single-use code is spent).

### Phone contact tracking
Phone outreach is tracked in an append-only `contact_attempts` table (`channel='phone'`,
outcomes from `PHONE_OUTCOMES`), separate from the email-keyed `contact_log`. This lets
email and phone tracking coexist without interfering.

- `log-call <search> --outcome <o>` — records a call outcome, disambiguating by
  name/phone when the search term matches multiple providers.
- `call-list [--uncontacted] [--reachable-now]` — phone worklist sorted uncontacted-first;
  `--reachable-now` filters to providers whose telephone window is open at the current
  Europe/Berlin time.
- `calls [--outcome] [--limit]` — recent logged attempts.
- `status` shows a unified email + phone funnel that covers both channels.

### JSON output (`therapy/jsonout.py`)
The read/inspect commands accept `--json` to emit one machine-readable JSON document to
stdout instead of the rich rendering (for scripting/pipelines). `jsonout.py` owns `emit()`,
row/Provider serializers, and the reusable `json_option` Click decorator; each command
builds a plain dict/list and branches (`--json` → `emit`, else → `ui.render_*`), so the
renderers stay untouched. Available on: `status`, `providers`, `log`, `responses`,
`callable`, `call-list`, `calls`, `termine`, `autobook`.

### Conventions
- All user-facing (human) output goes through `therapy/ui.py` (rich) — tables for tabular
  data, Panels for a single detailed record, Progress/Status for long-running work. Don't add
  bare `print`/`click.echo` for display; reference Theme style names, not raw colours.
  Machine-readable output goes through `therapy/jsonout.py` (`--json`).
- Modules use `from __future__ import annotations` and modern type hints (`X | None`).
  `requires-python` is `>=3.11`; avoid 3.12+-only APIs (e.g. use `conn.isolation_level`, not
  `conn.autocommit`, for manual sqlite transactions).
- Network TLS is always verified: SMTP STARTTLS and IMAP4_SSL are built with
  `ssl.create_default_context()` (the stdlib defaults do **not** verify). IMAP SEARCH dates
  use the explicit English-month formatter in `imap_reader.imap_date`, never locale-dependent
  `strftime("%b")`.
- The DB (`data/outreach.db`) and `.env` are gitignored — never commit them.
- This is real outreach to real people. Default to `--dry-run` / `--test-email` when
  verifying changes; only do a live run when the user explicitly asks.
