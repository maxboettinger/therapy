# eTerminservice Appointment Check (`termine`) — Architecture Design Spec

> A cron-friendly poller for the KBV eTerminservice portal that checks whether any
> appointment has become available for a held **Vermittlungscode**, records found slots in
> the database (deduped), and pings the owner on **Telegram** when a genuinely new slot
> appears. Designed so a future auto-booker can read the same slot table without rework.

## Goal

The owner holds a TSS **Vermittlungscode** with the **Dringlichkeit** (urgency) marker,
which obliges the Terminservicestelle to place him within a short window. Appointments on
`eterminservice.de` appear and vanish unpredictably and there is a hard **booking deadline**
(currently *"Bis zum 06.07.2026 kann noch einer gebucht werden"*). Manually re-checking the
portal does not scale. The owner wants a single command that:

1. checks current availability for his code, headless and unattended;
2. records what it finds so repeated runs only alert on **new** slots; and
3. sends him a **Telegram** message the moment a bookable slot appears, with enough detail
   to act on his phone.

Out of scope (but the architecture must not preclude it): an agent that **books** an
available slot automatically. The slot table designed here is the substrate that future
booker reads.

## Reverse-engineering findings (`www.eterminservice.de`, KBV)

Established live on 2026-06-30 by driving the owner's search URL
(`/terminservice/suche/ZS75-CLYJ-M75F/04103/G601,G381,G380,W983,G383,G382,G607,G385,G384,G387,G386`)
through a browser and capturing network traffic, then confirming each call works with a
plain `curl` (no browser, no cookies, no JS):

- **Clean REST JSON API** under `https://www.eterminservice.de/web/api/v4/`. Unlike KVS
  (stateful JSF), there is no session, no ViewState, no cookie. A single authenticated
  `GET` returns JSON. **No Playwright needed** — stdlib `urllib.request` suffices.
- **Auth: HTTP Basic, empty username, password = the Vermittlungscode.**
  `Authorization: Basic base64(":ZS75-CLYJ-M75F")`. An expired/invalid code is expected to
  yield a 401 (to be confirmed against a real expired code; treated as a typed error either
  way).
- **`GET /login?plz=<plz>`** — validates the code and returns its metadata:
  `{"kv":"98","qualifikationen":["G601",...],"termintypen":["PRAESENZTERMIN"]}`. Used as a
  cheap validity/auth probe before searching, and to surface a clear "code rejected" error.
- **`GET /search?allOf=&someOf=<G-codes csv>&plz=<plz>&daytime=<14-char mask>&radius=<km>`**
  — the availability query. Response shape (captured, **empty** state):
  ```json
  {"freiTextSuche":false,"leistungsfilter":null,"praxen":{},
   "requestInfo":{"bsnr":null,"daytime":"00000000000000","dringlichkeit":null,
     "gesuchteLeistungsmerkmale":["G601",...],
     "gesuchterTagVon":"2026-06-30T...","gesuchterTagBis":"2026-08-04T...","radius":5},
   "slots":{"default":{},"additional":{},"freeToUseForPraxis":{}},
   "terminprofile":{}}
  ```
  - **`praxen`** — dict keyed by practice; empty when nothing is available.
  - **`slots`** — `{default, additional, freeToUseForPraxis}`, each a dict; all empty here.
  - **`requestInfo`** echoes the effective query (incl. `dringlichkeit`, the ~5-week date
    window `gesuchterTagVon`→`gesuchterTagBis`, and `radius`).
  - **Availability signal:** `praxen` (and/or any `slots.*`) non-empty ⇒ a slot exists.
- **`GET /status`** — `{"status":"Sie haben bisher noch keine Termine gebucht. Bis zum
  DD.MM.YYYY kann noch einer gebucht werden."}` — the human-readable booking deadline /
  whether one is already booked. Surfaced in output and the Telegram message.
- **`daytime`** is a 14-char day/time-of-day bitmask; `"00000000000000"` = "Alle Tage und
  Zeiten". We use all-zero (no filter) in v1 — Dringlichkeit means any slot ASAP.
