# therapy

[![CI](https://github.com/maxboettinger/therapy/actions/workflows/ci.yml/badge.svg)](https://github.com/maxboettinger/therapy/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)

A personal CLI for finding a psychotherapy placement in the German healthcare system,
built around one data-mining-and-outreach pipeline:

> **scrape → ingest → send → check → analyze**
>
> Crawl the 116117 therapist search, store providers in SQLite, email those with a
> known address, then scan your mailbox (read-only) for replies and have an LLM
> classify each one.

Alongside the outreach pipeline there is a second, independent capability — an
**appointment poller** (`therapy termine`) for the KBV *eTerminservice*: given a
**Vermittlungscode** issued by a doctor, it checks for bookable psychotherapy
appointments and pings you on **Telegram** the moment one appears — or, with
`therapy autobook`, books the first free slot for you autonomously. It is cron-friendly
and shares the same SQLite DB. See [Appointment poller](#appointment-poller-eterminservice)
and [Auto-booking](#auto-booking-therapy-autobook).

> ⚠️ The data in `data/` and `research/` is private to the repo owner and is **not**
> included in this repository. This README covers setup and the tooling only.

## Disclaimer

This is a **personal, educational project**, not affiliated with, endorsed by, or connected
to 116117, the KBV, KV Sachsen, eTerminservice, or any statutory health insurer. It automates
interactions with third-party services by reverse-engineering their public web endpoints;
those endpoints can change or break at any time, and any embedded credentials or tokens may
be rotated out from under it. Use it **at your own risk** and only for your own personal
placement search: respect each service's rate limits and Terms of Service, keep the polite
delays enabled, and don't use it for bulk or commercial scraping. Nothing here is legal or
medical advice.

## How it works

Each stage hands off to the next through two files — a JSON snapshot and a SQLite DB —
so any stage can be re-run independently and the whole pipeline is resumable.

| Stage | Command | What it does |
| --- | --- | --- |
| **1. Scrape** | `therapy scrape` | Crawls the 116117 search API for an area (defeats its 120-result cap) → `data/search_results.json`. |
| **2. Ingest** | `therapy ingest` | Merges JSON page(s) into the `providers` table in `data/outreach.db`. |
| **3. Send** | `therapy send` | Emails providers that have an address, with a personalised German salutation. Logged so nobody is contacted twice. |
| **4. Check** | `therapy check` | Read-only IMAP scan of your mailbox for replies, matched back to who you contacted. |
| **5. Analyze** | `therapy analyze` | Sends pending replies to an LLM (via OpenRouter) for structured classification (e.g. accepted / declined / waitlist). |

Inspect at any time with `therapy status` (pipeline funnel), `therapy providers`
(catalogue), `therapy log` (contact log), and `therapy responses` (analyzed replies).

## Appointment poller (eTerminservice)

For gesetzlich Versicherte, a doctor can issue a **Vermittlungscode** (optionally with a
*Dringlichkeit* / urgency marker) that entitles you to a TSS-mediated appointment via the
KBV portal [eterminservice.de](https://www.eterminservice.de). Slots appear and vanish
unpredictably and there is a hard booking deadline, so `therapy termine` polls the portal's
JSON API for you:

```bash
uv run therapy termine --dry-run     # check now; print only — no DB write, no Telegram
uv run therapy termine               # check, record new slots, Telegram-alert on new ones
uv run therapy termine --no-notify   # record to the DB but send no Telegram
```

- **How it finds slots.** The portal exposes a clean JSON API (HTTP Basic auth, the code as
  password — no browser needed, unlike the KVS scraper). Each run validates the code,
  searches availability, and reads the booking deadline.
- **You're only pinged on *new* slots.** Found slots are recorded in the `ets_slots` table
  and deduped by a stable identity, so repeated runs stay quiet until something genuinely
  changes. A slot that vanishes and reappears re-alerts; a failed Telegram send is retried on
  the next run (so a transient outage never costs you an alert).
- **Built for cron.** It is single-shot and headless — schedule it (e.g. every few minutes)
  and let Telegram reach your phone. To go from *notify* to *auto-book*, use
  [`therapy autobook`](#auto-booking-therapy-autobook) instead.

### Auto-booking (`therapy autobook`)

`termine` only notifies. `autobook` goes one step further: when a **new** slot appears it
books the **first** one automatically via the `pi` agent (which drives Playwright), then
Telegram-messages the outcome.

```bash
uv run therapy autobook --dry-run   # detect + show the would-be slot; no pi, no DB write (still queries eTerminservice read-only)
uv run therapy autobook             # detect and auto-book a new slot
```

- **Books at most once, ever.** A completed booking is recorded in `ets_bookings`; combined
  with the portal's own `/status`, that permanently disarms the booker so the single-use
  Vermittlungscode is never spent twice.
- **Fails safe.** If pi can't complete the booking (ambiguous form, error, timeout) you get a
  Telegram message with the manual booking URL, so you never silently lose a slot.
- **Patient data** for the form comes from the `PATIENT_*` vars in `.env` (see Configuration).
- **Scheduling** is via cron — see [`automations/README.md`](automations/README.md).

## Requirements

- **Python 3.11 or newer** (see `requires-python` in `pyproject.toml`)
- **[uv](https://docs.astral.sh/uv/)** — manages the venv and dependencies

## Setup

```bash
uv sync          # install/refresh all dependencies into the project venv
uv run pytest    # run the test suite (1 live test is deselected by default)
uv run therapy --help
```

Always run commands through `uv run` so the project venv resolves correctly. You do
**not** need to install anything by hand — `uv sync` pulls everything from
`pyproject.toml`.

## Develop

```bash
uv sync                                                          # install dependencies
uv run pytest                                                    # run the tests
uvx ruff check --isolated --select E9,F therapy tests bench      # lint
uv run therapy --help                                            # list the commands
uv run python bench/bench.py                                     # benchmark: writes bench/latest.json, compares with bench/baseline.json
```

## Configuration

Copy the required variables into a `.env` file (gitignored, never committed). `therapy
send` prints a friendly message naming any missing variable.

| Group | Variables |
| --- | --- |
| Paths | `SEARCH_JSON`, `OUTREACH_DB`, `EMAIL_TEMPLATE` |
| SMTP (sending) | `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `FROM_EMAIL`, `FROM_NAME`, `EMAIL_SUBJECT` |
| Throttle | `DELAY_MIN_SECONDS`, `DELAY_MAX_SECONDS` |
| IMAP (reply check) | `IMAP_HOST`, `IMAP_PORT`, `IMAP_USER`, `IMAP_PASSWORD` |
| LLM analysis | `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` |
| eTerminservice (`termine`) | `ETS_CODE`, `ETS_PLZ`, `ETS_LEISTUNGEN`, `ETS_RADIUS` (optional, default 5) |
| Telegram alerts (`termine`) | `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` |
| Auto-booker (`autobook`) | `PATIENT_FIRST_NAME`, `PATIENT_LAST_NAME`, `PATIENT_BIRTHDATE`, `PATIENT_INSURANCE`, `PATIENT_INSURANCE_NUMBER`, `PATIENT_PHONE`, `PATIENT_EMAIL`, `PATIENT_STREET`, `PATIENT_PLZ`, `PATIENT_CITY`; optional `AUTOBOOK_ENABLED`, `PI_COMMAND`, `PI_TIMEOUT_SECONDS` |

## Quick start

A typical end-to-end run, with safe previews first:

```bash
# 1. Crawl the area and load the results
uv run therapy scrape --radius 10
uv run therapy ingest data/search_results.json
uv run therapy status                       # see what's in the pipeline

# 2. Send outreach — preview, then a real test, then go live
uv run therapy send --dry-run               # preview only: no SMTP, no DB write
uv run therapy send --test-email you@x.de   # one real email, to yourself
uv run therapy send                         # guarded live run (preview + y/N prompt)

# 3. Later, collect and classify replies (both reads are read-only)
uv run therapy check                        # find replies in your mailbox
uv run therapy analyze                      # LLM-classify the new replies
uv run therapy responses --detail          # read what came back
```

> **This is real outreach to real people.** Default to `--dry-run` / `--test-email`
> when verifying changes, and only do a live `send` when you mean it.

## Commands

```bash
# Pipeline
uv run therapy scrape --radius 10            # crawl 116117 -> data/search_results.json
uv run therapy ingest data/page1.json        # merge JSON page(s) into the DB
uv run therapy send --dry-run                # preview, no SMTP, no DB write
uv run therapy send --test-email you@x.de    # one real send to your address
uv run therapy send                          # guarded live run (preview + y/N prompt)
uv run therapy send --yes                    # live run, no prompt (scripts/cron)
uv run therapy check --dry-run               # read-only IMAP scan, print matched replies
uv run therapy check                         # store matched replies, update status
uv run therapy analyze --dry-run             # LLM-analyze pending replies, print only
uv run therapy analyze                       # write structured analysis to the DB
uv run therapy analyze --reanalyze           # re-extract structured availability from past replies
uv run therapy callable                      # who can I phone right now (Europe/Berlin)
uv run therapy callable --day mon --at 14:30 # phone reachability for a specific day/time
uv run therapy call-list                     # phone worklist, uncontacted first
uv run therapy call-list --reachable-now     # only those reachable by phone right now
uv run therapy log-call "behrens" --outcome reached_full --note "voll"  # log a call
uv run therapy calls --outcome reached_appointment        # recent logged calls

# Inspect
uv run therapy status                        # pipeline funnel + reply-outcome breakdown
uv run therapy providers --search müller     # search the catalogue
uv run therapy log --status failed           # recent contact-log rows
uv run therapy responses --outcome declined  # view/filter analyzed replies

# KV-Sachsen (second source — phone-only, no email)
uv run playwright install chromium                             # one-time: browser for the KVS scraper
uv run therapy scrape-kvs --plz 04103 --radius 5              # crawl KV-Sachsen -> data/kvs/kvs_results.json
uv run therapy ingest data/kvs/kvs_results.json               # merge KVS providers into the catalogue

# eTerminservice appointment poller (TSS — needs a Vermittlungscode; see Configuration)
uv run therapy termine --dry-run             # check now; print only, no DB write, no Telegram
uv run therapy termine                       # check, record new slots, Telegram-alert on new ones
uv run therapy termine --no-notify           # record to the DB but send no Telegram
uv run therapy termine --code X --plz 04103 --radius 10   # ad-hoc overrides of the .env values
```

Run any command with `--help` for its full options.

### JSON output

The read/inspect commands accept `--json` to emit a single machine-readable JSON
document to stdout instead of the formatted table — for scripting and pipelines:

```bash
uv run therapy status --json | jq '.counts'
uv run therapy providers --all --json | jq '.[] | {name, email}'
uv run therapy termine --dry-run --json | jq '.open_slots'
```

`--json` is available on `status`, `providers`, `log`, `responses`, `callable`,
`call-list`, `calls`, `termine`, and `autobook`.

## Safety & privacy notes

- **No double-contacting.** The contact log is keyed by email address — the only
  identifier stable across re-scrapes — so re-running `send` never emails anyone twice.
  Runs are idempotent and resumable.
- **Read-only mailbox access.** Reply checking uses Python's built-in `imaplib`, not a
  third-party package — deliberately, so the no-data-loss guarantee is held directly.
  Folders are opened with `select(folder, readonly=True)` (which sends `EXAMINE`, never
  a writable `SELECT`) and messages are fetched with `BODY.PEEK[]`, so **no mail is
  ever marked read, moved, flagged, or deleted.** (Note: `imaplib` has no `examine()`
  method; read-only access is `select(..., readonly=True)`. If you ever swap in a
  higher-level client such as `IMAPClient`, preserve that read-only contract.)
- **LLM privacy.** Reply analysis is routed through OpenRouter with zero-data-retention
  and `data_collection: deny`, so reply contents are never sent to a training pipeline.

## Libraries

Everything is pulled by `uv sync`. The mail stack is all standard library:

| Concern | Library | Source |
| --- | --- | --- |
| IMAP reply checking | `imaplib` | Standard library |
| Email parsing | `email` | Standard library |
| SMTP outreach | `smtplib` | Standard library |
| CLI | `click` | `uv sync` |
| `.env` loading | `python-dotenv` | `uv sync` |
| Terminal UI (tables, panels, progress) | `rich` | `uv sync` |
| LLM reply analysis | `openai` (OpenRouter-compatible) + `pydantic` | `uv sync` |

## License

[MIT](LICENSE) © Max Boettinger
