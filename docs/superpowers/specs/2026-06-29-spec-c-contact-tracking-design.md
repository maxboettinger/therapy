# Spec C — Multi-Channel Contact Tracking (Phone) — Design Spec

> Sub-spec C of the KVS + multi-channel architecture. Builds on Spec A
> (unified `provider_uid` catalogue) and Spec B (structured availability +
> `callable`), both merged to `main`.

## Goal

Let the owner **phone-contact providers and track every call**, the way email replies are
already analyzed. Records call attempts + outcomes per provider, surfaces a phone worklist
("who do I still need to call"), and shows a unified email+phone funnel — so phoning the
~226 phone-only 116117 providers and all KVS providers becomes a tracked, resumable process.

## Decisions (locked with the owner)

1. **Additive — the email pipeline is NOT modified.** The email-keyed `contact_log` +
   `is_sent` idempotency + `send`/`check`/`analyze`/`responses` stay exactly as-is. Phone +
   manual events go in a NEW `contact_attempts` table keyed by `provider_uid`. `status`
   reads both for a unified view.
2. **Leaner 7-outcome taxonomy:** `no_answer`, `voicemail_left`, `reached_appointment`,
   `reached_waitlist`, `reached_full`, `reached_declined`, `reached_callback`.
3. **No callback-date scheduling.** A call attempt is `outcome + optional note + timestamp`.
4. **`log-call` targets a provider by name/phone search** (disambiguate when several match).

## Hard constraints

- Python `>=3.14`, run via `uv`; `from __future__ import annotations`; modern type hints.
- All user-facing output via `therapy/ui.py` (rich). `data/outreach.db`/`.env` gitignored.
- TDD; pure/queryable logic in the store, presentation in `ui`.
- Reuse Spec A's `provider_uid`, `provider_from_row`, `search_providers`; Spec B's
  `callable_providers`. Do not touch the email tables/flow.
- `contact_attempts` is **append-only** (no updates/deletes in normal flow): every call is a
  new row; a provider's "current state" is derived from its latest attempt.

## Architecture

### 1 · `contact_attempts` table (`therapy/store.py`)

```sql
CREATE TABLE IF NOT EXISTS contact_attempts (
    id           INTEGER PRIMARY KEY,
    provider_uid TEXT NOT NULL,
    channel      TEXT NOT NULL DEFAULT 'phone',  -- future-proofing; phone for now
    outcome      TEXT NOT NULL,                  -- one of PHONE_OUTCOMES
    note         TEXT,
    attempted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_contact_attempts_provider
    ON contact_attempts(provider_uid);
```

Created in `init_db` (additive `CREATE TABLE IF NOT EXISTS`, safe on the existing DB). No
migration of existing data — phone tracking starts empty.

`PHONE_OUTCOMES: tuple[str, ...]` is the 7-set above, defined once (in `store.py`), reused by
the CLI (`click.Choice`) and by `ui` for per-outcome colours (a `PHONE_OUTCOME_STYLES` map in
`ui.py`, mirroring the email `OUTCOME_STYLES`: green for `reached_appointment`/`reached_waitlist`,
red for `reached_declined`/`reached_full`, yellow for `reached_callback`/`no_answer`/`voicemail_left`).

### 2 · store functions

- `log_call(conn, provider_uid, outcome, note=None) -> None` — insert one attempt (commit).
  Raises `ValueError` if `outcome not in PHONE_OUTCOMES` (defence in depth; CLI also guards).
- `recent_attempts(conn, limit=20, outcome=None) -> list[Row]` — newest first, joined to
  `providers` for name/phone, optionally filtered by outcome (for the `calls` view).
- `latest_attempt_by_provider(conn) -> dict[str, Row]` — provider_uid → its most recent
  attempt (used by `call-list` + the funnel; one query, picked by max `attempted_at`/`id`).
- `phone_outcome_counts(conn) -> dict[str, int]` — providers grouped by their **latest**
  phone outcome (the funnel breakdown).
- `count_providers_with_phone(conn) -> int` and the derived uncontacted count (providers with
  a non-empty `tel` and no `contact_attempts` row).
