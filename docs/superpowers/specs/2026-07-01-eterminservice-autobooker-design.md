# eTerminservice auto-booker — design

> Extends the `therapy termine` appointment poller (see
> `2026-06-30-eterminservice-appointment-check-design.md`) from *notify-only* to
> *notify-and-auto-book*. The poller's `ets_slots` table was explicitly designed as the
> substrate for this booker; this spec builds on it without reworking it.

## Goal

When a bookable psychotherapy slot appears for the owner's held **Vermittlungscode**, book
it **fully autonomously** — no human in the loop — before the slot vanishes or the booking
deadline passes. Cron drives a check every 30 minutes; when a *new* slot is detected the
system books the **first** one it finds (no time/distance filter — the code is
urgency-flagged, so "any slot ASAP" is the intent) and notifies the owner of the outcome on
Telegram.

The booking itself is performed by the owner's **`pi`** agent (a CLI coding assistant),
which authors and runs a **Playwright** script on the fly against the eTerminservice booking
page. The eTerminservice **booking API endpoint is not reverse-engineered** (the existing
spec covers only the read-only `GET /login|/search|/status` calls), so browser automation is
the booking mechanism. Booking is isolated behind one interface so a future deterministic
`client.book()` (if the POST endpoint is ever captured) can replace pi without touching the
rest.

## Decisions (locked during brainstorming)

- **Autonomy:** fully autonomous — pi books with zero human input.
- **Slot filter:** none — book the first open slot found.
- **Booking mechanism:** `pi -p` writes/runs Playwright on the fly (Approach A).
- **Code shape:** logic lives in a tested `therapy autobook` CLI command; `automations/`
  holds only the cron wrapper, the pi prompt template, and logs.
- **Patient data:** full set stored in `.env` (see §5).

## Non-goals

- Reverse-engineering the booking POST API (deferred; interface left open for it).
- Slot filtering / preference ranking (deliberately "first slot, no filter").
- Multiple codes / multiple bookings — one code books exactly one appointment.

## Architecture overview

```
cron (*/30)                                                    Europe/Berlin
   │
   ▼
automations/autobook.sh          kill-switch check + flock + logging
   │  (uv run therapy autobook)
   ▼
therapy/cli/autobook.py          CLI surface (--dry-run, overrides)
   │
   ▼
therapy/autobook.py  run_autobook(...)
   ├─ ets.check.run_check(notify=False)     detect + record open/new slots (reused)
   ├─ already-booked guard                  parse GET /status + ets_bookings table
   ├─ pick first new open slot
   ├─ render automations/book_prompt.md     with slot + booking_url + PatientConfig
   ├─ pi_runner(prompt) ──► pi -p           pi writes+runs Playwright; writes result JSON
   ├─ store.record_ets_booking(...)         durable "booked once" record  → self-disarm
   └─ notifier(telegram_cfg, message)       ✅ booked / ❌ failed (book manually: url)
```

Every external effect (`pi_runner`, `notifier`, the ETS `client`) is an injectable
parameter, mirroring the existing `run_check` test style, so `run_autobook` is fully
unit-testable with no subprocess, no browser, and no network.

## Components

### `therapy/config.py` — `PatientConfig`

New frozen dataclass + `load_patient_config()`, following the existing `_require()` pattern
(raises `ValueError` on a missing/empty var, surfaced by the CLI as a friendly message).

Fields (all required unless noted), loaded from `.env`:

| Env var | Meaning |
| --- | --- |
| `PATIENT_FIRST_NAME` | Vorname |
| `PATIENT_LAST_NAME` | Nachname |
| `PATIENT_BIRTHDATE` | Geburtsdatum (`DD.MM.YYYY`) |
| `PATIENT_INSURANCE` | Krankenkasse (name) |
| `PATIENT_INSURANCE_NUMBER` | Versichertennummer / KVNR |
| `PATIENT_PHONE` | Telefon |
| `PATIENT_EMAIL` | E-Mail |
| `PATIENT_STREET` | Straße + Hausnummer |
| `PATIENT_PLZ` | PLZ |
| `PATIENT_CITY` | Ort |

Optional automation vars: `AUTOBOOK_ENABLED` (default `true`), `PI_COMMAND` (default `pi`),
`PI_TIMEOUT_SECONDS` (default `600`).

`.env` is already gitignored; `.env.example` is updated with the block (placeholder values).

### `therapy/autobook.py` — orchestration

```python
@dataclass(frozen=True)
class PiResult:
    status: str          # "SUCCESS" | "FAILED" | "ABORTED"
    detail: str
    practice: str | None
    slot: str | None
    screenshot: str | None

@dataclass(frozen=True)
class AutobookResult:
    checked: CheckResult          # from run_check
    already_booked: bool
    attempted_slot: Slot | None
    pi_result: PiResult | None
    booked: bool
    notified: bool

PiRunner = Callable[[str], PiResult]     # renders nothing; takes prompt, returns result

def run_autobook(
    ets_cfg, telegram_cfg, patient, conn, *,
    dry_run: bool,
    client=client,
    pi_runner: PiRunner,
    notifier: Notifier,
) -> AutobookResult: ...
```

