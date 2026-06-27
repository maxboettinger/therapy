# Response Checking & LLM Analysis — Design Spec

**Date:** 2026-06-27
**Project:** therapy — therapist finder automation
**Status:** Approved

---

## Goal

Close the loop on outreach: detect when a contacted therapist (`Therapeut`) has replied,
and turn each reply's free-text content into structured, comparable, searchable data
(accepted / declined / phone-only / waitlist, phone numbers, call times, decline reasons,
next steps, …).

Two strictly separated phases, each its own command:

1. **CHECK** — read the reply mailbox over **read-only IMAP**, match incoming mail to the
   providers we contacted, and store matched replies in the database. No LLM, no network
   writes to the mailbox.
2. **ANALYZE** — read unanalyzed stored replies from the database, send each body to an
   LLM via OpenRouter under a strict privacy policy, and store the validated structured
   result. No mailbox access.

A third read-only `responses` view command surfaces the results for filtering/searching.

---

## Hard constraints

- **No data loss or corruption to the mail account.** The IMAP layer is *structurally*
  incapable of mutation (see Module 1). This is the top priority and is enforced by
  construction, not discipline.
- **Real personal data.** Reply bodies contain real people's PII. The ANALYZE step enforces
  OpenRouter Zero-Data-Retention + deny-data-collection routing so bodies are not logged or
  trained on. Default to `--dry-run` when verifying, consistent with the project's existing
  ethos.
- **Idempotent / resumable.** Re-running CHECK or ANALYZE never duplicates rows and never
  re-does completed work. CHECK is keyed by the reply's `Message-ID`; ANALYZE skips rows
  already analyzed.

---

## Scope

In scope: read-only reply detection across mail folders, robust matching, date-gating
against send time, a structured extraction schema, and CLI surface + view command.

Out of scope (YAGNI): drafting/sending replies, opt-out handling, any mailbox mutation,
multi-account support, scheduled/automatic runs (the user runs commands manually).

---

## Detection strategy (decided)

**Match = threading headers first, sender address as fallback.**

1. **Primary:** the incoming mail's `In-Reply-To` / `References` headers contain a
   `Message-ID` we recorded at send time → exact, unambiguous match to that provider.
2. **Fallback:** the incoming mail's `From` address (lowercased) equals a `contact_log.email`
   → match. Covers mail we sent *before* this feature existed (no stored `Message-ID`) and
   clients that drop threading headers.

**Date gate:** discard any candidate whose IMAP **`INTERNALDATE`** (server receive time —
robust against sender clock skew, unlike the `Date:` header) is **≤** that provider's
`contacted_at`. Replies predating our outreach are irrelevant by definition.

