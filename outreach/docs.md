# Noridoc: outreach

Path: @/outreach

### Overview

The `outreach` package sends personalised German outreach emails to psychotherapy practices ("Praxen") in order to find a placement. It reads a CSV of providers, renders a per-recipient German salutation into a fixed message body, sends each email over STARTTLS SMTP, and logs the outcome to a SQLite database so that a run can be stopped and resumed without re-contacting anyone.

### How it fits into the larger codebase

This package is the send-side of a two-stage pipeline. Upstream, `notebooks/01_parse_arztsuche.ipynb` parses a 116117.de arztsuche search page into `data/providers.csv`. The `outreach` package consumes that CSV — keyed by `praxis_id` — and produces side effects: real email to real people and rows in the `contact_log` SQLite database. The only public entry point is `/Users/max/github/therapy/send_outreach.py`, a CLI that loads `Config` and calls `outreach.runner.run`. Nothing in the codebase imports back into `outreach`; it is a terminal leaf consumed solely by the CLI.

```
data/providers.csv ──► outreach.runner.run ──► SMTP (real email)
   (from notebook)            │
                             config       └──► data/contact_log.db (SQLite)
                          (.env vars)
```

### Core Implementation

The package is split into single-responsibility modules wired together by `runner.run`:

| Module | Responsibility |
|--------|----------------|
| `config.py` | Frozen `Config` dataclass; `load_config()` reads every field from `.env` via `_require()`, which raises `ValueError` on any missing/empty variable. |
| `template.py` | `parse_salutation()` builds the German salutation; `render()` substitutes it into the template via `{anrede}` replacement. |
| `db.py` | SQLite `contact_log` table keyed by `praxis_id`; `is_sent()`, `record()`, `init_db()`. |
| `mailer.py` | `connect()` (STARTTLS login), `build_message()`, `send_with_retry()`. |
| `runner.py` | Orchestration, mode branching, sleeps, and the `RunResult` tally. |

`runner.run` loads the template and providers (`load_providers` filters to rows with a non-empty `email`, then sorts ascending by `praxis_id`), optionally truncates to `limit`, then branches on mode:

- **dry-run**: prints each recipient and its computed `Anrede`, counts them as `sent`, and touches neither SMTP nor the DB.
- **test-email**: renders the *first* provider's body but sends it to the override address, opening and quitting one SMTP connection; no DB write.
- **normal**: opens the DB and one SMTP connection, iterates providers, skips any already recorded as `sent`, sends the rest, and records `sent`/`failed` per provider.

State lives entirely in `data/contact_log.db`. Idempotency comes from `is_sent()`, which queries only `status='sent'` — so a provider that previously `failed` is naturally retried on the next run. `record()` uses `INSERT OR REPLACE`, so a later `sent` upserts over an earlier `failed` row for the same `praxis_id`.

### Things to Know

- **`send_with_retry` returns the connection.** On a dropped connection it reconnects once and returns the possibly-new `smtplib.SMTP` object. Callers must reassign (`smtp = send_with_retry(...)`); `runner.run` does this on every send. The reconnect triggers on `SMTPServerDisconnected`, `ConnectionError` (broken pipe / reset), and `TimeoutError` (idle socket timeout). Because `smtplib.SMTPException` subclasses `OSError`, bare `OSError` is deliberately *not* caught — application-level SMTP errors (e.g. `SMTPRecipientsRefused`) propagate to the caller, where the normal run records them as `failed`.
- **`parse_salutation` is strict.** It expects `[Frau|Herr] [Dr.] First Last` and raises `ValueError` if the first token is neither `Frau` nor `Herr`. It derives the adjective ending (`geehrte`/`geehrter`) from the gender token, includes `Dr.` only when present, and uses the *last* token as the surname. A name it cannot parse aborts that provider's send.
- **Sleeps happen between sends, not after the last.** The randomised `random.uniform(delay_min, delay_max)` pause is skipped for the final provider; a delay of `0` is also skipped.
- **Only normal runs write to the DB.** Both `--dry-run` and `--test-email` are non-persisting by design, which keeps verification safe. Because this sends real email to real recipients, verification should default to `--dry-run` or `--test-email`.
- **CSV is read with `utf-8-sig`** to tolerate a BOM from the upstream export; the template is read as plain `utf-8`. The message body is set as `text/plain; charset=utf-8`, and each message gets a unique `Message-ID` derived from the `from_email` domain.
- **Failure semantics propagate to exit code.** `RunResult.failed > 0` causes the CLI to exit non-zero. A `KeyboardInterrupt` mid-run is caught so the SMTP connection and DB are closed cleanly in the `finally` block, preserving everything recorded so far for a later resume.

Created and maintained by Nori.
