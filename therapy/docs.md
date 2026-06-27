# Noridoc: therapy

Path: @/therapy

### Overview

The `therapy` package is the entire pipeline for finding a psychotherapy placement: it crawls
the 116117 therapist-search API, ingests results into SQLite, sends personalised German
outreach emails, detects incoming replies via a read-only IMAP scan, extracts structured
analysis from those replies via an LLM, and surfaces everything through a unified rich terminal
UI. All CLI entry points live in `@/therapy/cli/`.

### How it fits into the larger codebase

The package is a terminal leaf — nothing imports back into it. All stages read from or write to
`data/outreach.db` (`@/therapy/store.py`); `data/search_results.json` is the boundary between
the crawl stage and everything downstream. See `@/docs.md` for the top-level pipeline diagram
and domain context.

```
therapy scrape ──► scrape.crawl_area ──► data/search_results.json
  (cli/scrape.py)   (adaptive quadtree,           │
                     defeats 120-cap)             │
                                                  ▼
                             ingest.load_providers → store.upsert_providers
                                                  │
                             store.select_emailable → runner.run ──► SMTP
                                                  │        is_sent? (email-keyed)
                                                  ▼
                                        data/outreach.db (providers · contact_log)
                                                  │
                             imap_reader + responses.py ──► responses table
                                                  │              │
                                          analysis.py ◄──────────┘  (OpenRouter / ZDR)
                                                  │
                                              ui.py ──► terminal dashboard
```

### Core Implementation

Single-responsibility modules, wired by `runner.py` (send stage), `responses.py` (check
stage), and `analysis.py` (analyze stage):

| Module | Responsibility |
|--------|----------------|
| `scrape.py` | Token generation, geometry helpers, `provider_key` dedupe, adaptive `crawl_area` quadtree, polite retrying `SearchClient`, and `finalize()`. |
| `config.py` | Three separate frozen config dataclasses — `Config` (SMTP + paths, `load_config()`), `ImapConfig` (IMAP credentials, `load_imap_config()`), `AnalysisConfig` (OpenRouter, `load_analysis_config()`). Every field required via `_require()`; missing vars raise `ValueError`. |
| `models.py` | Frozen `Provider` + `Provider.from_json()`; `.salutation` built from structured `anrede/titel/name`; `.is_emailable`; `.raw` keeps the full record. |
| `ingest.py` | `load_providers(*json_paths)`: parses `arztPraxisDatas`, merges/dedupes by `praxis_id` (later file wins), sorts, warns on `moreResults`. |
| `store.py` | SQLite layer: `init_db`, `upsert_providers` (never deletes), `select_emailable` / `emailable_providers`, email-keyed `is_sent` / `record` / `normalize_email`, plus the full `responses` read/write API (`record_response`, `store_analysis`, `search_responses`, `count_outcomes`, etc.). |
| `template.py` | `load_template()` and `render()` — pure `{anrede}` substitution. |
| `mailer.py` | `connect()` (STARTTLS login), `build_message()`, `send_with_retry()`. |
| `runner.py` | Orchestration, mode branching, randomised throttle between sends, `RunResult` tally. |
| `imap_reader.py` | Read-only IMAP client (`ImapReader`). Connects over SSL, iterates non-Sent/Drafts folders, fetches with `BODY.PEEK[]`. Parses `FetchedMessage` structs (folder, message-id, in-reply-to, references, from, subject, internaldate, body text) from raw MIME. |
| `responses.py` | CHECK orchestration: matches `FetchedMessage` objects against the contact log (primary: `sent_message_id`; fallback: sender address), gates on INTERNALDATE vs `contacted_at`, calls `store.record_response`, and updates `contact_log.response_status`. Idempotent. |
| `analysis.py` | LLM extraction: builds an `OpenAI` client pointed at OpenRouter, sends reply body with a strict `json_schema` response format, validates into the `ResponseAnalysis` Pydantic model, calls `store.store_analysis`. ZDR-routed (`data_collection: deny`). |
| `ui.py` | Single presentation layer (rich). One themed `console` (stdout) + `err_console` (stderr). Defines the semantic `Theme` and every shared renderer: `render_status` (pipeline funnel + outcome breakdown), `render_contact_log`, `render_providers`, `render_responses` (table or `--detail` panels), `print_error`, and the `make_progress` / `make_send_progress` factories. |
| `migrate.py` | One-shot `migrate_contact_log()`: re-keys a legacy `contact_log.db` onto email and copies it in (read-only source, `INSERT OR IGNORE`). |

