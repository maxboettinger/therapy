# KVS Source + Multi-Channel (Phone) Outreach — Architecture Design Spec

> Umbrella architecture for adding the KV-Sachsen directory as a second provider
> source and extending the pipeline from email-only to **multi-channel (email + phone)**
> outreach with structured, queryable availability.
>
> This document is the **architecture of record**. It is implemented as **three sequenced
> sub-specs** (A → B → C), each with its own brainstorm → plan → implement cycle. Spec A is
> detailed enough to plan immediately; B and C are outlined here and will be expanded in
> their own cycles once A has landed and informed them.

## Goal

Let the owner reach **every** suitable Sachsen psychotherapist, not just the ~36 % who
publish an email. Today 226 of 362 saved 116117 providers have a phone but no email and are
therefore unreachable; KV-Sachsen adds more (phone-only) providers plus authoritative
"which treatment is approved" data. The owner will phone-contact providers and needs to (a)
know **who can be called right now**, and (b) **track every call attempt and outcome**
himself, the way email replies are already analyzed.

## Reverse-engineering findings (KV-Sachsen, `asu.kvs-sachsen.de/arztsuche`)

Established live via Playwright on 2026-06-29 (search for psychotherapists, 5 km around
04103 Leipzig, 16 results):

- **Stateful JSF / PrimeFaces app.** Every request carries a `javax.faces.ViewState` token
  and a `JSESSIONID` cookie; responses are HTML fragments inside `<partial-response>` XML.
  There is **no clean JSON API** like 116117. The saved HAR (`data/kvs/`) starts mid-session
  and does **not** contain the search-submit or detail requests — it is insufficient on its
  own, which is why recon was done by driving the live site.
- **Flow:** `search.jsf` (form: `searchForm:plz_input` autocomplete → pick suggestion;
  `searchForm:distance_input` radius dropdown, values `-SAXONY-,1,3,5,10,15,20,25,30,50`;
  `searchForm:specialismRoot:2` = "Psychotherapeut" radio; optional Leistungen filter) →
  submit `searchForm` → **`list.jsf`** (PrimeFaces datatable `listForm:tabs:table`,
  **paginated 7 rows/page**) → per-row button `listForm:tabs:table:N:showDetail` →
  **`detail.jsf`**.
- **No email and no website are published anywhere** (list or detail). Confirmed by scanning
  full page HTML across the whole result set — zero `@`, zero `mailto:`.