- The `G601,G381,…,W983` codes are **Leistungsmerkmale** (the code's qualifications), echoed
  verbatim by `/login`. We pass them through unchanged; we never interpret them.

### Known unknown

No **populated** `search` response was observable (nothing is available right now). The
exact inner shape of a non-empty `praxen` / `slots.*` entry (slot id, datetime field name,
BSNR/practice fields) is therefore **inferred**. The parser preserves each entry's raw JSON
and derives identity defensively, and dedupe errs toward **over**-alerting (never silently
drop a slot). The slot schema is validated and tightened against the first real hit.

## Architecture

New subpackage `therapy/ets/` (mirrors `therapy/kvs/` — one responsibility per module),
plus config and CLI wiring. Pure-stdlib HTTP (`urllib.request`); no new dependencies.

### `therapy/ets/client.py` — HTTP client
Thin `urllib.request` wrapper. Builds the Basic-auth header from the code.
- `login(cfg) -> LoginInfo` — `GET /login`; returns `{kv, qualifikationen, termintypen}`.
  Raises `EtsError` on 401 (code rejected/expired) or transport failure.
- `search(cfg) -> dict` — `GET /search` with `someOf`/`plz`/`daytime`/`radius`; returns the
  decoded JSON.
- `status(cfg) -> str` — `GET /status`; returns the deadline string.
- `EtsError` — typed exception carrying HTTP status + message, surfaced by the CLI as a
  friendly `ui.print_error` (e.g. expired code → "Vermittlungscode rejected (401) — has it
  expired?").
- The request transport is injectable (default: a small `urlopen`-based opener) so tests run
  without network.

### `therapy/ets/parse.py` — pure response parsing (no I/O)
- `Slot` — frozen dataclass: `praxis_name`, `bsnr`, `slot_datetime` (raw string as returned),
  `termin_typ`, `raw` (the original entry dict).
- `extract_slots(response: dict) -> list[Slot]` — flattens `praxen` and
  `slots.{default,additional,freeToUseForPraxis}` into `Slot`s. Tolerant of unknown keys;
  unrecognised fields are kept in `raw`.
- `slot_identity(slot: Slot) -> str` — stable 16-hex SHA-1 over the normalised
  identifying fields (practice/BSNR + datetime + type). Mirrors `identity.provider_uid`'s
  approach. This is the dedupe key.
- `has_availability(response: dict) -> bool` — `True` iff any slot is present.

### `therapy/ets/notify.py` — Telegram notification
- `send_telegram(cfg, text) -> None` — `POST https://api.telegram.org/bot<token>/sendMessage`
  with `chat_id` + `text` via `urllib`. Injectable transport for tests (asserts URL/payload,
  no real send). Raises `EtsError` on a non-OK Telegram response so the CLI can report a
  failed ping without crashing the recorded check.
- `format_slots_message(slots, status, booking_url) -> str` — builds the human message:
  count, per-slot practice + date/time, the booking deadline, and the direct booking URL.

### `therapy/ets/check.py` — orchestration
`run_check(ets_cfg, telegram_cfg, db, *, dry_run, notify) -> CheckResult`:
1. `login` (validate the code; on failure, raise `EtsError` → friendly CLI error).
2. `search` → `extract_slots`.
3. Reconcile against `ets_slots` in the DB: compute identities, determine which are
   **new** (identity not currently open in the DB), update `last_seen_at` for still-open
   ones, flip vanished ones to `gone_at`.
4. If `dry_run`: do none of the writes; return what *would* happen.
5. Otherwise record/upsert slots; if `notify` and there are new slots, `send_telegram` and
   stamp `notified_at`.
6. Return a `CheckResult` (open count, new count, gone count, deadline string) for the CLI
   to render.

**Re-alert policy:** a slot that disappears (`gone_at` set) and later reappears is treated
as new again ⇒ re-alerts. A slot continuously open across runs alerts **once**.

### `therapy/config.py` — two new frozen configs
Follows the existing `_require()` pattern (raises `ValueError` on missing/empty var, surfaced
as a friendly CLI message):
- `EtsConfig(code, plz, leistungen, radius)` via `load_ets_config()`.
  Env: `ETS_CODE`, `ETS_PLZ`, `ETS_LEISTUNGEN` (CSV), `ETS_RADIUS` (default `5`).
  CLI `--code/--plz/--radius` override the loaded values.
- `TelegramConfig(bot_token, chat_id)` via `load_telegram_config()`.
  Env: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`. Only required when notifying; `--dry-run`
  and `--no-notify` must work without it.

### `therapy/store.py` — new table `ets_slots`
Keyed by `slot_uid` (the identity hash). Upsert-only; never deletes.

| column          | meaning                                                        |
|-----------------|---------------------------------------------------------------|
| `slot_uid`      | PK — `slot_identity()` hash                                    |
| `praxis_name`   | practice name (from the slot entry)                           |
| `bsnr`          | practice BSNR if present                                       |
| `slot_datetime` | appointment date/time, raw as returned                        |
| `termin_typ`    | e.g. `PRAESENZTERMIN`                                          |
| `raw_json`      | full original slot entry                                       |
| `first_seen_at` | first time this identity was seen                             |
| `last_seen_at`  | most recent run that still saw it open                        |
| `gone_at`       | set when a run no longer sees a previously-open slot (else NULL)|
| `notified_at`   | when a Telegram ping went out for it (else NULL)              |

Helpers: `upsert_ets_slot(...)`, `mark_ets_slots_gone(open_uids)` (flip any open slot whose
uid is not in the current open set), `select_open_ets_slots()`. This table is the substrate
for the future auto-booker (read un-booked open slots).

### `therapy/cli/ets.py` + registration — command `termine`
(`check` is already taken by the IMAP reply check.) Single-shot — cron drives the cadence.
- `uv run therapy termine` — guarded live check: login → search → record → Telegram on new
  slots; renders a rich summary (open slots table, new-slot count, booking deadline).
- `--dry-run` — search + print only; **no DB write, no Telegram** (repo convention).
- `--no-notify` — record to DB but send no Telegram.
- `--code / --plz / --radius` — ad-hoc overrides of the `.env` values.
- Errors (`EtsError`: rejected code, network) render via `ui.print_error` and exit non-zero.
  A successful run exits 0 whether or not slots were found (Telegram is the alert channel).

All user-facing output goes through `therapy/ui.py` (a small renderer for the open-slots
table / summary panel + the booking deadline), consistent with every other command.

## Data flow

```
.env (ETS_*, TELEGRAM_*) ─┐
   --code/--plz/--radius ─┴─► EtsConfig ─► client.login (validate)
                                        ─► client.search ─► parse.extract_slots
                                                                   │
                                   ┌───────────────────────────────┘
                                   ▼
                        check.run_check ── reconcile vs ets_slots (DB)
                                   │            │ new? still open? gone?
                                   │            ▼
                                   │      store.upsert / mark_gone
                                   ▼
                       new slots? ─► notify.send_telegram ─► owner's phone
                                   ▼
                            ui summary (open slots, deadline)
```

## Error handling

- **Rejected/expired code** (`/login` 401) → `EtsError` → `ui.print_error("Vermittlungscode
  rejected — has it expired?")`, exit 1. No DB write.
- **Network/HTTP failure** → `EtsError`, friendly message, exit 1. (Under cron a transient
  failure simply means no alert this tick; the next tick recovers.)
- **Telegram send failure** → the check has already recorded slots to the DB; report the
  failed ping (`ui.print_error`) but do not lose the recorded state. `notified_at` stays
  NULL so the **next** run retries the alert for those still-open new slots.
- **Missing config** → `_require()` `ValueError` surfaced as a friendly message; `--dry-run`
  and `--no-notify` do not require `TELEGRAM_*`.

## Testing (TDD, mirroring the existing suite)

- `parse.py` — against JSON fixtures: the **real captured empty** response (asserts
  `has_availability` False, no slots) and a **synthesized populated** response (asserts slot
  extraction + stable identity). The synthesized fixture is explicitly flagged for
  validation against the first real hit.
- `client.py` — injected fake transport: asserts the Basic-auth header and query params;
  simulates 401 → `EtsError`.
- `check.py` dedupe — temp SQLite DB: new slot ⇒ notify; same slot next run ⇒ silent; slot
  vanished ⇒ `gone_at` set; reappears ⇒ notify again; Telegram failure ⇒ slots recorded,
  `notified_at` NULL.
- `notify.py` — fake transport asserts the Telegram URL + `chat_id`/`text`; no real send.
- CLI — `CliRunner`: `--dry-run` writes nothing and sends nothing; rejected code exits 1.
- `@pytest.mark.live` — one test hitting the real `/login` + `/search` for the owner's code,
  excluded from the default run (like the KVS live test).

## Conventions honoured

- One responsibility per module; `from __future__ import annotations` + modern type hints.
- Pure-stdlib HTTP (no new deps), consistent with `imap_reader.py` leaning on `imaplib`.
- All output via `therapy/ui.py`; `.env` + `data/outreach.db` stay gitignored.
- Real-world caution: `--dry-run` is the safe default for verification; live `termine`
  records and pings only on an explicit run.
```