**DB tables in `data/outreach.db`:**
- `providers` — upsert-only snapshot of the latest scrape, keyed by `praxis_id`. Re-ingesting refreshes fields and `last_seen_at` while preserving `first_seen_at`; never deletes. Nested `fg`/`psy`/`tsz` arrays and full `raw_json` retained.
- `contact_log` — keyed by lower-cased email. Columns: `status`, `error_msg`, `sent_message_id` (the `Message-ID` header of the outbound email, used for reply matching), `response_status` (`unchecked` / `response_found` / `none_found`), `contacted_at`.
- `responses` — one row per matched reply, keyed by `reply_message_id`. Carries the raw body plus all analysis fields written by `store_analysis` (`outcome`, `accepting_new_patients`, `summary`, `relevant_excerpt`, etc.).

### Things to Know

- **`imap_reader.py` is read-only at the protocol level.** `select(folder, readonly=True)` issues `EXAMINE` (not a writable `SELECT`) on the wire; `BODY.PEEK[]` fetches without setting the `\Seen` flag. No STORE, APPEND, COPY, MOVE, DELETE, or EXPUNGE verb is ever sent. Note: `imaplib` has no `examine()` method — read-only access is always `select(..., readonly=True)`.
- **`analysis.py` uses ZDR routing.** Every OpenRouter call passes `{"provider": {"zdr": True, "data_collection": "deny"}}` so reply body text never enters a training pipeline.
- **The contact log is keyed by email, not `praxis_id`.** The 116117 `id` is positional and renumbers whenever the result set changes. Email is the only identifier stable across re-scrapes. `record()` / `is_sent()` normalize via `normalize_email()` (trim + lower-case) to match the shared-inbox dedup in `select_emailable`.
- **Idempotency / resumability.** `is_sent()` counts only `status='sent'`, so a previously `failed` provider is retried. `record()` uses `ON CONFLICT DO UPDATE` with `COALESCE` so a later `sent` upserts over an earlier `failed` without clobbering an already-stored `sent_message_id`. `record_response` uses `INSERT OR IGNORE` keyed by `reply_message_id`.
- **`send_with_retry` returns the connection.** On a dropped connection (`SMTPServerDisconnected`, `ConnectionError`, `TimeoutError`) it reconnects once and returns the possibly-new `smtplib.SMTP`; callers must reassign. Application errors like `SMTPRecipientsRefused` (`smtplib.SMTPException` → `OSError`) are deliberately not caught and propagate as `failed`.
- **`Provider.salutation` is strict.** It raises `ValueError` if `anrede` is neither `Frau` nor `Herr`; the runner catches this per-provider and records it as a failure rather than aborting the batch.
- **UI convention.** All commands import `ui` and reference semantic Theme style names (`status.sent`, `error`, `warning`, etc.) — never raw colours. Dynamic data (emails, names) is wrapped in `rich.text.Text` to prevent `[` from being parsed as markup. The two console objects (`console` / `err_console`) are constructed without `file=` so rich reads `sys.stdout`/`sys.stderr` lazily, enabling correct capture under Click's `CliRunner`.
- **Only normal email runs write to the DB.** `--dry-run` and `--test-email` work in memory and never touch the DB.
- **Exit code.** `RunResult.failed > 0` makes the CLI exit non-zero. `KeyboardInterrupt` mid-run is caught so SMTP and DB close cleanly, preserving recorded progress.

Created and maintained by Nori.
