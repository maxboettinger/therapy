# Noridoc: therapy (repository root)

Path: @/

### Overview

Personal tooling for the repo owner to find a psychotherapy placement and navigate the German statutory healthcare system (TK insurance) through data mining and automation. The repository is a two-stage pipeline: scraped provider listings are parsed into a structured dataset, then personalised German outreach emails are sent to providers that publish an email address. Python 3.14, managed by [uv](https://github.com/astral-sh/uv).

### How it fits into the larger codebase

The two stages are decoupled and joined only by a single data file, `data/providers.csv`:

```
  116117.de saved HTML                providers.csv               personalised emails
  (data/arztsuche_scraped/)           (data/)                     (real providers)
          │                              │   ▲                          ▲
          │  Stage 1: parse              │   │                          │
          ▼  @/notebooks                 ▼   │  Stage 2: outreach       │
  01_parse_arztsuche.ipynb  ──────►  providers.{csv,json,xlsx}  ──►  send_outreach.py + @/outreach
                                                  │                          │
                                          praxis_id (stable key) ────────────┘
                                                  │
                                                  ▼
                                          data/contact_log.db (SQLite contact log)
```

- **Stage 1 — parse** lives in [@/notebooks](notebooks/docs.md). `01_parse_arztsuche.ipynb` parses a saved 116117.de arztsuche HTML page with BeautifulSoup/lxml and emits `providers.csv` / `.json` / `.xlsx` into `data/`. See its noridoc for parsing internals.
- **Stage 2 — outreach** lives in [@/outreach](outreach/docs.md), driven by the [send_outreach.py](send_outreach.py) CLI. It reads `providers.csv`, renders a German email per provider, and sends over STARTTLS SMTP. See its noridoc for module internals.

The domain rationale (TK insurance, the 2-year *Frist*, *Kostenerstattung* under §13 SGB V, the role of 116117/TSS and the psychotherapeutische Sprechstunde) is documented in `research/vorgehen-plan-claude.md`. In short: providers must be contacted directly because the Terminservicestelle does not place therapy spots, and documented outreach attempts also feed the insurance-side process — which is what motivates the automated, logged email campaign.

### Core Implementation

`praxis_id` is the stable primary key that flows through the whole system. In Stage 1 it is the `N` from each `<div id="praxis{N}">` result block; it becomes a column in `providers.csv`; and in Stage 2 it is the SQLite primary key of the `contact_log` table (see [outreach/db.py](outreach/db.py)). The contact log is what makes outreach **idempotent and resumable**: [outreach/runner.py](outreach/runner.py) skips any provider whose `praxis_id` already has a `status='sent'` row, so an interrupted batch can be re-run safely without double-contacting anyone.

Configuration is centralised in a frozen `Config` dataclass loaded from `.env` ([outreach/config.py](outreach/config.py)); every key is mandatory and a missing one raises `ValueError`, surfaced as a friendly message by the CLI. The CLI supports `--dry-run` (simulate, no SMTP, no DB write), `--test-email ADDRESS` (one real send to your own address, no DB write), and `--limit N` (first N providers by `praxis_id` order).

Common commands:

```bash
uv sync                                    # install/refresh deps from uv.lock
uv run pytest                              # full test suite (tests/)
uv run python send_outreach.py --dry-run   # preview run
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb
```

The test suite in [@/tests](tests) covers each outreach module (config, db, mailer, template, runner) and runs via `uv run pytest`.

### Things to Know

- **`data/` and `research/` are private.** They hold the repo owner's personal medical/legal context and the scraped provider data. `.env` and `data/contact_log.db` are gitignored and must never be committed; do not copy private details out of `research/` verbatim.
- **This is real outreach to real people.** When verifying changes, default to `--dry-run` or `--test-email`; only do a live run when explicitly asked. The runner throttles with a randomised `DELAY_MIN/MAX` sleep *between* (not after) messages to avoid hammering the SMTP server.
- **CSV encoding is load-bearing.** Stage 1 writes `utf-8-sig` (Excel/BOM compatibility) and Stage 2 reads with `encoding="utf-8-sig"` — both sides must agree.
- **Conventions.** Python modules use `from __future__ import annotations` and modern `X | None` type hints. All code is run through `uv run` so the project venv resolves correctly.

Created and maintained by Nori.
