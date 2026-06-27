# Noridoc: therapy (repository root)

Path: @/

### Overview

Personal tooling for the repo owner to find a psychotherapy placement and navigate the German
statutory healthcare system (TK insurance) through data mining and automation. The repository
is a six-stage pipeline: the 116117 therapist-search API is crawled, the resulting JSON is
ingested into SQLite, personalised German outreach emails are sent, incoming replies are
detected via a read-only IMAP scan, replies are structured by an LLM, and the resulting
analyses are inspected through a rich terminal dashboard. Python 3.14, managed by
[uv](https://github.com/astral-sh/uv).

### How it fits into the larger codebase

Stages are decoupled by two files (`data/search_results.json` and `data/outreach.db`) and
the pipeline flows in one direction — nothing in a later stage feeds back into an earlier one:

```
116117 /api/data (live)
       │
       │  scrape (@/therapy/cli/scrape.py + @/therapy/scrape.py)
       ▼
data/search_results.json
       │
       │  ingest + send (@/therapy/ingest.py, store.py, runner.py, mailer.py)
       ▼
data/outreach.db  (providers · contact_log · responses)
       │
       │  check  — read-only IMAP scan (@/therapy/imap_reader.py, responses.py)
       │  analyze — LLM extraction     (@/therapy/analysis.py)
       │  responses / status           (@/therapy/ui.py)
       ▼
      terminal dashboard
```

- **Crawl** (`therapy scrape`): tiles the target area as an adaptive quadtree to defeat the
  API's 120-result cap, dedupes across tiles, and writes `data/search_results.json`. See
  `@/docs/116117-api.md` for the reverse-engineering findings.
- **Ingest + send** (`therapy ingest` / `therapy send`): reads `data/search_results.json`,
  upserts providers into SQLite, selects those with an email address, renders a German
  salutation, and sends over STARTTLS SMTP. The contact log (keyed by email) makes the run
  idempotent and resumable.
- **Check** (`therapy check`): a read-only IMAP scan that matches incoming mail against
  `contact_log.sent_message_id` (primary) or sender address (fallback), gated by
  `INTERNALDATE` against `contacted_at`. Writes matched replies to the `responses` table and
  updates `contact_log.response_status`. Idempotent across re-runs.
- **Analyze** (`therapy analyze`): sends each unanalyzed reply body to OpenRouter for
  structured LLM extraction into a `ResponseAnalysis` model. Routed via ZDR with
  `data_collection: deny` so no PII enters a training pipeline.
- **View** (`therapy responses` / `therapy status`): rich terminal tables, per-reply panels,
  and the pipeline funnel dashboard.

The domain rationale (TK insurance, the 2-year *Frist*, *Kostenerstattung* under §13 SGB V,
the role of 116117/TSS and the psychotherapeutische Sprechstunde) is in
`research/vorgehen-plan-claude.md`.

### Core Implementation

- **`data/search_results.json`** is the handoff between crawl and ingest. `therapy scrape`
  backs up any existing copy before overwriting; `therapy/ingest.load_providers` consumes it
  unchanged.
- **`data/outreach.db`** holds three tables: `providers` (upsert-only snapshot of the latest
  scrape, keyed by `praxis_id`), `contact_log` (keyed by lower-cased email — the only
  identifier stable across re-scrapes), and `responses` (one row per matched reply, keyed by
  `reply_message_id`). The email key on `contact_log` is what prevents double-contacting anyone.
- Configuration lives in three separate frozen dataclasses in `@/therapy/config.py`:
  `Config` (SMTP + paths, loaded by `load_config()`), `ImapConfig` (IMAP credentials, loaded
  by `load_imap_config()`), and `AnalysisConfig` (OpenRouter, loaded by
  `load_analysis_config()`). Every field is required; missing vars raise `ValueError`.
- All user-facing output goes through `@/therapy/ui.py` (rich). CLI commands never call bare
  `print` or `click.echo` for display.

Dependencies: `click`, `python-dotenv`, `openai` (OpenRouter client), `pydantic`, `rich`.
`imaplib`, `smtplib`, and `email` are standard library.

Common commands:

```bash
uv sync                                                  # install/refresh deps from uv.lock
uv run pytest                                            # full test suite (tests/)
uv run therapy --help                                    # list all commands

# Crawl
uv run therapy scrape --dry-run --radius 10              # plan only, no requests
uv run therapy scrape --radius 10                        # full crawl -> data/search_results.json

# Ingest + send
uv run therapy ingest data/page1.json                    # merge JSON page(s) into the DB
uv run therapy send --dry-run                            # preview run, no SMTP, no DB write
uv run therapy send --test-email you@x.de               # one real send to your address
uv run therapy send                                      # guarded live run (preview + y/N prompt)
uv run therapy send --yes                                # live run, no prompt (scripts/cron)

# Reply handling
uv run therapy check --dry-run                           # read-only IMAP scan, print matches
uv run therapy check                                     # store matched replies, update statuses
uv run therapy analyze --dry-run                         # LLM-analyze pending replies, print only
uv run therapy analyze                                   # write structured analysis to the DB
uv run therapy responses --outcome declined              # view/filter analyzed replies
uv run therapy responses --detail                        # full per-reply analysis as panels

# Inspect
uv run therapy status                                    # pipeline funnel dashboard
uv run therapy providers --search müller                 # search the provider catalogue
uv run therapy log --status failed                       # recent contact-log rows
```

### Things to Know

- **`data/` and `research/` are private.** They hold the repo owner's personal medical/legal
  context and the scraped provider data. `.env` and `data/outreach.db` are gitignored and must
  never be committed.
- **This is real outreach to real people.** Default to `--dry-run` or `--test-email` when
  verifying changes; only do a live run when explicitly asked.
- **`therapy check` is read-only at the protocol level.** Folders are opened with
  `select(folder, readonly=True)`, which issues `EXAMINE` (not a writable `SELECT`) on the
  wire, and messages are fetched with `BODY.PEEK[]`. No mail is ever marked read, moved,
  flagged, or deleted. Note: `imaplib` has no `examine()` method; read-only access is always
  via `select(..., readonly=True)`.
- **`therapy analyze` is ZDR-routed.** The `analyze()` call passes
  `{"provider": {"zdr": True, "data_collection": "deny"}}` so reply content never enters a
  training pipeline.
- **`id` in 116117 records is positional, not stable.** It renumbers whenever the result set
  changes. The contact log and dedupe key both use email / name+address instead.
- **Conventions.** Python modules use `from __future__ import annotations` and modern `X | None`
  type hints. All user-facing output goes through `@/therapy/ui.py` (semantic Theme style
  names, never raw colours). All code runs through `uv run` so the project venv resolves
  correctly.

Created and maintained by Nori.
