# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Purpose

Personal tooling to find a psychotherapy placement and navigate the German healthcare
system through data mining and automation. The data subject is the repo owner; treat the
contents of `data/` and `research/` as private. `research/vorgehen-plan-claude.md` holds the
domain/legal context (TK insurance, 2-year Frist, Kostenerstattung, 116117/TSS) that
motivates the pipeline.

## Commands

Python 3.14, managed by **uv**. Always run code through `uv run` so the project venv and
deps resolve correctly.

```bash
uv sync                                    # install/refresh dependencies from uv.lock
uv run pytest                              # full test suite (tests/)
uv run pytest tests/test_template.py       # single test file
uv run pytest -k salutation                # tests matching an expression

# Data pipeline (run from notebooks/, paths are relative to that dir)
uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb

# Outreach sender (needs .env — copy from .env.example first)
uv run python send_outreach.py --dry-run             # preview, no SMTP, no DB write
uv run python send_outreach.py --test-email you@x.de # one real send to your address
uv run python send_outreach.py --limit 3             # process first 3 providers
uv run python send_outreach.py                       # full run
```

## Architecture

Two stages connected by `data/providers.csv`. The notebook produces it; the outreach package
consumes it.

### Stage 1 — Parse (`notebooks/01_parse_arztsuche.ipynb`)
Parses a saved 116117.de search-results HTML page
(`data/arztsuche_scraped/116117.de - …html`) with BeautifulSoup/lxml into a structured
provider list. Each result is a `<div id="praxis{N}">`; `praxis_id` is that N and becomes the
**stable primary key** used downstream. Exports `providers.{csv,json,xlsx}`. The notebook is
defensive: it discovers all praxis IDs up front and asserts the row count matches, so a
parsing regression fails loudly rather than silently dropping providers. CSV is written
`utf-8-sig` for Excel compatibility — preserve that.

CSV columns: `praxis_id, name, specialty, distance_km, street, postal_code, city, phone,
email, opening_status, opening_hours`.

### Stage 2 — Outreach (`outreach/` + `send_outreach.py`)
Sends personalised German emails to providers that have an email address. Modules, each with
a single responsibility:

- `config.py` — frozen `Config` dataclass loaded from `.env` via `_require()`; missing vars
  raise `ValueError` (surfaced as a friendly message by `send_outreach.py`).
- `template.py` — `parse_salutation()` turns `"Frau Dr. Annett Neugebauer-Kokott"` into
  `"Sehr geehrte Frau Dr. …,"`. Expects names in `[Frau|Herr] [Dr.] First Last` form and
  raises `ValueError` otherwise. `render()` substitutes `{anrede}` in the template.
- `db.py` — SQLite contact log keyed by `praxis_id`. `is_sent()` only counts rows with
  `status='sent'`, which is what makes runs **idempotent / resumable**: re-running skips
  already-sent providers, so an interrupted batch can be safely restarted.
- `mailer.py` — STARTTLS SMTP. `send_with_retry()` reconnects once on a dropped
  connection (`SMTPServerDisconnected`, `ConnectionError`, or `TimeoutError`) and returns the
  (possibly new) connection — callers must reassign `smtp = send_with_retry(...)`. Note
  `smtplib.SMTPException` subclasses `OSError`, so application-level errors like
  `SMTPRecipientsRefused` are deliberately *not* caught here and propagate to be recorded as
  `failed`.
- `runner.py` — orchestrates: loads providers (filters to non-empty email, sorts by
  `praxis_id`), then branches on mode. `--dry-run` and `--test-email` never write to the DB;
  only a normal run records sends and throttles with a randomised `DELAY_MIN/MAX` sleep
  between (not after) messages.

### Conventions
- Modules use `from __future__ import annotations` and modern type hints (`X | None`).
- The contact log DB (`data/contact_log.db`) and `.env` are gitignored — never commit them.
- This is real outreach to real people. Default to `--dry-run` / `--test-email` when
  verifying changes; only do a live run when the user explicitly asks.
