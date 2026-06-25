# Noridoc: therapy (repository root)

Path: @/

### Overview

Personal tooling for the repo owner to find a psychotherapy placement and navigate the German
statutory healthcare system (TK insurance) through data mining and automation. The repository
is a three-stage pipeline: the 116117 therapist-search API is crawled to defeat its 120-result
cap, the resulting JSON is ingested into SQLite, and personalised German outreach emails are
sent to providers with a known email address. Python 3.14, managed by
[uv](https://github.com/astral-sh/uv).

### How it fits into the larger codebase

The three stages are decoupled by two files: `data/search_results.json` (crawl → ingest
boundary) and `data/outreach.db` (ingest → email boundary):

```
116117 /api/data (live)                data/search_results.json        personalised emails
       │                                          │                             ▲
       │  Stage 0: crawl                          │  Stage 1: ingest            │
       │  @/outreach/scrape.py                    ▼  + email                    │
       └──► scrape_all.py  ──────────►  outreach/ingest + store  ──► send_outreach.py
                                                  │                      @/outreach
                                                  ▼
                                           data/outreach.db
                                     (providers + contact_log)
```

- **Stage 0 — crawl** (`@/scrape_all.py` + `@/outreach/scrape.py`): tiles the target area
  as an adaptive quadtree to defeat the API's 120-result cap, dedupes across tiles, and writes
  a `search_results.json`-compatible file. See `@/docs/116117-api.md` for the full
  reverse-engineering findings (endpoint, auth, `req-val` token algorithm, response schema, and
  cap-bypass strategy).
- **Stage 1 — ingest + email** (`@/send_outreach.py` + `@/outreach`): reads
  `data/search_results.json`, upserts providers into SQLite, selects those with an email
  address, renders a German salutation, and sends over STARTTLS SMTP. The contact log (keyed
  by email) makes the run idempotent and resumable. See `@/outreach/docs.md` for module
  internals.

The domain rationale (TK insurance, the 2-year *Frist*, *Kostenerstattung* under §13 SGB V,
the role of 116117/TSS and the psychotherapeutische Sprechstunde) is documented in
`research/vorgehen-plan-claude.md`.

### Core Implementation

- **`data/search_results.json`** is the handoff file between the two stages. `scrape_all.py`
  backs up any existing copy before overwriting. `outreach/ingest.load_providers` consumes it
  unchanged regardless of whether it came from the crawler or a manual download.
- **`data/outreach.db`** holds two tables: `providers` (upsert-only snapshot of the latest
  scrape, keyed by `praxis_id`) and `contact_log` (keyed by lower-cased email — the only
  identifier stable across re-scrapes). The email key is what prevents double-contacting anyone.
- Configuration is centralised in a frozen `Config` dataclass loaded from `.env`
  (`@/outreach/config.py`); every key is mandatory and a missing one raises `ValueError`.

Common commands:

```bash
uv sync                                                  # install/refresh deps from uv.lock
uv run pytest                                            # full test suite (tests/)

# Stage 0 — crawl
uv run python scrape_all.py --dry-run                    # plan only, no requests
uv run python scrape_all.py                              # full crawl -> data/search_results.json

# Stage 1 — email
uv run python send_outreach.py --dry-run                 # preview run, no SMTP, no DB write
uv run python send_outreach.py --test-email you@x.de    # one real send to your address
uv run python send_outreach.py                           # full run
```

### Things to Know

- **`data/` and `research/` are private.** They hold the repo owner's personal medical/legal
  context and the scraped provider data. `.env` and `data/outreach.db` are gitignored and must
  never be committed.
- **This is real outreach to real people.** Default to `--dry-run` or `--test-email` when
  verifying changes; only do a live run when explicitly asked. The crawler also throttles with a
  randomised delay between HTTP requests to stay polite.
- **`id` in 116117 records is positional, not stable.** It renumbers whenever the result set
  changes. The contact log and dedupe key both use email / name+address instead.
- **Conventions.** Python modules use `from __future__ import annotations` and modern `X | None`
  type hints. All code runs through `uv run` so the project venv resolves correctly.

Created and maintained by Nori.