**Folder scope:** enumerate all folders via `LIST` and search each **except** `\Sent` and
`\Drafts` (matched by IMAP special-use flags, with a name-based fallback for servers that
don't advertise them). This catches replies auto-filed into Spam/Junk, Archive, or custom
folders while excluding our own outgoing copies (which share the threading `Message-ID` and
would otherwise be false positives).

---

## Modules

Each new module has one responsibility and a well-defined interface, matching the existing
`therapy/` layout.

### Module 1 — `therapy/imap_reader.py` (read-only mailbox access)

A thin IMAP-over-TLS client. **No-data-loss is guaranteed by construction:**

- Connects with `imaplib.IMAP4_SSL` and `login()`.
- Opens every folder with **`EXAMINE`** (read-only `SELECT`); the server itself rejects
  mutations on an examined mailbox.
- Fetches message content with **`BODY.PEEK[]`**, which does **not** set the `\Seen` flag —
  reading a mail does not even mark it read.
- The module contains **no** `STORE`, `APPEND`, `COPY`, `MOVE`, `DELETE`, `EXPUNGE`,
  `SUBSCRIBE`, or flag-setting calls whatsoever. Mutation is absent, not merely avoided.

Interface (sketch):

```python
class ImapReader:
    def __init__(self, config: Config): ...
    def __enter__(self) -> ImapReader: ...        # connect + login
    def __exit__(self, *exc) -> None: ...          # logout, ignore errors
    def folders(self) -> list[str]: ...            # LIST, minus \Sent / \Drafts
    def search_since(self, folder: str, since: date) -> list[FetchedMessage]: ...
        # EXAMINE folder; SEARCH SINCE <date>; FETCH headers + body + INTERNALDATE via PEEK

@dataclass(frozen=True)
class FetchedMessage:
    folder: str
    message_id: str | None
    in_reply_to: str | None
    references: list[str]
    from_addr: str
    subject: str
    internaldate: datetime          # server receive time (UTC-aware)
    body_text: str                  # text/plain preferred; HTML stripped to text fallback
```

No DB access and no matching logic live here — it only reads and parses mail.

### Module 2 — `therapy/responses.py` (CHECK orchestration + matching)

Pure-ish orchestration that ties `imap_reader` to the store. Responsibilities:

- Compute the earliest `contacted_at` across `contact_log` to bound the IMAP `SEARCH SINCE`
  (one server-side date floor; per-provider gating happens precisely in Python).
- Build two lookup indexes from `contact_log`: `sent_message_id → contact row` and
  `email → contact row`.
- For each fetched message, apply the detection strategy (headers → address), then the
  per-provider `INTERNALDATE > contacted_at` date gate.
- Persist survivors via the store (idempotent on reply `message_id`), and recompute the
  derived `contact_log.response_status` rollup. Because a CHECK scans the whole mailbox (not
  one provider at a time), after a **successful full scan** the rollup is set for every
  contacted provider: those with ≥1 stored reply → `response_found`; all others →
  `none_found` (promoted from `unchecked`). A `--dry-run` or a scan that errored partway
  leaves statuses untouched. `--limit` runs (spot checks, not a full sweep) only ever
  *promote* a provider to `response_found` on a match and never downgrade `unchecked` to
  `none_found`, since absence of a match under a cap isn't conclusive.

Returns a `CheckResult` (counts: scanned, matched, new, skipped-before-send,
already-known) for the CLI to print. `--dry-run` runs the full pipeline but prints matches
instead of writing.

### Module 3 — `therapy/analysis.py` (ANALYZE step, OpenRouter)

Self-contained LLM extraction. No IMAP, no mailbox access.

- `ResponseAnalysis` — a **Pydantic** model = the full schema (below). Its JSON schema is
  generated from the model and sent to OpenRouter as a strict `response_format`.
- `analyze(client, model, body) -> ResponseAnalysis` — single pure call: builds the prompt
  (system instruction in German/English: extract only what's stated, use `null`/`unclear`
  rather than guessing), calls OpenRouter, validates the JSON into `ResponseAnalysis`.
- **Privacy enforced per request** via `extra_body={"provider": {"zdr": True,
  "data_collection": "deny"}}` so OpenRouter routes only to zero-retention, non-collecting
  endpoints.
- **Transport:** the OpenAI-compatible client pointed at OpenRouter
  (`base_url="https://openrouter.ai/api/v1"`, `api_key=OPENROUTER_API_KEY`) — the documented
  Python path — using `chat.completions.create(..., response_format=..., extra_body=...)`.
  Structured output uses `{"type": "json_schema", "json_schema": {"name": ...,
  "strict": True, "schema": <pydantic schema>}}`.

Orchestration (selecting unanalyzed rows, looping, storing results, error handling) lives in
a thin runner used by the `analyze` command, keeping `analyze()` itself a pure function that
is trivial to unit-test with a stub client.

### Extraction schema (`ResponseAnalysis`)

```python
outcome: Literal["accepted", "appointment_offered", "waitlist",
                 "declined", "phone_only", "info_requested",
                 "auto_reply", "unclear"]
accepting_new_patients: bool | None
appointment_offered: bool
contact_method: Literal["email", "phone", "online_form"] | None
phone_number: str | None
phone_call_times: str | None        # e.g. "Mo/Mi 8-9 Uhr"
waitlist: bool
waitlist_estimate: str | None       # e.g. "ca. 3 Monate"
decline_reason: str | None
requires_action: bool               # does the user need to do something?
next_step: str | None               # concrete next action for the user
language: str                       # detected, e.g. "de" / "en"
summary: str                        # 1-2 sentence neutral summary
relevant_excerpt: str               # verbatim quote backing the outcome
confidence: Literal["low", "medium", "high"]
```

---

## Data model changes (`therapy/store.py`)

### `contact_log` — two additive columns (safe `ALTER TABLE ADD COLUMN` on the live DB)

- `sent_message_id TEXT` — the `Message-ID` minted at send time; the join key for
  header-based matching. Null for mail sent before this feature (address fallback applies).
- `response_status TEXT NOT NULL DEFAULT 'unchecked'` — derived rollup for quick status
  views. Values: `unchecked` (never scanned), `none_found` (scanned, no reply), `response_found`.

Migration is idempotent: on `init_db`, add each column only if absent (`PRAGMA table_info`
guard), so existing databases upgrade transparently and fresh ones get them from `CREATE`.

### `responses` — new table (one row per matched reply)

```sql
CREATE TABLE IF NOT EXISTS responses (
    id              INTEGER PRIMARY KEY,
    contact_email   TEXT NOT NULL,              -- FK -> contact_log.email (lowercased)
    reply_message_id TEXT UNIQUE,               -- idempotency key for CHECK
    folder          TEXT NOT NULL,
    from_addr       TEXT NOT NULL,
    subject         TEXT,
    received_at     DATETIME NOT NULL,          -- IMAP INTERNALDATE
    body_text       TEXT NOT NULL,
    matched_via     TEXT NOT NULL,              -- 'header' | 'address'
    checked_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- filled by ANALYZE (all nullable until analyzed) --
    analyzed_at         DATETIME,
    model               TEXT,
    analysis_json       TEXT,                   -- full ResponseAnalysis JSON
    outcome             TEXT,
    accepting_new_patients INTEGER,             -- 0/1/NULL
    appointment_offered INTEGER,
    contact_method      TEXT,
    phone_number        TEXT,
    phone_call_times    TEXT,
    waitlist            INTEGER,
    waitlist_estimate   TEXT,
    decline_reason      TEXT,
    requires_action     INTEGER,
    next_step           TEXT,
    language            TEXT,
    summary             TEXT,
    relevant_excerpt    TEXT,
    confidence          TEXT
);
```

Scalar analysis columns are duplicated out of `analysis_json` so the `responses` view can
filter/sort in SQL (comparable + searchable). `analysis_json` retains the full object.

Store functions to add: `record_response(...)` (INSERT OR IGNORE on `reply_message_id`),
`set_response_status(email, status)`, `unanalyzed_responses()`, `store_analysis(id, ...)`,
`search_responses(outcome=, search=, unanalyzed=)`, and response counts for `status`.

---

## Send-path change (`therapy/mailer.py` + `therapy/runner.py`)

`build_message` already mints a `Message-ID` via `make_msgid`. To enable header matching we
must persist it:

- `mailer`: expose the sent `Message-ID` to the caller. `send_with_retry` returns it
  alongside the (possibly reconnected) SMTP connection — e.g. return
  `(smtp, message_id)`, or have callers read `msg["Message-ID"]`. The message is built once
  and reused across the retry, so the ID is stable.
- `runner._run_live`: capture that `Message-ID` and pass it into `record(...)`, which writes
  it to `contact_log.sent_message_id`. `record`/`store` gain an optional `sent_message_id`
  parameter (backward compatible; defaults to `None`).

No behavioral change to dry-run/test paths.

---

## Configuration (`therapy/config.py`)

New required env vars, loaded with the existing `_require` / `_require_int` pattern (missing
vars raise `ValueError`, surfaced as a friendly message by the commands):

- `IMAP_HOST`
- `IMAP_PORT` (int; conventionally 993)
- `IMAP_USER`
- `IMAP_PASSWORD`
- `OPENROUTER_API_KEY`
- `OPENROUTER_MODEL`

The IMAP credentials target the `FROM_EMAIL` mailbox (where replies land). `.env.example`
gains these keys with comments.

---

## CLI surface (`therapy/cli/`)

- **`therapy check`** — read-only IMAP scan → store matched replies, update
  `response_status`. Options: `--dry-run` (print matches, no DB write), `--limit N`
  (cap messages processed, for spot checks). Prints a per-message line and a summary
  (`scanned / matched / new / skipped-before-send`).
- **`therapy analyze`** — analyze unanalyzed `responses` rows via OpenRouter. Options:
  `--limit N`, `--dry-run` (calls the LLM and prints the parsed `ResponseAnalysis` but does
  **not** write to the DB — *decided: dry-run still calls the network so you can preview real
  extractions*). Per-row failures are caught and reported without aborting the batch.
- **`therapy responses`** — read-only view, mirroring `log` / `providers`. Filters:
  `--outcome <value>`, `--search <substr>` (name/email/summary), `--unanalyzed`,
  `--limit`.
- **`status`** — extended with response counts (`unchecked / none_found / response_found`,
  and analyzed vs pending).

Each is registered in `therapy/cli/__init__.py` following the existing `add_command` pattern.

---

## Error handling

- **IMAP:** connection/login failures abort `check` with a friendly message; a per-folder
  `SELECT`/`SEARCH` error is logged and skipped so one bad folder doesn't sink the run. The
  context-manager `__exit__` logs out quietly (ignoring a dead socket), mirroring
  `runner._close_quietly`.
- **Matching:** unmatched mail is silently ignored (expected — most mailbox content is
  unrelated). Date-gated mail is counted as `skipped-before-send` for transparency.
- **ANALYZE:** OpenRouter/network/validation errors are caught per row, recorded as a
  failure for that row (left unanalyzed, reason printed), and the loop continues — the batch
  is resumable. A missing/invalid `OPENROUTER_API_KEY` fails fast with a friendly message.
- **Schema drift:** Pydantic validation rejects malformed LLM output; such a row stays
  unanalyzed rather than persisting garbage.

---

## Testing (all offline, no live mailbox or API)

- `imap_reader`: tested against a fake IMAP object (in-memory stub implementing
  `examine`/`search`/`fetch`/`list`) asserting **(a)** correct parsing of headers / body /
  `INTERNALDATE`, and **(b)** that only read-only verbs are ever issued (the stub raises if
  `STORE`/`DELETE`/etc. are called — encoding the no-mutation guarantee as a test).
- `responses` matching: synthetic `FetchedMessage`s exercise header-match, address-fallback,
  the date gate (reply before vs after `contacted_at`), Sent/Drafts exclusion, and
  idempotency on re-run.
- `store`: migration adds columns idempotently; `record_response` dedupes on
  `reply_message_id`; `response_status` rollup; `search_responses` filters.
- `analysis`: `analyze()` with a stub client returning canned JSON → validates into
  `ResponseAnalysis`; malformed JSON → raises; privacy `extra_body` is asserted present in
  the outgoing request.
- `mailer`/`runner`: `Message-ID` is captured and threaded into `record(...)`.

---

## Dependencies

Add to `pyproject.toml`:

- `pydantic>=2` — schema definition + validation.
- `openai>=1` — OpenAI-compatible client used against OpenRouter's `base_url` (the
  documented Python path for OpenRouter; no separate SDK required).

---

## Out of scope / future

Automatic scheduling, reply drafting, HTML-rich rendering, and multi-account support are
deliberately excluded. The structured `responses` table leaves room for a later
prioritization/ranking view without schema churn.