Algorithm:

1. `check = run_check(ets_cfg, None, conn, dry_run=dry_run, notify=False, client=client)` —
   record + detect open/new slots without sending the generic "new slot" Telegram (autobook
   sends its own lifecycle messages).
2. **Already-booked guard.** `booked = is_already_booked(conn, check.status)` where the helper
   returns `True` if `store` already holds an `ets_bookings` row **or** `check.status` does
   not contain the "noch keine Termine gebucht" phrase. If booked → return early
   (`already_booked=True`, nothing attempted).
3. If `check.new_slots` is empty → return early (nothing to do).
4. Pick `slot = check.new_slots[0]` (first). Build the URL via
   `ets.check.booking_url(ets_cfg)` (existing helper).
5. **dry-run:** render the prompt, do **not** invoke pi, do not write, return with
   `attempted_slot=slot`, `pi_result=None`.
6. Notify "🤖 slot found — attempting auto-booking…".
7. `pi_result = pi_runner(prompt)`.
8. On `SUCCESS`: `store.record_ets_booking(...)`; notify "✅ booked <practice> — <slot>";
   `booked=True`.
9. On `FAILED`/`ABORTED` (or a `PiResult` synthesized from a timeout/crash): notify
   "❌ auto-booking failed (<detail>) — book manually before the deadline: <url>";
   `booked=False`.

`run_autobook` never raises for a booking failure — it converts every failure into a
notification so the owner is always alerted in time to act manually.

### `therapy/pi_agent.py` — the real `PiRunner`

`run_pi(prompt, *, patient, log_dir, cmd, timeout) -> PiResult`:

- Writes the rendered prompt to `log_dir/prompt-<ts>.md`.
- Runs `subprocess.run([cmd, "-p", <prompt>], cwd=<project root>, timeout=…)`, capturing
  stdout/stderr to `log_dir/transcript-<ts>.log`.
- Reads the agreed result file `log_dir/result-<ts>.json` (path passed to pi in the prompt);
  falls back to parsing a `BOOKING_RESULT: <STATUS> …` stdout marker if the file is absent.
- On `TimeoutExpired`, missing `pi` binary, or unreadable/absent result → returns
  `PiResult("FAILED", detail=<reason>, …)` (never raises).

This module is the only place that shells out; it is injected into `run_autobook` as
`pi_runner`, so tests never spawn pi.

### `therapy/cli/autobook.py` — command `autobook`

```
uv run therapy autobook             # detect, and auto-book a new slot via pi
uv run therapy autobook --dry-run   # detect + render prompt, print only; no pi, no DB write
uv run therapy autobook --code X --plz 04103 --radius 10   # ad-hoc ETS overrides
```

- Loads `EtsConfig`, `TelegramConfig`, `PatientConfig` (friendly error on any missing var).
- Honors `AUTOBOOK_ENABLED=false` by exiting early with a notice.
- Builds the real `pi_runner` (via `pi_agent.run_pi`) and passes `send_telegram` as notifier.
- Renders the result through a new `ui.render_autobook(result, dry_run=...)` (rich panel:
  slot attempted, pi status, booked?, notified?), consistent with `render_termine`.
- Registered in `therapy/cli/__init__.py` alongside `termine`.

`termine` is unchanged and remains available for notify-only use.

### `therapy/store.py` — booking record

- `ets_bookings` table: `slot_uid` (PK), `booked_at`, `praxis_name`, `slot_datetime`,
  `detail`, `screenshot_path`, `raw_json`. Append-only; a single row means "the code has
  been spent."
- `record_ets_booking(conn, *, slot_uid, praxis_name, slot_datetime, detail, screenshot_path,
  raw_json)`.
