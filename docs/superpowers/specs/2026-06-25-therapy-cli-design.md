# Therapy CLI — Design

_Date: 2026-06-25_

## Goal

Unify the project's three standalone behaviors — scrape (crawl 116117 → JSON),
send (ingest JSON → SQLite → email), and the one-shot legacy DB migrate — into a
single, coherent, modular Click CLI named `therapy`. Add read-only inspection
commands so the pipeline's state is visible without opening the SQLite DB by hand.
Restructure as needed for a tool that is easy to maintain and extend, keeping the
well-tested domain logic behaviorally unchanged.

## Background (current state)

- `scrape_all.py` — argparse script; adaptive quadtree crawl of the 116117
  `/api/data` endpoint, writes a `search_results.json`-compatible file. Hardcoded
  Leipzig centre/radius defaults. No `.env` needed.
- `send_outreach.py` — argparse script; ingests JSON page(s) → upserts SQLite
  `providers` → sends throttled outreach email, recording each send in the
  email-keyed `contact_log`. A bare invocation does a **live** run with no prompt.
- `outreach/migrate.py` — one-shot idempotent import of a legacy `contact_log.db`.
- `outreach/` package — domain logic: `config`, `models`, `ingest`, `store`,
  `mailer`, `template`, `runner`, `scrape`, `migrate`. ~89 passing tests in `tests/`.

Problems this design fixes: the package name `outreach` no longer describes its
contents (it also scrapes); the two scripts duplicate entry-point wiring; there is
no way to inspect pipeline state; a bare `send` is dangerously unguarded.

## Architecture

**Approach A (chosen): rename `outreach/` → `therapy/`, add a thin `therapy/cli/`
layer.** Domain modules keep their logic and tests; the CLI layer only parses
options and delegates. Console script `therapy` (and `python -m therapy`).

```
therapy/
  __init__.py          # __version__
  __main__.py          # enables `python -m therapy`
  cli/
    __init__.py        # click.group() `cli`, global options (--version, -h),
                       # registers subcommands; lazy config helper
    scrape.py          # `therapy scrape`
    ingest.py          # `therapy ingest`
    send.py            # `therapy send`
    inspect.py         # `therapy status`, `therapy log`, `therapy providers`
    migrate.py         # `therapy migrate`
  config.py            # Config dataclass + lazy/layered loading (logic unchanged)
  models.py  store.py  mailer.py  template.py  ingest.py  runner.py
  scrape.py  migrate.py
```

The `cli/*.py` modules contain **no business logic** — every command is a thin
Click wrapper over an existing domain function. The tested core is untouched in
behavior; only import paths change (`outreach.X` → `therapy.X`).

### Rejected alternatives

- **B — keep `outreach/`, add `outreach/cli/`.** Zero import churn, but the
  package name stays misleading and `therapy` importing from `outreach` reads oddly.
- **C — one flat `cli.py`.** A 7-command file gets unwieldy and fights the
  "modular, easy to extend" goal.

## Command surface

A single `therapy` group. `-h`/`--help` on every command; `--version` on the root.
`scrape` needs no `.env`; every other command **lazy-loads** config so a missing
SMTP variable never blocks a scrape or a `status`.

| Command | Purpose | Options |
|---|---|---|
| `therapy scrape` | crawl 116117 → JSON | `--lat`, `--lon`, `--radius`, `--out`, `--delay MIN MAX`, `--dry-run`, `--no-backup` |
| `therapy ingest JSON...` | merge JSON page(s) → DB, no send | positional paths (1+), `--db` |
| `therapy send` | DB → email, guarded | `--dry-run`, `--test-email ADDR`, `--limit N`, `--yes/-y`, `--json PATH...` |
| `therapy status` | counts: providers, emailable, sent, pending, failed | `--db` |
| `therapy log` | recent `contact_log` rows | `--limit N`, `--status sent\|failed` |
| `therapy providers` | list/search providers in DB | `--search TEXT`, `--emailable/--all`, `--limit N` |
| `therapy migrate OLD_DB` | one-shot legacy `contact_log` import | positional path, `--db` |

### `send` safety guard (chosen: confirm + dry-run default)

A bare `therapy send`:
1. Ingests the configured/`--json` page(s) and syncs the catalogue (live path).
2. Prints a summary: `N pending, M already contacted`.
3. Shows the dry-run preview (recipients + salutations).
4. Prompts `Proceed? [y/N]` (Click `confirmation_option`-style gate). Anything but
   yes aborts without sending.

- `--yes`/`-y` skips the prompt (scripts/cron).
- `--dry-run` shows the preview and exits, never sends, never writes the DB.
- `--test-email ADDR` / `--limit N` behave as today (in-memory, no DB for test).

## Configuration

Keep the frozen `Config` dataclass and `.env` (via `python-dotenv`). Loading
becomes **lazy and layered**: a value resolves as **CLI flag > env/`.env` >
built-in default**, expressed through Click `envvar=`/`default=`. Config is loaded
only by the commands that need it (not at import time of the group), so `scrape`
and inspection commands run without SMTP credentials present.

Scrape's currently-hardcoded Leipzig centre/radius become env-overridable defaults
so the tool isn't location-locked:

- New optional env vars: `SCRAPE_LAT`, `SCRAPE_LON`, `SCRAPE_RADIUS_KM`
  (defaults: Leipzig 51.3397 / 12.3731 / 25 if unset).
- SMTP/secrets (`SMTP_*`, `FROM_*`, `EMAIL_SUBJECT`) remain `.env`-only and are
  required **only** by `send`.
- Path vars (`OUTREACH_DB`, `SEARCH_JSON`, `EMAIL_TEMPLATE`) keep their names;
  `--db`/`--json`/`--out` flags override them.

## Cleanups folded in

- Delete `send_outreach.py` and `scrape_all.py` (fully replaced; no shims).
- `pyproject.toml`: add `click`; add `[project.scripts] therapy = "therapy.cli:cli"`.
  Remove now-unused notebook-era deps (`jupyter`, `ipykernel`, `pandas`,
  `openpyxl`, `beautifulsoup4`, `lxml`) — verified unused across `research/` and
  the codebase (only a stray mention in `.recall/history.md`).
- Update `CLAUDE.md` Commands section and `.env.example` for the new entry point
  and the new `SCRAPE_*` vars.

## Testing (TDD)

- Existing domain tests move with their modules; only import paths change
  (`outreach.` → `therapy.`). Suite must stay green throughout.
- New CLI-layer tests via Click's `CliRunner`:
  - Each command's option parsing and delegation (mock the domain function).
  - `send` guard: `--yes` sends, bare prompt `n` aborts, `--dry-run` previews and
    never sends, `--test-email`/`--limit` paths.
  - `status`, `log`, `providers` against a temp SQLite DB with seeded rows.
- Target: full suite green; CLI layer covered.

## Out of scope

- No change to crawler algorithm, dedup keys, contact-log semantics, mailer retry,
  or salutation logic — behavior is preserved, only repackaged.
- No new sending behavior beyond the confirm/dry-run guard.
- No HTTP/scrape caching, no provider editing/CRUD, no export formats.