- **The detail page is rich.** Fields available per provider: `anrede` (Frau/Herr), `titel`
  (e.g. "Dr. rer. med."), `vorname`, `name`, `Fachgebiet` (e.g. "Psychologische
  Psychotherapeutin"), full practice address (Straße + PLZ + Ort), **Telefon**, **Fax**,
  **"Ärztliche Sprechstunde / Therapiezeit (PT)"** (weekday-labelled time ranges),
  **"Telefonische Erreichbarkeit (PT)"** (weekday-labelled — the phone-window data we want),
  **"Genehmigungspflichtige Leistungen"** (authoritative list, e.g. *"Psychotherapie:
  Verhaltenstherapie, Erwachsene Einzelbehandlung"*), `Zusatzbezeichnung`, barrier-free
  notes, and Videosprechstunde availability.

### Existing-data findings (116117, `data/search_results.json`)

- 362 providers: **356 have a phone, only 130 have an email** → ~226 phone-only providers are
  unlocked by a phone channel before KVS is even added.
- `tsz` (Sprechzeiten) is a **date-keyed rolling calendar**:
  `{"d":"2026-06-29","typTsz":[{"typ":"01","sprechzeiten":[{"z":"09:00 - 13:00"}, …]}]}`.
  Type codes present: `01` (5215), `02` (428), `03` (308), `05` (400), `06` (8), `07` (3052).
  The code→meaning legend (which `typ` is a *telephone* window vs office hours) must be pinned
  down during Spec B (from the 116117 SPA legend). KVS, by contrast, gives clean
  weekday-labelled hours directly.

## Decisions (locked with the owner)

1. **Email is no longer the gate.** The owner will phone-contact providers (including ones
   that also have email). The pipeline becomes multi-channel.
2. **KVS scraper = Playwright** (headless browser). Robust against JSF ViewState/session
   state, pagination, and per-detail navigation; cost is a new dependency + one-time browser
   binary. Parsing logic is kept pure and unit-tested against saved HTML fixtures; only the
   thin driving layer touches the live site.
3. **Scrape breadth = all psychotherapists in the radius, with full detail** (complete
   Leistungen), then filter to VT-Erwachsene downstream. Richest data, best for matching and
   future enrichment.
4. **Build as three sequenced specs** (A → B → C), each independently reviewable/mergeable.
5. **Capture as much per-provider data as possible** (the detail page, not just the list) so
   providers across any channel can later be enriched by external lookups keyed on
   name/address/phone. Clean, normalized matching data is a first-class goal.

## Target architecture (the whole picture)

### 1 · Unified provider catalogue — stable identity across sources

Providers now arrive from **116117** (JSON; email ~36 %, phone ~98 %; geo coords) and **KVS**
(scrape; phone only; authoritative Leistungen + weekday availability). The same therapist can
appear in both, and every positional id (116117 `id`, KVS row index) is unstable.

- New shared module **`therapy/identity.py`** exposes `provider_uid(record) -> str`: a stable
  identity derived from normalized `(name, vorname, plz, strasse, hausnummer, ort)` — the
  normalization already proven in `scrape.provider_key`, promoted and reused by both the
  crawler dedupe and the catalogue. `provider_uid` is a short deterministic hash of that
  tuple.
- `providers` is **re-keyed to `provider_uid` (TEXT PK)**. Source-specific ids
  (`praxis_id`, KVS id) become nullable attributes. A `sources` JSON column retains each
  contributing source's raw record. Merge rule on upsert: union of fields, prefer non-empty;
  **116117 wins for email/geo, KVS wins for Leistungen/availability**; raw is never lost.
- Existing rows and contact history are **migrated, not dropped** (DB is personal/gitignored
  but holds real outreach history).

### 2 · Structured availability — the "phone times" core

A new **`availability`** table of **weekly recurring slots**:
`(provider_uid, kind, weekday, start, end, source, note)`

- `kind ∈ {consultation, telephone, appointment_only}` — `consultation` = Sprechstunde /
  Therapiezeit; `telephone` = telefonische Erreichbarkeit (what "who can I call now" uses);
  `appointment_only` = "nach Vereinbarung" (no fixed time; `weekday`/`start`/`end` null).
- `weekday`: 0=Mon … 6=Sun (null for `appointment_only`/unspecified).
- `start`/`end`: `"HH:MM"` 24h (null for `appointment_only`).
- `source ∈ {116117, kvs, email_reply, manual}`; `note` keeps the raw original text.

Parsers normalize each source into this one shape:
- **KVS detail**: weekday-labelled blocks → `telephone` / `consultation` records; "und nach
  Vereinbarung" → an `appointment_only` flag.
- **116117 `tsz`**: collapse the rolling date calendar → weekday pattern (dedupe identical
  ranges); map `typ` codes → `kind` via a pinned legend; unknown `typ` → `consultation` with
  raw note.
- **email replies** (`analyze`): the LLM extracts availability into the same schema.

"Who can I call right now" = `SELECT … WHERE kind='telephone' AND weekday=:today AND
start ≤ :now ≤ end`. Powers `therapy callable` / `therapy call-list`.

### 3 · Multi-channel contact tracking

Replace the email-keyed `contact_log` with an append-only event log **`contact_attempts`**:
`(id, provider_uid, channel, attempt_at, outcome, actor, message_id, error_msg, note)`

- `channel ∈ {email, phone}`; `actor ∈ {system, user}` (system = automated email send;
  user = manually logged phone call).
- Email sends record a `system`/`email` attempt; **send idempotency moves from "this email
  was seen" to "an outbound email attempt exists for this `provider_uid`"**.
- **Phone outcome taxonomy** (owner-logged): `no_answer, voicemail_left, busy, wrong_number,
  reached_full, reached_waitlist, reached_appointment, reached_callback, reached_declined,
  reached_info`. Aligned with the email `Outcome` enum where it overlaps so the funnel reads
  as one.
- Per-provider-per-channel **status** is derived from the latest attempt + matched replies.
- The owner logs/edits calls via a new command (see CLI surface).

### 4 · `analyze` upgrade

`ResponseAnalysis.phone_call_times: str` (free text) becomes a **structured `availability`
list** (weekday/start/end/kind) written into the `availability` table with
`source='email_reply'`, so reply-discovered phone windows are queryable too. Schema, store,
and prompt updated; historical free-text values are preserved in a legacy column.

### 5 · CLI surface (end state)

- `scrape` — 116117 (unchanged) · **`scrape-kvs`** — Playwright KVS crawl → KVS JSON.
- `ingest` — multi-source merge into the unified catalogue (+ availability in B).
- `send` / `check` / `analyze` / `responses` — email pipeline, re-pointed onto the new model;
  `analyze` gains structured availability (B).
- **`callable`** — who to call now / on a given day / at a given time.
- **`call-list`** — phone worklist (uncontacted-first, prioritized).
- **`log-call`** — record/update a manual phone attempt + outcome.
- `contacts` / `status` — unified multi-channel history and funnel.

---

## Spec A — Unified catalogue + KVS scraper (build first)

**Goal:** ingest KVS providers alongside 116117 under one stable identity, capturing full
detail data, **without** regressing the existing email pipeline. Availability parsing and the
phone channel are explicitly deferred to B and C; A only needs to *capture and store* the raw
availability/Leistungen text so B can parse it later.

### A.1 — `therapy/identity.py` (new, pure)
- `normalize_identity_fields(rec) -> tuple[str,...]` (reuse `scrape.provider_key`
  normalization; `scrape.provider_key` refactored to call this).
- `provider_uid(rec) -> str` — short stable hash (e.g. first 16 hex of sha1 of the joined
  normalized tuple). Same record from either source yields the same uid.
- Unit-tested: identical name/address across 116117 + KVS shapes → equal uid; trivial
  whitespace/case differences → equal uid; different address → different uid.

### A.2 — `therapy/kvs/` package (new) — Playwright scraper, parser split from driver
- **`parse.py` (pure, fully unit-tested):** functions over HTML strings —
  `parse_list_rows(html) -> list[dict]` and `parse_detail(html) -> dict`. `parse_detail`
  extracts `anrede, titel, vorname, name, fachgebiet, strasse, hausnummer, plz, ort, tel,
  fax, leistungen[], zusatzbezeichnung, videosprechstunde, barrierefrei[]`, and the **raw**
  Sprechstunde + telefonische-Erreichbarkeit blocks (kept verbatim for B). Tested against
  saved fixtures captured during recon (`tests/fixtures/kvs/detail_*.html`,
  `list_page_*.html`).
- **`scrape.py` (thin driver, Playwright):** `scrape_kvs(plz, radius, *, headless=True,
  delay_range=…) -> list[dict]`. Drives search.jsf → list.jsf pagination → detail.jsf,
  calling the pure parsers, with polite randomized delays and retries. Writes
  `data/kvs/kvs_results.json` (path via config). Captures a couple of raw HTML pages as
  fixtures on demand. Not part of the offline unit suite; an optional `@pytest.mark.live`
  smoke test only.
- Normalized output record shape documented so `ingest` can consume it (mirrors the fields
  `models.Provider` needs, plus `source='kvs'` and raw blocks).

### A.3 — `therapy/models.py`
- Add `source: str` and a `provider_uid` property (delegates to `identity`).
- Add `Provider.from_kvs(rec)` (or a unified `from_source`) building the same dataclass from a
  KVS record; salutation already works from `anrede/titel/name`, which KVS provides.
- KVS providers have empty email → `is_emailable` stays False → naturally excluded from
  `send` (no special-casing needed in A).

### A.4 — `therapy/store.py` + migration
- Re-key `providers` to `provider_uid TEXT PRIMARY KEY`; add `source`/`sources` columns; keep
  `praxis_id` as a nullable attribute. Upsert merges by `provider_uid` (union fields, prefer
  non-empty, source-priority rule, retain raw per source).
- **Idempotent migration** (table-rebuild pattern: create new → copy with computed uid → drop
  → rename): existing `providers` rows gain a `provider_uid`; `contact_log`/`responses` gain a
  nullable `provider_uid` column back-filled by matching their email to a provider. Email
  remains the working key for the email pipeline in A (the full event-log rework is C).

### A.5 — `therapy/ingest.py`
- `load_providers(*paths)` accepts both 116117 and KVS JSON (auto-detect by shape), builds
  `Provider`s from each, and **merges by `provider_uid`** across sources before returning.
- Warn/summary of per-source counts and merge collisions.

### A.6 — CLI
- New `therapy scrape-kvs --plz 04103 --radius 5 [--headless/--no-headless]` → writes KVS
  JSON (mirrors `scrape`'s ergonomics; all output via `ui`).
- `ingest` unchanged in invocation but now merges KVS files too.
- `providers` / `status` show a per-source breakdown (via `ui`).

### A.7 — Out of scope for A (→ B/C)
Availability *parsing*, the `availability` table, `callable`/`call-list`, the
`contact_attempts` event log, `log-call`, the `analyze` structured-availability change, and
the multi-channel funnel.

### A — Testing
- Pure: `identity`, `kvs/parse`, ingest merge — full offline unit coverage (TDD).
- Migration: round-trip test on a synthetic old-schema DB (providers + contact_log +
  responses) asserting uids assigned, history preserved, email pipeline still resolvable.
- Driver: optional `@pytest.mark.live` smoke test, excluded from the default suite.

### A — Dependencies
- Add `playwright` (Python) to the project; document `uv run playwright install chromium` as a
  one-time setup step in `CLAUDE.md` / README.

---

## Spec B — Structured availability (outline; detailed in its own cycle)

`availability` table + parsers (KVS raw blocks, 116117 `tsz` with a pinned `typ` legend,
email replies) + migration of existing `sprechzeiten` + 116117 scraper/ingest sync +
`analyze` change (`phone_call_times` → structured) + `callable`/`call-list` queries. Depends
on A (identity + raw availability captured).

## Spec C — Multi-channel contact tracking (outline; detailed in its own cycle)

`contact_attempts` event log + phone outcome taxonomy + manual `log-call` (add/update) +
re-point email send idempotency + derived per-channel status + unified `contacts`/`status`
funnel. Depends on A; uses B's availability for call-list prioritization.

## Cross-cutting constraints

- All user-facing output through `therapy/ui.py` (rich); modern type hints +
  `from __future__ import annotations`; `data/outreach.db` and `.env` stay gitignored.
- KVS scraping is polite (randomized delays, retries, headless) and read-only.
- This remains real outreach to real people: default to dry-run/preview where a command has
  external effects; live scraping only on explicit invocation.
- Each sub-spec is built test-first (TDD), pure logic separated from I/O so it is unit-testable
  offline.