- `has_ets_booking(conn) -> bool` — any row present.
- `is_already_booked(conn, status_text) -> bool` — `has_ets_booking(conn)` OR
  `status_text` lacks the "noch keine Termine gebucht" phrase (belt-and-suspenders: our
  record **and** the portal's own status).

### `automations/` — cron surface

- **`autobook.sh`** — cron entrypoint. `set -euo pipefail`; `cd` to project root; exit early
  if `automations/.disabled` exists; acquire an exclusive `flock` on `automations/.lock`
  (skip the run if already held — no overlapping bookings); then
  `exec uv run therapy autobook >> automations/logs/autobook-$(date +%F).log 2>&1`.
- **`book_prompt.md`** — the pi prompt template (see §6). Rendered by substituting slot,
  `booking_url`, patient fields, and the result-file path. Editable without code changes.
- **`logs/`** — gitignored (per-run logs, pi transcripts, prompts, result JSON, screenshots;
  may contain PII).
- **`README.md`** — the crontab line, how to enable/disable (`.disabled`, `AUTOBOOK_ENABLED`),
  and where to find logs/screenshots.

`automations/logs/` (and `automations/.lock`, `automations/.disabled`) are added to
`.gitignore`.

## The pi prompt (`automations/book_prompt.md`)

Rendered and handed to `pi -p`. It instructs pi to:

- Open `{booking_url}` with Playwright (using the project's installed Playwright via `uv run`;
  run headless).
- Select the **first available appointment** and proceed through the booking flow.
- Fill the form from the provided patient data: `{first_name} {last_name}`, `{birthdate}`,
  Krankenkasse `{insurance}`, Versichertennummer `{insurance_number}`, `{phone}`, `{email}`,
  `{street} {plz} {city}`.
- **Confirm the booking.**
- Save a confirmation **screenshot** to `{screenshot_path}`.
- Write a result file to `{result_path}` as JSON:
  `{"status": "...", "detail": "...", "practice": "...", "slot": "...", "screenshot": "..."}`
  and also print `BOOKING_RESULT: <STATUS>` as the last line.

Hard rules embedded in the prompt (autonomy is over *slot choice only*):

- If the form requires data not provided, or anything is ambiguous, **do not guess** — write
  `status: "ABORTED"` with the reason and stop **without** confirming.
- Never book more than one appointment.
- On any error, write `status: "FAILED"` with the reason.

## Data flow / safety invariants

- **Books at most once, ever.** The `is_already_booked` guard (local record OR portal status)
  runs before pi is ever invoked; a `SUCCESS` writes `ets_bookings`, which permanently
  disarms subsequent runs.
- **No overlap.** `flock` ensures only one autobook runs at a time even if a booking run
  exceeds 30 minutes.
- **No silent loss.** Every failure path (pi failure, abort, timeout, missing binary,
  Telegram down) is logged; booking failures are Telegram'd with the manual booking URL so
  the owner can act before the deadline. A `SUCCESS` is recorded in the DB even if the
  subsequent Telegram send fails (the portal `/status` will also reflect it next run).
- **PII containment.** Patient data lives only in `.env` (gitignored) and rendered
  prompts/logs under `automations/logs/` (gitignored). Nothing is committed.

## Error handling

| Condition | Behaviour |
| --- | --- |
| Missing patient/ETS/Telegram env var | CLI friendly error (`ui.print_error`), exit 1 |
| `AUTOBOOK_ENABLED=false` or `.disabled` present | Exit early, no action |
| Already booked (record or portal status) | Skip pi, return `already_booked=True` |
| No new slots | No-op |
| Expired code (`/login` 401) | `EtsError` → friendly error, exit 1 (as `termine`) |
| pi binary missing / crash / timeout | `PiResult(FAILED)` → ❌ Telegram + log |
| pi returns ABORTED (ambiguous form) | ❌ Telegram with manual URL + log |
| Telegram send fails after a booking | Booking already recorded; logged; next run sees booked |

## Testing (TDD, per repo convention)

`tests/test_autobook.py` — `run_autobook` with injected `client` (fixture `/search` +
`/status` payloads), `pi_runner`, and `notifier`, against an in-memory SQLite DB:

- already booked (via record) → pi never called, `already_booked=True`.
- already booked (via portal status only) → pi never called.
- no new slots → no-op, pi never called, no notification.
- new slot, pi `SUCCESS` → `record_ets_booking` written, ✅ notification sent, `booked=True`.
- new slot, pi `FAILED`/`ABORTED` → no booking record, ❌ notification with URL.
- `--dry-run` → prompt rendered, pi never called, DB untouched.
- second run after a `SUCCESS` → already-booked guard trips (books at most once).

`tests/test_pi_agent.py` — `run_pi` with a fake `pi` executable (temp script) or monkeypatched
`subprocess.run`: parses the result file; falls back to the stdout marker; returns
`FAILED` on timeout / missing binary / unreadable result. No real pi spawned.

`tests/test_config.py` — `load_patient_config()` returns a populated `PatientConfig`; raises
`ValueError` naming the first missing var.

CLI test (`CliRunner`) for `autobook --dry-run` asserting no pi invocation and no DB write.

## Docs to update

- `README.md` — new "Auto-booking" subsection under the appointment poller.
- `automations/README.md` — crontab line, enable/disable, logs/screenshots location.
- `CLAUDE.md` — `autobook.py` / `pi_agent.py` module notes, the `ets_bookings` table, the
  `automations/` folder, and the new `.env` block.
- `.env.example` — the `PATIENT_*` + `AUTOBOOK_*`/`PI_*` block.
- `.gitignore` — `automations/logs/`, `automations/.lock`, `automations/.disabled`.
```