- `callable_targets(conn, term) -> list[Provider]` — search ALL providers (incl. phone-only)
  whose name/vorname/ort **or `tel`** contains `term`; for `log-call` targeting. (Either a new
  helper or `search_providers(..., emailable_only=False)` extended to also match `tel`.)

### 3 · `therapy log-call` (`therapy/cli/log_call.py`)

`therapy log-call <search> --outcome <o> [--note "..."] [--db ...]`
- `--outcome` is `click.Choice(PHONE_OUTCOMES)` (required).
- Resolve the provider via `callable_targets`: **0** → `ui.print_error` + exit 1; **1** → log
  it; **>1** → render the matches in a numbered `ui` table and `click.prompt` for the index
  (1-based; invalid/aborted → exit 1).
- On success: `log_call(...)` then a `ui.success` confirmation (provider name, outcome, note).
- Read/escape dynamic data via `ui` (no bare print).

### 4 · `therapy call-list` (`therapy/cli/call_list.py`)

The phone worklist. Lists providers that have a `tel`, **uncontacted-first** (no attempt yet),
then by name; each row: name · phone · location · latest outcome + when (or "— not called").
- `--uncontacted` — only never-called providers.
- `--reachable-now` — intersect with Spec B's `callable_providers(now)` (phone window open
  now, Europe/Berlin) so you call people you can actually reach.
- `--db`. Read-only. Rendered by `ui.render_call_list`.

### 5 · `therapy calls` (same module)

`therapy calls [--outcome X] [--limit N] [--db ...]` — recent logged attempts (phone analogue
of `log`): when · outcome (coloured) · provider · note. `ui.render_calls`.

### 6 · Unified funnel (`status` + `ui`)

The `status` command gains a **phone** section (a second panel after the existing pipeline
panel, like the current `providers by source` panel): providers-with-phone, # called vs
# uncontacted, and the breakdown by latest phone outcome (coloured bars). Implemented as a new
`ui.render_phone_status(with_phone, called, uncontacted, outcome_counts)` so the existing
`render_status` stays focused. The email funnel is unchanged.

### 7 · Error handling

- Unknown outcome → `click.Choice` rejects at parse time; `log_call` also raises `ValueError`.
- `log-call` with no provider match → friendly error, exit 1 (nothing written).
- Ambiguous match with a non-interactive/aborted prompt → exit 1, nothing written.
- Empty `call-list`/`calls` → friendly "no providers with a phone" / "no calls logged yet",
  exit 0.

### 8 · Testing (all offline)

- store: `log_call` insert + `ValueError` on bad outcome; `recent_attempts` (order + outcome
  filter); `latest_attempt_by_provider` (picks newest of several); `phone_outcome_counts`
  (by latest); uncontacted count; `callable_targets` (matches name AND phone, includes
  phone-only providers).
- CLI: `log-call` single-match logs; multi-match disambiguation (feed input); no-match exit 1;
  `call-list` ordering (uncontacted first) + `--uncontacted`/`--reachable-now`; `calls`
  view + `--outcome`; `status` shows the phone section. CliRunner, offline.

## Modules touched

- New: `therapy/cli/log_call.py`, `therapy/cli/call_list.py` (`call-list` + `calls`),
  `tests/test_contact_attempts.py` (store), `tests/cli/test_log_call.py`,
  `tests/cli/test_call_list.py`.
- Modified: `therapy/store.py` (table + `PHONE_OUTCOMES` + helpers), `therapy/ui.py`
  (`PHONE_OUTCOME_STYLES`, `render_call_list`, `render_calls`, `render_phone_status`),
  `therapy/cli/inspect.py` (phone section in `status`), `therapy/cli/__init__.py` (register
  `log-call`, `call-list`, `calls`), docs (`CLAUDE.md`, `therapy/docs.md`).

## Out of scope (untouched)

`contact_log`, `is_sent`, `send`, `check`, `analyze`, `responses`, the `availability`/
`callable` internals (only consumed), and any callback/follow-up scheduling.
