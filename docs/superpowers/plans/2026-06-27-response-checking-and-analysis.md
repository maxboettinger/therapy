# Response Checking & LLM Analysis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Detect therapist replies via read-only IMAP, store them, and extract structured, searchable data from each reply body with an LLM via OpenRouter.

**Architecture:** Two strictly separated phases, each its own flat CLI command. `check` reads the reply mailbox over read-only IMAP (no mutation verbs at all), matches mail to contacted providers via stored `Message-ID` headers (sender-address fallback), gates on server receive time vs send time, and stores matches in a new `responses` table. `analyze` reads unanalyzed `responses` rows and calls OpenRouter under a strict zero-data-retention policy, validating output into a Pydantic model whose scalar fields are denormalized into SQL columns for filtering. A read-only `responses` view command surfaces results.

**Tech Stack:** Python 3.14, `uv`, Click, SQLite (`sqlite3`), `imaplib` (stdlib, read-only), `openai` SDK pointed at OpenRouter, `pydantic` v2, `pytest`.

## Global Constraints

- Python `>=3.14`, run everything via `uv run`.
- Every module starts with `from __future__ import annotations` and uses modern type hints (`X | None`).
- **No mailbox mutation, ever:** the IMAP layer uses `EXAMINE` (read-only) and `BODY.PEEK[]` only, and contains zero `STORE`/`APPEND`/`COPY`/`MOVE`/`DELETE`/`EXPUNGE`/flag-setting calls.
- **LLM privacy:** every OpenRouter request sends `extra_body={"provider": {"zdr": True, "data_collection": "deny"}}`.
- Config loaded via the existing `_require`/`_require_int` pattern in `therapy/config.py`; missing vars raise `ValueError`.
- Date anchor for "after we sent" is the IMAP **INTERNALDATE** (server receive time), compared as timezone-aware UTC against `contact_log.contacted_at` (stored as naive UTC by SQLite `CURRENT_TIMESTAMP`).
- `response_status` values: `unchecked`, `none_found`, `response_found`. `matched_via` values: `header`, `address`.
- Default to `--dry-run` when verifying; this is real outreach to real people.
- Commit after every task. Branch off `main` first (do not commit feature work directly to `main`).

---

### Task 0: Branch + dependencies

**Files:**
- Modify: `pyproject.toml`

- [ ] **Step 1: Create a feature branch**

Run:
```bash
git checkout -b feat/response-checking
```

- [ ] **Step 2: Add runtime dependencies**

In `pyproject.toml`, change the `dependencies` array to:

```toml
dependencies = [
    "click>=8.1",
    "python-dotenv>=1.0",
    "openai>=1.0",
    "pydantic>=2",
]
```

- [ ] **Step 3: Sync**

Run:
```bash
uv sync
```
Expected: resolves and installs `openai` and `pydantic` without error.

- [ ] **Step 4: Commit**

```bash
git add pyproject.toml uv.lock
git commit -m "build: add openai and pydantic dependencies"
```

---

### Task 1: IMAP + analysis config loaders

**Files:**
- Modify: `therapy/config.py`
- Modify: `.env.example`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class ImapConfig` with fields `imap_host: str`, `imap_port: int`, `imap_user: str`, `imap_password: str`.
  - `load_imap_config() -> ImapConfig`
  - `@dataclass(frozen=True) class AnalysisConfig` with fields `openrouter_api_key: str`, `openrouter_model: str`.
  - `load_analysis_config() -> AnalysisConfig`
  - Existing `Config` / `load_config()` are unchanged.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_config.py`:

```python
from therapy.config import (
    ImapConfig,
    AnalysisConfig,
    load_imap_config,
    load_analysis_config,
)


def test_load_imap_config_from_env(monkeypatch):
    monkeypatch.setenv("IMAP_HOST", "imap.test.de")
    monkeypatch.setenv("IMAP_PORT", "993")
    monkeypatch.setenv("IMAP_USER", "user@test.de")
    monkeypatch.setenv("IMAP_PASSWORD", "secret")
    cfg = load_imap_config()
    assert cfg == ImapConfig(
        imap_host="imap.test.de",
        imap_port=993,
        imap_user="user@test.de",
        imap_password="secret",
    )


def test_load_imap_config_missing_var(monkeypatch):
    for key in ["IMAP_HOST", "IMAP_PORT", "IMAP_USER", "IMAP_PASSWORD"]:
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ValueError, match="IMAP_HOST"):
        load_imap_config()


def test_load_analysis_config_from_env(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-xxx")
    monkeypatch.setenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    cfg = load_analysis_config()
    assert cfg == AnalysisConfig(
        openrouter_api_key="sk-or-xxx",
        openrouter_model="openai/gpt-4o-mini",
    )


def test_load_analysis_config_missing_var(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        load_analysis_config()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_config.py -k "imap or analysis" -v`
Expected: FAIL with `ImportError` / `cannot import name 'ImapConfig'`.

- [ ] **Step 3: Implement the config additions**

In `therapy/config.py`, after the existing `Config` dataclass and `load_config`, add:

```python
@dataclass(frozen=True)
class ImapConfig:
    imap_host: str
    imap_port: int
    imap_user: str
    imap_password: str


def load_imap_config() -> ImapConfig:
    return ImapConfig(
        imap_host=_require("IMAP_HOST"),
        imap_port=_require_int("IMAP_PORT"),
        imap_user=_require("IMAP_USER"),
        imap_password=_require("IMAP_PASSWORD"),
    )


@dataclass(frozen=True)
class AnalysisConfig:
    openrouter_api_key: str
    openrouter_model: str


def load_analysis_config() -> AnalysisConfig:
    return AnalysisConfig(
        openrouter_api_key=_require("OPENROUTER_API_KEY"),
        openrouter_model=_require("OPENROUTER_MODEL"),
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_config.py -v`
Expected: PASS (all config tests, old and new).

- [ ] **Step 5: Document the new env vars**

Append to `.env.example`:

```bash

# IMAP (read-only) — the FROM_EMAIL mailbox where replies land
IMAP_HOST=imap.yourdomain.de
IMAP_PORT=993
IMAP_USER=you@yourdomain.de
IMAP_PASSWORD=your_password_here

# OpenRouter — for `therapy analyze` (reply content analysis)
OPENROUTER_API_KEY=sk-or-your_key_here
OPENROUTER_MODEL=openai/gpt-4o-mini
```

- [ ] **Step 6: Commit**

```bash
git add therapy/config.py .env.example tests/test_config.py
git commit -m "feat: add IMAP and OpenRouter config loaders"
```

---

### Task 2: Store schema — migrations, responses table, contact_log column

**Files:**
- Modify: `therapy/store.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Consumes: existing `init_db`, `record`, `normalize_email`.
- Produces:
  - `record` gains a trailing param `sent_message_id: str | None = None`, persisted to `contact_log.sent_message_id`.
  - `init_db` additionally creates the `responses` table and adds `contact_log.sent_message_id TEXT` and `contact_log.response_status TEXT NOT NULL DEFAULT 'unchecked'` if missing (idempotent).
  - `sent_message_index(conn) -> dict[str, sqlite3.Row]` — maps lowercased `sent_message_id` → contact_log row (excludes nulls).
  - `contacted_index(conn) -> dict[str, sqlite3.Row]` — maps `email` → contact_log row.
  - `earliest_contacted_at(conn) -> datetime | None` — min `contacted_at` as aware UTC datetime.
  - `record_response(conn, *, contact_email, reply_message_id, folder, from_addr, subject, received_at, body_text, matched_via) -> bool` — `INSERT OR IGNORE` keyed on `reply_message_id`; returns True if a new row was inserted. `received_at` is an aware datetime stored as ISO-8601 text.
  - `recompute_response_statuses(conn) -> None` — set every contacted provider's `response_status` to `response_found` if it has ≥1 `responses` row, else `none_found`.
  - `mark_response_found(conn, email) -> None` — set one provider's `response_status` to `response_found` (used by capped runs).
  - `unanalyzed_responses(conn, limit: int | None = None) -> list[sqlite3.Row]` — `responses` rows with `analyzed_at IS NULL`, oldest first.
  - `store_analysis(conn, response_id: int, *, model: str, analysis_json: str, outcome, accepting_new_patients, appointment_offered, contact_method, phone_number, phone_call_times, waitlist, waitlist_estimate, decline_reason, requires_action, next_step, language, summary, relevant_excerpt, confidence) -> None`.
  - `search_responses(conn, *, outcome: str | None = None, search: str | None = None, unanalyzed: bool = False, limit: int | None = None) -> list[sqlite3.Row]`.
  - `count_response_status(conn, status: str) -> int`, `count_unanalyzed(conn) -> int`, `count_analyzed(conn) -> int`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_store.py`:

```python
import datetime as _dt


def _aware(year, month, day, hour=12):
    return _dt.datetime(year, month, day, hour, tzinfo=_dt.timezone.utc)


def test_init_db_adds_response_columns_and_table(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(contact_log)")}
    assert "sent_message_id" in cols
    assert "response_status" in cols
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "responses" in tables


def test_record_persists_sent_message_id(conn):
    store.record(conn, "a@b.de", "Name", 1, "sent", sent_message_id="<mid-1@x.de>")
    row = conn.execute("SELECT sent_message_id, response_status FROM contact_log WHERE email='a@b.de'").fetchone()
    assert row["sent_message_id"] == "<mid-1@x.de>"
    assert row["response_status"] == "unchecked"


def test_record_response_is_idempotent(conn):
    store.record(conn, "a@b.de", "Name", 1, "sent")
    kwargs = dict(
        contact_email="a@b.de", reply_message_id="<r1@x.de>", folder="INBOX",
        from_addr="a@b.de", subject="Re: Anfrage", received_at=_aware(2026, 6, 27),
        body_text="Wir haben leider keinen Platz.", matched_via="address",
    )
    assert store.record_response(conn, **kwargs) is True
    assert store.record_response(conn, **kwargs) is False
    count = conn.execute("SELECT COUNT(*) FROM responses").fetchone()[0]
    assert count == 1


def test_recompute_response_statuses(conn):
    store.record(conn, "has@b.de", "H", 1, "sent")
    store.record(conn, "none@b.de", "N", 2, "sent")
    store.record_response(
        conn, contact_email="has@b.de", reply_message_id="<r@x.de>", folder="INBOX",
        from_addr="has@b.de", subject="Re", received_at=_aware(2026, 6, 27),
        body_text="ja", matched_via="header",
    )
    store.recompute_response_statuses(conn)
    statuses = dict(conn.execute("SELECT email, response_status FROM contact_log"))
    assert statuses["has@b.de"] == "response_found"
    assert statuses["none@b.de"] == "none_found"


def test_store_analysis_and_search(conn):
    store.record(conn, "a@b.de", "Name", 1, "sent")
    store.record_response(
        conn, contact_email="a@b.de", reply_message_id="<r1@x.de>", folder="INBOX",
        from_addr="a@b.de", subject="Re", received_at=_aware(2026, 6, 27),
        body_text="Kein Platz, Warteliste 3 Monate.", matched_via="address",
    )
    rid = conn.execute("SELECT id FROM responses").fetchone()["id"]
    assert len(store.unanalyzed_responses(conn)) == 1
    store.store_analysis(
        conn, rid, model="m", analysis_json='{"outcome":"declined"}',
        outcome="declined", accepting_new_patients=False, appointment_offered=False,
        contact_method=None, phone_number=None, phone_call_times=None, waitlist=True,
        waitlist_estimate="ca. 3 Monate", decline_reason="keine Kapazitaet",
        requires_action=False, next_step=None, language="de",
        summary="Absage, kein freier Termin", relevant_excerpt="Kein Platz", confidence="high",
    )
    assert store.unanalyzed_responses(conn) == []
    assert store.count_analyzed(conn) == 1
    declined = store.search_responses(conn, outcome="declined")
    assert len(declined) == 1
    # body_text contains "Warteliste" but search covers metadata only (summary/from/subject/outcome).
    assert store.search_responses(conn, search="warteliste") == []  # not found: body not searched
    assert len(store.search_responses(conn, search="absage")) == 1  # summary match
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_store.py -k "response or sent_message or analysis" -v`
Expected: FAIL (missing columns / `AttributeError: module 'therapy.store' has no attribute 'record_response'`).

- [ ] **Step 3: Implement the schema and migration**

In `therapy/store.py`, add imports at the top (after existing imports):

```python
import datetime as dt
```

Add the responses DDL constant near the other `_CREATE_*` constants:

```python
_CREATE_RESPONSES = """
CREATE TABLE IF NOT EXISTS responses (
    id               INTEGER PRIMARY KEY,
    contact_email    TEXT NOT NULL,
    reply_message_id TEXT UNIQUE,
    folder           TEXT NOT NULL,
    from_addr        TEXT NOT NULL,
    subject          TEXT,
    received_at      TEXT NOT NULL,
    body_text        TEXT NOT NULL,
    matched_via      TEXT NOT NULL,
    checked_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    analyzed_at      DATETIME,
    model            TEXT,
    analysis_json    TEXT,
    outcome          TEXT,
    accepting_new_patients INTEGER,
    appointment_offered    INTEGER,
    contact_method   TEXT,
    phone_number     TEXT,
    phone_call_times TEXT,
    waitlist         INTEGER,
    waitlist_estimate TEXT,
    decline_reason   TEXT,
    requires_action  INTEGER,
    next_step        TEXT,
    language         TEXT,
    summary          TEXT,
    relevant_excerpt TEXT,
    confidence       TEXT
);
"""
```

Replace `init_db` with:

```python
def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(_CREATE_PROVIDERS)
    conn.execute(_CREATE_CONTACT_LOG)
    conn.execute(_CREATE_RESPONSES)
    _add_column_if_missing(conn, "contact_log", "sent_message_id", "sent_message_id TEXT")
    _add_column_if_missing(
        conn, "contact_log", "response_status",
        "response_status TEXT NOT NULL DEFAULT 'unchecked'",
    )
    conn.commit()
    return conn


def _add_column_if_missing(conn: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
    existing = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {ddl}")
```

> Note: also add `sent_message_id TEXT` and `response_status TEXT NOT NULL DEFAULT 'unchecked'` to the `_CREATE_CONTACT_LOG` statement so fresh databases get them directly; `_add_column_if_missing` then only fires for pre-existing databases.

Update `_CREATE_CONTACT_LOG` to include the two columns before `contacted_at`:

```python
_CREATE_CONTACT_LOG = """
CREATE TABLE IF NOT EXISTS contact_log (
    email           TEXT PRIMARY KEY,
    praxis_id       INTEGER,
    name            TEXT NOT NULL,
    status          TEXT NOT NULL,
    error_msg       TEXT,
    sent_message_id TEXT,
    response_status TEXT NOT NULL DEFAULT 'unchecked',
    contacted_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
```

- [ ] **Step 4: Implement `record` change and the new functions**

Replace `record` with:

```python
def record(
    conn: sqlite3.Connection,
    email: str,
    name: str,
    praxis_id: int,
    status: str,
    error_msg: str | None = None,
    sent_message_id: str | None = None,
) -> None:
    conn.execute(
        """INSERT INTO contact_log
           (email, praxis_id, name, status, error_msg, sent_message_id, contacted_at)
           VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
           ON CONFLICT(email) DO UPDATE SET
             praxis_id=excluded.praxis_id, name=excluded.name, status=excluded.status,
             error_msg=excluded.error_msg,
             sent_message_id=COALESCE(excluded.sent_message_id, contact_log.sent_message_id),
             contacted_at=CURRENT_TIMESTAMP""",
        (normalize_email(email), praxis_id, name, status, error_msg, sent_message_id),
    )
    conn.commit()
```

> The `ON CONFLICT` upsert (replacing the old `INSERT OR REPLACE`) preserves `response_status` and an already-stored `sent_message_id` if a later non-message-id write occurs.

Add the new functions at the end of the module:

```python
def _parse_sqlite_utc(value: str) -> dt.datetime:
    """Parse a SQLite CURRENT_TIMESTAMP ('YYYY-MM-DD HH:MM:SS', UTC) as aware UTC."""
    return dt.datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)


def sent_message_index(conn: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    rows = conn.execute(
        "SELECT * FROM contact_log WHERE sent_message_id IS NOT NULL"
    ).fetchall()
    return {r["sent_message_id"].strip().lower(): r for r in rows}


def contacted_index(conn: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    rows = conn.execute("SELECT * FROM contact_log").fetchall()
    return {r["email"]: r for r in rows}


def earliest_contacted_at(conn: sqlite3.Connection) -> dt.datetime | None:
    row = conn.execute("SELECT MIN(contacted_at) AS m FROM contact_log").fetchone()
    if row is None or row["m"] is None:
        return None
    return _parse_sqlite_utc(row["m"])


def record_response(
    conn: sqlite3.Connection,
    *,
    contact_email: str,
    reply_message_id: str | None,
    folder: str,
    from_addr: str,
    subject: str | None,
    received_at: dt.datetime,
    body_text: str,
    matched_via: str,
) -> bool:
    cur = conn.execute(
        """INSERT OR IGNORE INTO responses
           (contact_email, reply_message_id, folder, from_addr, subject,
            received_at, body_text, matched_via)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            normalize_email(contact_email), reply_message_id, folder, from_addr,
            subject, received_at.isoformat(), body_text, matched_via,
        ),
    )
    conn.commit()
    return cur.rowcount > 0


def recompute_response_statuses(conn: sqlite3.Connection) -> None:
    conn.execute(
        """UPDATE contact_log SET response_status = CASE
             WHEN EXISTS (SELECT 1 FROM responses r WHERE r.contact_email = contact_log.email)
             THEN 'response_found' ELSE 'none_found' END"""
    )
    conn.commit()


def mark_response_found(conn: sqlite3.Connection, email: str) -> None:
    conn.execute(
        "UPDATE contact_log SET response_status='response_found' WHERE email=?",
        (normalize_email(email),),
    )
    conn.commit()


def unanalyzed_responses(
    conn: sqlite3.Connection, limit: int | None = None
) -> list[sqlite3.Row]:
    sql = "SELECT * FROM responses WHERE analyzed_at IS NULL ORDER BY received_at ASC, id ASC"
    params: list[object] = []
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    return conn.execute(sql, params).fetchall()


def store_analysis(
    conn: sqlite3.Connection,
    response_id: int,
    *,
    model: str,
    analysis_json: str,
    outcome: str,
    accepting_new_patients: bool | None,
    appointment_offered: bool,
    contact_method: str | None,
    phone_number: str | None,
    phone_call_times: str | None,
    waitlist: bool,
    waitlist_estimate: str | None,
    decline_reason: str | None,
    requires_action: bool,
    next_step: str | None,
    language: str,
    summary: str,
    relevant_excerpt: str,
    confidence: str,
) -> None:
    conn.execute(
        """UPDATE responses SET
             analyzed_at=CURRENT_TIMESTAMP, model=?, analysis_json=?, outcome=?,
             accepting_new_patients=?, appointment_offered=?, contact_method=?,
             phone_number=?, phone_call_times=?, waitlist=?, waitlist_estimate=?,
             decline_reason=?, requires_action=?, next_step=?, language=?,
             summary=?, relevant_excerpt=?, confidence=?
           WHERE id=?""",
        (
            model, analysis_json, outcome,
            _as_int(accepting_new_patients), int(appointment_offered), contact_method,
            phone_number, phone_call_times, int(waitlist), waitlist_estimate,
            decline_reason, int(requires_action), next_step, language,
            summary, relevant_excerpt, confidence, response_id,
        ),
    )
    conn.commit()


def _as_int(value: bool | None) -> int | None:
    return None if value is None else int(value)


def search_responses(
    conn: sqlite3.Connection,
    *,
    outcome: str | None = None,
    search: str | None = None,
    unanalyzed: bool = False,
    limit: int | None = None,
) -> list[sqlite3.Row]:
    """Stored replies, newest first. ``search`` matches from_addr/subject/summary/outcome."""
    sql = "SELECT * FROM responses"
    clauses: list[str] = []
    params: list[object] = []
    if outcome is not None:
        clauses.append("outcome = ?")
        params.append(outcome)
    if unanalyzed:
        clauses.append("analyzed_at IS NULL")
    if search:
        needle = f"%{search.lower()}%"
        clauses.append(
            "(LOWER(from_addr) LIKE ? OR LOWER(IFNULL(subject,'')) LIKE ? "
            "OR LOWER(IFNULL(summary,'')) LIKE ? OR LOWER(IFNULL(outcome,'')) LIKE ?)"
        )
        params.extend([needle, needle, needle, needle])
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY received_at DESC, id DESC"
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    return conn.execute(sql, params).fetchall()


def count_response_status(conn: sqlite3.Connection, status: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM contact_log WHERE response_status=?", (status,)
    ).fetchone()[0]


def count_unanalyzed(conn: sqlite3.Connection) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM responses WHERE analyzed_at IS NULL"
    ).fetchone()[0]


def count_analyzed(conn: sqlite3.Connection) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM responses WHERE analyzed_at IS NOT NULL"
    ).fetchone()[0]
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/test_store.py -v`
Expected: PASS (existing store tests plus the new ones). The existing `test_init_db_creates_both_tables` still passes since both tables remain.

- [ ] **Step 6: Commit**

```bash
git add therapy/store.py tests/test_store.py
git commit -m "feat: responses table, response-status rollup, and store helpers"
```

---

### Task 3: Persist the sent Message-ID through the send path

**Files:**
- Modify: `therapy/mailer.py:32-51`
- Modify: `therapy/runner.py:79-167`
- Test: `tests/test_mailer.py`, `tests/test_runner.py`

**Interfaces:**
- Consumes: `store.record(..., sent_message_id=...)` from Task 2.
- Produces: `send_with_retry(...) -> tuple[smtplib.SMTP, str]` returning `(active_connection, message_id)`.

- [ ] **Step 1: Write the failing test**

In `tests/test_mailer.py`, find the existing `test_send_with_retry_sends_message` and the other `send_with_retry` tests. Add this test (and expect to adjust existing ones in Step 3):

```python
def test_send_with_retry_returns_message_id(config):
    smtp = MagicMock()
    returned, message_id = send_with_retry(smtp, config, "to@test.de", "body")
    assert returned is smtp
    assert message_id.startswith("<") and "@" in message_id
    sent_msg = smtp.send_message.call_args[0][0]
    assert sent_msg["Message-ID"] == message_id
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_mailer.py::test_send_with_retry_returns_message_id -v`
Expected: FAIL (`cannot unpack non-iterable` / returns a bare SMTP).

- [ ] **Step 3: Implement the mailer change**

Replace `send_with_retry` in `therapy/mailer.py` with:

```python
def send_with_retry(
    smtp: smtplib.SMTP, config: Config, to_email: str, body: str
) -> tuple[smtplib.SMTP, str]:
    """Send email, reconnecting once on a dropped connection.

    Returns ``(active_smtp_connection, message_id)`` — the message's ``Message-ID`` is
    captured so callers can persist it for later reply matching. See module docstring on
    why application-level SMTP errors are deliberately not caught here.
    """
    msg = build_message(config, to_email, body)
    message_id = msg["Message-ID"]
    try:
        smtp.send_message(msg)
    except (smtplib.SMTPServerDisconnected, ConnectionError, TimeoutError):
        smtp = connect(config)
        smtp.send_message(msg)
    return smtp, message_id
```

- [ ] **Step 4: Update existing call sites in `runner.py`**

In `therapy/runner.py`, in `_run_test` change:

```python
        smtp = send_with_retry(smtp, config, test_email, body)
```
to:
```python
        smtp, _ = send_with_retry(smtp, config, test_email, body)
```

In `_run_live`, change the send + record block:

```python
                    body = render(template, provider.salutation)
                    smtp = send_with_retry(smtp, config, provider.email, body)
                    elapsed = time.monotonic() - t0
                    record(conn, provider.email, provider.name, provider.praxis_id, "sent")
```
to:
```python
                    body = render(template, provider.salutation)
                    smtp, message_id = send_with_retry(smtp, config, provider.email, body)
                    elapsed = time.monotonic() - t0
                    record(conn, provider.email, provider.name, provider.praxis_id,
                           "sent", sent_message_id=message_id)
```

- [ ] **Step 5: Update existing mailer/runner tests for the new return type**

In `tests/test_mailer.py`, any existing test that calls `send_with_retry` and uses its return value or asserts on the bare connection must unpack the tuple. Update each such call to:

```python
    result, _message_id = send_with_retry(smtp, config, "to@test.de", "body")
```

and assert on `result` where the test previously asserted on the returned connection. (Tests that ignore the return value need no change.)

In `tests/test_runner.py`, if any test patches or asserts the live-send path records a row, add an assertion that `sent_message_id` is stored, e.g. after a live run:

```python
    row = conn.execute("SELECT sent_message_id FROM contact_log WHERE status='sent'").fetchone()
    assert row["sent_message_id"] is not None
```

(Only add this if `tests/test_runner.py` already exercises a live send with a mocked SMTP whose `send_with_retry`/`connect` are patched. If the existing mocks make `send_with_retry` return a bare `MagicMock`, update that mock to return a 2-tuple `(mock_smtp, "<mid@test>")`.)

- [ ] **Step 6: Run the full suite to verify green**

Run: `uv run pytest tests/test_mailer.py tests/test_runner.py -v`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add therapy/mailer.py therapy/runner.py tests/test_mailer.py tests/test_runner.py
git commit -m "feat: capture and persist sent Message-ID for reply matching"
```

---

### Task 4: Read-only IMAP reader

**Files:**
- Create: `therapy/imap_reader.py`
- Test: `tests/test_imap_reader.py`

**Interfaces:**
- Consumes: `ImapConfig` from Task 1.
- Produces:
  - `@dataclass(frozen=True) class FetchedMessage` with fields `folder: str`, `message_id: str | None`, `in_reply_to: str | None`, `references: list[str]`, `from_addr: str`, `subject: str`, `internaldate: datetime` (aware), `body_text: str`.
  - `class ImapReader` — context manager. `__init__(self, config: ImapConfig, imap=None)` (inject `imap` for tests). `folders() -> list[str]` (LIST minus Sent/Drafts). `search_since(folder: str, since: date) -> list[FetchedMessage]`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_imap_reader.py`:

```python
import datetime as dt
import pytest

from therapy.config import ImapConfig
from therapy.imap_reader import ImapReader, FetchedMessage


@pytest.fixture
def config():
    return ImapConfig("imap.test.de", 993, "user@test.de", "secret")


RAW = (
    b"From: Praxis Mueller <praxis@mueller.de>\r\n"
    b"To: user@test.de\r\n"
    b"Subject: Re: Anfrage Therapieplatz\r\n"
    b"Message-ID: <reply-1@mueller.de>\r\n"
    b"In-Reply-To: <our-1@test.de>\r\n"
    b"References: <our-1@test.de>\r\n"
    b"Content-Type: text/plain; charset=utf-8\r\n"
    b"\r\n"
    b"Leider haben wir keinen freien Platz.\r\n"
)


class FakeIMAP:
    """Minimal read-only IMAP stub. Any mutation verb raises, encoding no-data-loss."""

    def __init__(self):
        self.examined = []

    def login(self, user, password):
        return ("OK", [b"LOGIN completed"])

    def list(self):
        return ("OK", [
            b'(\\HasNoChildren) "/" "INBOX"',
            b'(\\Junk \\HasNoChildren) "/" "Spam"',
            b'(\\Sent \\HasNoChildren) "/" "Sent"',
            b'(\\Drafts \\HasNoChildren) "/" "Drafts"',
        ])

    def examine(self, folder):
        self.examined.append(folder)
        return ("OK", [b"1"])

    def search(self, charset, *criteria):
        return ("OK", [b"1"]) if self.examined and self.examined[-1] == "INBOX" else ("OK", [b""])

    def fetch(self, num, spec):
        assert "PEEK" in spec, "must not mark mail as read"
        return ("OK", [
            (b'1 (INTERNALDATE "27-Jun-2026 09:30:00 +0000" BODY[] {%d}' % len(RAW), RAW),
            b")",
        ])

    def logout(self):
        return ("BYE", [b"logout"])

    # Mutation verbs must never be called.
    def store(self, *a, **k): raise AssertionError("STORE called")
    def copy(self, *a, **k): raise AssertionError("COPY called")
    def expunge(self, *a, **k): raise AssertionError("EXPUNGE called")
    def append(self, *a, **k): raise AssertionError("APPEND called")
    def select(self, *a, **k): raise AssertionError("SELECT (writable) called")


def test_folders_excludes_sent_and_drafts(config):
    with ImapReader(config, imap=FakeIMAP()) as reader:
        folders = reader.folders()
    assert "INBOX" in folders
    assert "Spam" in folders
    assert "Sent" not in folders
    assert "Drafts" not in folders


def test_search_since_parses_message(config):
    with ImapReader(config, imap=FakeIMAP()) as reader:
        msgs = reader.search_since("INBOX", dt.date(2026, 6, 1))
    assert len(msgs) == 1
    m = msgs[0]
    assert isinstance(m, FetchedMessage)
    assert m.message_id == "<reply-1@mueller.de>"
    assert m.in_reply_to == "<our-1@test.de>"
    assert m.references == ["<our-1@test.de>"]
    assert m.from_addr == "praxis@mueller.de"
    assert m.subject == "Re: Anfrage Therapieplatz"
    assert m.internaldate == dt.datetime(2026, 6, 27, 9, 30, tzinfo=dt.timezone.utc)
    assert "keinen freien Platz" in m.body_text


def test_search_empty_folder_returns_nothing(config):
    with ImapReader(config, imap=FakeIMAP()) as reader:
        assert reader.search_since("Spam", dt.date(2026, 6, 1)) == []
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_imap_reader.py -v`
Expected: FAIL (`ModuleNotFoundError: therapy.imap_reader`).

- [ ] **Step 3: Implement the reader**

Create `therapy/imap_reader.py`:

```python
from __future__ import annotations

import datetime as dt
import email
import imaplib
import re
from dataclasses import dataclass
from email.header import decode_header, make_header
from email.message import Message
from email.utils import getaddresses

from therapy.config import ImapConfig

# Folders to skip: our own outgoing copies share the reply threading headers.
_SKIP_FLAGS = {"\\Sent", "\\Drafts"}
_SKIP_NAMES = {"sent", "drafts", "gesendet", "entwürfe", "entwuerfe"}

_INTERNALDATE_RE = re.compile(rb'INTERNALDATE "([^"]+)"')
_LIST_RE = re.compile(rb'\((?P<flags>[^)]*)\) "[^"]*" (?P<name>.+)$')


@dataclass(frozen=True)
class FetchedMessage:
    folder: str
    message_id: str | None
    in_reply_to: str | None
    references: list[str]
    from_addr: str
    subject: str
    internaldate: dt.datetime
    body_text: str


class ImapReader:
    """Read-only IMAP client. Opens folders with EXAMINE and fetches with BODY.PEEK[];
    issues no STORE/APPEND/COPY/MOVE/DELETE/EXPUNGE — mailbox mutation is impossible."""

    def __init__(self, config: ImapConfig, imap: imaplib.IMAP4 | None = None) -> None:
        self._config = config
        self._imap = imap

    def __enter__(self) -> ImapReader:
        if self._imap is None:
            self._imap = imaplib.IMAP4_SSL(self._config.imap_host, self._config.imap_port)
        self._imap.login(self._config.imap_user, self._config.imap_password)
        return self

    def __exit__(self, *exc: object) -> None:
        try:
            self._imap.logout()
        except Exception:
            pass

    def folders(self) -> list[str]:
        typ, data = self._imap.list()
        if typ != "OK":
            return []
        names: list[str] = []
        for raw in data:
            if raw is None:
                continue
            match = _LIST_RE.match(raw if isinstance(raw, bytes) else bytes(raw))
            if not match:
                continue
            flags = {f.decode() for f in match.group("flags").split()}
            name = _unquote(match.group("name").decode(errors="replace"))
            if flags & _SKIP_FLAGS or name.lower() in _SKIP_NAMES:
                continue
            names.append(name)
        return names

    def search_since(self, folder: str, since: dt.date) -> list[FetchedMessage]:
        typ, _ = self._imap.examine(folder)  # read-only SELECT
        if typ != "OK":
            return []
        since_str = since.strftime("%d-%b-%Y")
        typ, data = self._imap.search(None, "SINCE", since_str)
        if typ != "OK" or not data or not data[0]:
            return []
        out: list[FetchedMessage] = []
        for num in data[0].split():
            typ, fetched = self._imap.fetch(num, "(INTERNALDATE BODY.PEEK[])")
            if typ != "OK":
                continue
            parsed = _parse_fetch(folder, fetched)
            if parsed is not None:
                out.append(parsed)
        return out


def _unquote(value: str) -> str:
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value


def _parse_fetch(folder: str, fetched: list) -> FetchedMessage | None:
    raw_bytes: bytes | None = None
    meta: bytes = b""
    for part in fetched:
        if isinstance(part, tuple):
            meta = part[0] or b""
            raw_bytes = part[1]
            break
    if raw_bytes is None:
        return None
    msg = email.message_from_bytes(raw_bytes)
    idate = _parse_internaldate(meta)
    if idate is None:
        return None
    return FetchedMessage(
        folder=folder,
        message_id=_clean(msg.get("Message-ID")),
        in_reply_to=_clean(msg.get("In-Reply-To")),
        references=_split_refs(msg.get("References")),
        from_addr=_first_address(msg.get("From", "")),
        subject=_decode(msg.get("Subject", "")),
        internaldate=idate,
        body_text=_extract_text(msg),
    )


def _parse_internaldate(meta: bytes) -> dt.datetime | None:
    match = _INTERNALDATE_RE.search(meta)
    if not match:
        return None
    try:
        parsed = dt.datetime.strptime(match.group(1).decode(), "%d-%b-%Y %H:%M:%S %z")
    except ValueError:
        return None  # malformed date: skip the message rather than crash the run
    return parsed.astimezone(dt.timezone.utc)


def _clean(value: str | None) -> str | None:
    return value.strip() if value else None


def _split_refs(value: str | None) -> list[str]:
    if not value:
        return []
    return [tok for tok in value.split() if tok.startswith("<")]


def _decode(value: str) -> str:
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


def _first_address(value: str) -> str:
    addrs = getaddresses([value])
    return addrs[0][1].lower() if addrs else ""


def _extract_text(msg: Message) -> str:
    """Prefer text/plain; fall back to a crude HTML-to-text strip."""
    if msg.is_multipart():
        plain = _find_part(msg, "text/plain")
        if plain is not None:
            return plain
        html = _find_part(msg, "text/html")
        if html is not None:
            return _strip_html(html)
        return ""
    payload = _payload_text(msg)
    if msg.get_content_type() == "text/html":
        return _strip_html(payload)
    return payload


def _find_part(msg: Message, content_type: str) -> str | None:
    for part in msg.walk():
        if part.get_content_type() == content_type and not part.get_filename():
            return _payload_text(part)
    return None


def _payload_text(part: Message) -> str:
    payload = part.get_payload(decode=True)
    if payload is None:
        return ""
    charset = part.get_content_charset() or "utf-8"
    try:
        return payload.decode(charset, errors="replace")
    except LookupError:
        return payload.decode("utf-8", errors="replace")


def _strip_html(html: str) -> str:
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_imap_reader.py -v`
Expected: PASS (all four tests, including the no-mutation guarantee implicit in `FakeIMAP`).

- [ ] **Step 5: Commit**

```bash
git add therapy/imap_reader.py tests/test_imap_reader.py
git commit -m "feat: read-only IMAP reader (EXAMINE + BODY.PEEK, no mutation)"
```

---

### Task 5: Reply matching + CHECK orchestration

**Files:**
- Create: `therapy/responses.py`
- Test: `tests/test_responses.py`

**Interfaces:**
- Consumes: `ImapReader`/`FetchedMessage` (Task 4); `store.sent_message_index`, `store.contacted_index`, `store.earliest_contacted_at`, `store.record_response`, `store.recompute_response_statuses`, `store.mark_response_found` (Task 2).
- Produces:
  - `@dataclass class CheckResult` with int fields `scanned`, `matched`, `new`, `skipped_before_send`, defaulting to 0.
  - `match_message(msg: FetchedMessage, sent_index: dict[str, sqlite3.Row], contacted: dict[str, sqlite3.Row]) -> tuple[sqlite3.Row, str] | None` — returns `(contact_row, matched_via)` or `None`.
  - `check(conn, reader: ImapReader, *, limit: int | None = None, dry_run: bool = False, echo=print) -> CheckResult`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_responses.py`:

```python
import datetime as dt
import pytest

from therapy import store, responses
from therapy.imap_reader import FetchedMessage


@pytest.fixture
def conn(tmp_path):
    c = store.init_db(str(tmp_path / "outreach.db"))
    yield c
    c.close()


def _msg(**over):
    base = dict(
        folder="INBOX", message_id="<r@x.de>", in_reply_to=None, references=[],
        from_addr="praxis@x.de", subject="Re: Anfrage",
        internaldate=dt.datetime(2026, 6, 27, 9, 0, tzinfo=dt.timezone.utc),
        body_text="Antwort",
    )
    base.update(over)
    return FetchedMessage(**base)


class FakeReader:
    def __init__(self, by_folder):
        self._by_folder = by_folder
    def folders(self):
        return list(self._by_folder)
    def search_since(self, folder, since):
        return self._by_folder.get(folder, [])


def _seed_sent(conn, email, praxis_id, message_id=None):
    store.record(conn, email, "Name", praxis_id, "sent", sent_message_id=message_id)
    # Force contacted_at into the past so 'after send' gating is meaningful.
    conn.execute(
        "UPDATE contact_log SET contacted_at='2026-06-20 08:00:00' WHERE email=?",
        (store.normalize_email(email),),
    )
    conn.commit()


def test_match_by_header(conn):
    _seed_sent(conn, "praxis@x.de", 1, message_id="<our-1@test.de>")
    sent_index = store.sent_message_index(conn)
    contacted = store.contacted_index(conn)
    msg = _msg(from_addr="someoneelse@y.de", in_reply_to="<our-1@test.de>")
    row, via = responses.match_message(msg, sent_index, contacted)
    assert row["email"] == "praxis@x.de"
    assert via == "header"


def test_match_by_address_fallback(conn):
    _seed_sent(conn, "praxis@x.de", 1)
    sent_index = store.sent_message_index(conn)
    contacted = store.contacted_index(conn)
    row, via = responses.match_message(_msg(from_addr="Praxis@X.de"), sent_index, contacted)
    assert row["email"] == "praxis@x.de"
    assert via == "address"


def test_no_match_returns_none(conn):
    _seed_sent(conn, "praxis@x.de", 1)
    sent_index = store.sent_message_index(conn)
    contacted = store.contacted_index(conn)
    assert responses.match_message(_msg(from_addr="stranger@z.de"), sent_index, contacted) is None


def test_check_stores_match_and_gates_old_mail(conn):
    _seed_sent(conn, "praxis@x.de", 1, message_id="<our-1@test.de>")
    after = _msg(message_id="<after@x.de>", in_reply_to="<our-1@test.de>",
                 internaldate=dt.datetime(2026, 6, 26, tzinfo=dt.timezone.utc))
    before = _msg(message_id="<before@x.de>", from_addr="praxis@x.de",
                  internaldate=dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc))
    reader = FakeReader({"INBOX": [after, before]})
    result = responses.check(conn, reader, echo=lambda *a, **k: None)
    assert result.matched == 1
    assert result.new == 1
    assert result.skipped_before_send == 1
    rows = store.search_responses(conn)
    assert len(rows) == 1
    assert rows[0]["reply_message_id"] == "<after@x.de>"
    assert dict(store.contacted_index(conn))["praxis@x.de"]["response_status"] == "response_found"


def test_check_dry_run_writes_nothing(conn):
    _seed_sent(conn, "praxis@x.de", 1, message_id="<our-1@test.de>")
    msg = _msg(message_id="<after@x.de>", in_reply_to="<our-1@test.de>")
    reader = FakeReader({"INBOX": [msg]})
    result = responses.check(conn, reader, dry_run=True, echo=lambda *a, **k: None)
    assert result.matched == 1
    assert store.search_responses(conn) == []
    assert store.contacted_index(conn)["praxis@x.de"]["response_status"] == "unchecked"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_responses.py -v`
Expected: FAIL (`ModuleNotFoundError: therapy.responses`).

- [ ] **Step 3: Implement the orchestration**

Create `therapy/responses.py`:

```python
from __future__ import annotations

import datetime as dt
import hashlib
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass

from therapy import store
from therapy.imap_reader import FetchedMessage, ImapReader


@dataclass
class CheckResult:
    scanned: int = 0
    matched: int = 0
    new: int = 0
    skipped_before_send: int = 0


def _reply_key(msg: FetchedMessage) -> str:
    """Stable idempotency key for a reply. Uses the Message-ID when present; otherwise a
    deterministic synthetic id derived from sender, receive time, subject, and body (folder
    excluded so the same physical message in two folders dedupes), so re-running CHECK never
    stores the same header-less reply twice."""
    if msg.message_id:
        return msg.message_id
    raw = "\x00".join([msg.from_addr, msg.internaldate.isoformat(), msg.subject or "", msg.body_text])
    digest = hashlib.sha1(raw.encode("utf-8", errors="replace")).hexdigest()
    return f"<synthetic-{digest}@therapy.local>"


def match_message(
    msg: FetchedMessage,
    sent_index: dict[str, sqlite3.Row],
    contacted: dict[str, sqlite3.Row],
) -> tuple[sqlite3.Row, str] | None:
    """Match a fetched mail to a contacted provider: threading header first, sender second."""
    candidates = [msg.in_reply_to, *msg.references] if msg.in_reply_to else list(msg.references)
    for ref in candidates:
        if ref and ref.strip().lower() in sent_index:
            return sent_index[ref.strip().lower()], "header"
    sender = msg.from_addr.strip().lower()
    if sender in contacted:
        return contacted[sender], "address"
    return None


def check(
    conn: sqlite3.Connection,
    reader: ImapReader,
    *,
    limit: int | None = None,
    dry_run: bool = False,
    echo: Callable[..., None] = print,
) -> CheckResult:
    """Scan folders read-only, match replies, and (unless dry-run) store them.

    A non-capped, non-dry-run scan recomputes every contacted provider's response_status.
    A ``--limit`` run is a spot check: it only promotes matched providers to
    'response_found' and never downgrades others to 'none_found'.
    """
    result = CheckResult()
    sent_index = store.sent_message_index(conn)
    contacted = store.contacted_index(conn)
    earliest = store.earliest_contacted_at(conn)
    if earliest is None:
        echo("No contacted providers yet — nothing to check.")
        return result
    since = (earliest - dt.timedelta(days=1)).date()

    for folder in reader.folders():
        if limit is not None and result.scanned >= limit:
            break
        try:
            messages = reader.search_since(folder, since)
        except Exception as e:  # one bad folder must not sink the whole scan
            echo(f"  WARN: skipped folder {folder}: {e}")
            continue
        for msg in messages:
            if limit is not None and result.scanned >= limit:
                break
            result.scanned += 1
            matched = match_message(msg, sent_index, contacted)
            if matched is None:
                continue
            contact_row, via = matched
            contacted_at = store._parse_sqlite_utc(contact_row["contacted_at"])
            if msg.internaldate <= contacted_at:
                result.skipped_before_send += 1
                continue
            result.matched += 1
            echo(f"  MATCH [{via}] {msg.folder}: {msg.from_addr} -> "
                 f"{contact_row['email']} ({msg.subject})")
            if dry_run:
                continue
            inserted = store.record_response(
                conn,
                contact_email=contact_row["email"],
                reply_message_id=_reply_key(msg),
                folder=msg.folder,
                from_addr=msg.from_addr,
                subject=msg.subject,
                received_at=msg.internaldate,
                body_text=msg.body_text,
                matched_via=via,
            )
            if inserted:
                result.new += 1
            if limit is not None:
                store.mark_response_found(conn, contact_row["email"])

    if not dry_run and limit is None:
        store.recompute_response_statuses(conn)
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_responses.py -v`
Expected: PASS (all six tests).

- [ ] **Step 5: Commit**

```bash
git add therapy/responses.py tests/test_responses.py
git commit -m "feat: reply matching and read-only CHECK orchestration"
```

---

### Task 6: LLM analysis module

**Files:**
- Create: `therapy/analysis.py`
- Test: `tests/test_analysis.py`

**Interfaces:**
- Consumes: `AnalysisConfig` (Task 1).
- Produces:
  - `class ResponseAnalysis(BaseModel)` — the full extraction schema (fields per Global plan/spec).
  - `RESPONSE_SCHEMA: dict` — the strict JSON schema sent to OpenRouter.
  - `build_client(config: AnalysisConfig) -> OpenAI` — OpenAI SDK pointed at OpenRouter.
  - `analyze(client, model: str, body_text: str) -> ResponseAnalysis` — one structured call with privacy `extra_body`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_analysis.py`:

```python
import json
from unittest.mock import MagicMock

import pytest

from therapy.analysis import ResponseAnalysis, analyze, RESPONSE_SCHEMA


_VALID = {
    "outcome": "declined", "accepting_new_patients": False, "appointment_offered": False,
    "contact_method": "phone", "phone_number": "030 123456",
    "phone_call_times": "Mo/Mi 8-9 Uhr", "waitlist": True, "waitlist_estimate": "ca. 3 Monate",
    "decline_reason": "keine Kapazitaet", "requires_action": True,
    "next_step": "anrufen", "language": "de", "summary": "Absage mit Warteliste.",
    "relevant_excerpt": "Kein Platz frei.", "confidence": "high",
}


def _fake_client(content):
    client = MagicMock()
    message = MagicMock()
    message.content = content
    choice = MagicMock()
    choice.message = message
    client.chat.completions.create.return_value = MagicMock(choices=[choice])
    return client


def test_analyze_parses_valid_json():
    client = _fake_client(json.dumps(_VALID))
    result = analyze(client, "openai/gpt-4o-mini", "Leider kein Platz.")
    assert isinstance(result, ResponseAnalysis)
    assert result.outcome == "declined"
    assert result.phone_number == "030 123456"
    assert result.waitlist is True


def test_analyze_enforces_privacy_routing():
    client = _fake_client(json.dumps(_VALID))
    analyze(client, "openai/gpt-4o-mini", "body")
    kwargs = client.chat.completions.create.call_args.kwargs
    assert kwargs["extra_body"]["provider"]["zdr"] is True
    assert kwargs["extra_body"]["provider"]["data_collection"] == "deny"
    assert kwargs["response_format"]["type"] == "json_schema"
    assert kwargs["response_format"]["json_schema"]["strict"] is True


def test_analyze_rejects_malformed_json():
    client = _fake_client("not json at all")
    with pytest.raises(ValueError):
        analyze(client, "openai/gpt-4o-mini", "body")


def test_schema_is_strict_and_closed():
    assert RESPONSE_SCHEMA["additionalProperties"] is False
    assert set(RESPONSE_SCHEMA["required"]) == set(RESPONSE_SCHEMA["properties"])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest tests/test_analysis.py -v`
Expected: FAIL (`ModuleNotFoundError: therapy.analysis`).

- [ ] **Step 3: Implement the analysis module**

Create `therapy/analysis.py`:

```python
from __future__ import annotations

import json
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel, ValidationError

from therapy.config import AnalysisConfig

_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

Outcome = Literal[
    "accepted", "appointment_offered", "waitlist", "declined",
    "phone_only", "info_requested", "auto_reply", "unclear",
]
ContactMethod = Literal["email", "phone", "online_form"]
Confidence = Literal["low", "medium", "high"]


class ResponseAnalysis(BaseModel):
    outcome: Outcome
    accepting_new_patients: bool | None
    appointment_offered: bool
    contact_method: ContactMethod | None
    phone_number: str | None
    phone_call_times: str | None
    waitlist: bool
    waitlist_estimate: str | None
    decline_reason: str | None
    requires_action: bool
    next_step: str | None
    language: str
    summary: str
    relevant_excerpt: str
    confidence: Confidence


def _nullable(type_: str, **extra: object) -> dict:
    return {"type": [type_, "null"], **extra}


# Hand-written strict schema: every property required, additionalProperties false,
# nullables expressed as ["<type>", "null"] — matches OpenRouter strict json_schema rules.
RESPONSE_SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "outcome": {"type": "string", "enum": list(Outcome.__args__)},
        "accepting_new_patients": _nullable("boolean"),
        "appointment_offered": {"type": "boolean"},
        "contact_method": {
            "type": ["string", "null"], "enum": [*ContactMethod.__args__, None]
        },
        "phone_number": _nullable("string"),
        "phone_call_times": _nullable("string"),
        "waitlist": {"type": "boolean"},
        "waitlist_estimate": _nullable("string"),
        "decline_reason": _nullable("string"),
        "requires_action": {"type": "boolean"},
        "next_step": _nullable("string"),
        "language": {"type": "string"},
        "summary": {"type": "string"},
        "relevant_excerpt": {"type": "string"},
        "confidence": {"type": "string", "enum": list(Confidence.__args__)},
    },
    "required": [
        "outcome", "accepting_new_patients", "appointment_offered", "contact_method",
        "phone_number", "phone_call_times", "waitlist", "waitlist_estimate",
        "decline_reason", "requires_action", "next_step", "language", "summary",
        "relevant_excerpt", "confidence",
    ],
}

_SYSTEM_PROMPT = (
    "You extract structured data from a reply email sent by a German psychotherapy "
    "practice (Psychotherapeut/Praxis) to a patient asking for a therapy placement. "
    "Read the email and fill every field. Extract only what the email actually states; "
    "when something is not stated, use null (or 'unclear' for outcome). Do not invent "
    "phone numbers, times, or reasons. Keep summary and relevant_excerpt faithful to the "
    "original wording (the excerpt must be a verbatim quote). Respond with JSON only."
)


def build_client(config: AnalysisConfig) -> OpenAI:
    return OpenAI(base_url=_OPENROUTER_BASE_URL, api_key=config.openrouter_api_key)


def analyze(client: OpenAI, model: str, body_text: str) -> ResponseAnalysis:
    """Send a reply body to OpenRouter and return validated structured analysis.

    Privacy: routes only to zero-data-retention, non-collecting providers. Raises
    ``ValueError`` if the model returns malformed or schema-invalid JSON.
    """
    completion = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {"role": "user", "content": body_text},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "response_analysis",
                "strict": True,
                "schema": RESPONSE_SCHEMA,
            },
        },
        extra_body={"provider": {"zdr": True, "data_collection": "deny"}},
    )
    content = completion.choices[0].message.content
    try:
        return ResponseAnalysis.model_validate_json(content)
    except (ValidationError, json.JSONDecodeError, TypeError) as e:
        raise ValueError(f"LLM returned invalid analysis JSON: {e}") from e
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_analysis.py -v`
Expected: PASS (all four tests).

- [ ] **Step 5: Commit**

```bash
git add therapy/analysis.py tests/test_analysis.py
git commit -m "feat: OpenRouter LLM analysis with strict schema and ZDR routing"
```

---

### Task 7: `therapy check` command

**Files:**
- Create: `therapy/cli/check.py`
- Modify: `therapy/cli/__init__.py`
- Test: `tests/cli/test_check.py`

**Interfaces:**
- Consumes: `load_imap_config` (Task 1), `ImapReader` (Task 4), `responses.check` (Task 5), `store.init_db`.
- Produces: Click command `check` registered on the `cli` group.

- [ ] **Step 1: Write the failing test**

Check the existing CLI test style first: `ls tests/cli && sed -n '1,40p' tests/cli/test_*.py | head -60`. Mirror it. Create `tests/cli/test_check.py`:

```python
from unittest.mock import patch, MagicMock

from click.testing import CliRunner

from therapy.cli.check import check


def test_check_invokes_reader_and_orchestrator(tmp_path):
    db = str(tmp_path / "outreach.db")
    runner = CliRunner()
    with patch("therapy.cli.check.load_imap_config") as cfg, \
         patch("therapy.cli.check.ImapReader") as reader_cls, \
         patch("therapy.cli.check.run_check") as run_check:
        cfg.return_value = MagicMock()
        reader_cls.return_value.__enter__.return_value = MagicMock()
        run_check.return_value = MagicMock(scanned=3, matched=1, new=1, skipped_before_send=0)
        result = runner.invoke(check, ["--db", db, "--dry-run"])
    assert result.exit_code == 0
    assert "matched" in result.output.lower()
    assert run_check.call_args.kwargs["dry_run"] is True


def test_check_config_error_is_friendly(tmp_path):
    runner = CliRunner()
    with patch("therapy.cli.check.load_imap_config", side_effect=ValueError("IMAP_HOST")):
        result = runner.invoke(check, ["--db", str(tmp_path / "x.db")])
    assert result.exit_code == 1
    assert "IMAP_HOST" in result.output
```

> Note: `run_check` is a thin module-level wrapper around `responses.check` so the test can patch it without reaching the real IMAP path. Define it in `check.py` (Step 3).

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_check.py -v`
Expected: FAIL (`ModuleNotFoundError: therapy.cli.check`).

- [ ] **Step 3: Implement the command**

Create `therapy/cli/check.py`:

```python
from __future__ import annotations

import click

from therapy.config import load_imap_config
from therapy.imap_reader import ImapReader
from therapy.responses import CheckResult, check as run_check
from therapy.store import init_db

_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


@click.command()
@click.option("--db", **_DB)
@click.option("--dry-run", is_flag=True, help="Print matched replies without writing the DB.")
@click.option("--limit", type=int, metavar="N", help="Process at most N messages (spot check).")
def check(db: str, dry_run: bool, limit: int | None) -> None:
    """Search the reply mailbox (read-only IMAP) for therapist responses."""
    try:
        imap_config = load_imap_config()
    except ValueError as e:
        click.secho(f"Configuration error: {e}", fg="red", err=True)
        click.echo("Did you set IMAP_* in your .env?", err=True)
        raise SystemExit(1)

    conn = init_db(db)
    try:
        with ImapReader(imap_config) as reader:
            result: CheckResult = run_check(
                conn, reader, limit=limit, dry_run=dry_run, echo=click.echo
            )
    finally:
        conn.close()

    mode = "DRY RUN — " if dry_run else ""
    click.echo(
        f"\n{mode}Check complete: {result.scanned} scanned, {result.matched} matched, "
        f"{result.new} new, {result.skipped_before_send} skipped (before send)"
    )
```

Register it in `therapy/cli/__init__.py` (after the inspect registration block):

```python
import therapy.cli.check as _check_module

cli.add_command(_check_module.check)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_check.py -v && uv run therapy --help`
Expected: tests PASS; `check` appears in the command list.

- [ ] **Step 5: Commit**

```bash
git add therapy/cli/check.py therapy/cli/__init__.py tests/cli/test_check.py
git commit -m "feat: therapy check command (read-only reply detection)"
```

---

### Task 8: `therapy analyze` command

**Files:**
- Create: `therapy/cli/analyze.py`
- Modify: `therapy/cli/__init__.py`
- Test: `tests/cli/test_analyze.py`

**Interfaces:**
- Consumes: `load_analysis_config` (Task 1), `analysis.build_client`/`analyze`/`ResponseAnalysis` (Task 6), `store.init_db`/`unanalyzed_responses`/`store_analysis` (Task 2).
- Produces: Click command `analyze` registered on the `cli` group; module-level `analyze_pending(conn, client, model, *, limit, dry_run, echo) -> tuple[int, int]` returning `(analyzed, failed)`.

- [ ] **Step 1: Write the failing test**

Create `tests/cli/test_analyze.py`:

```python
from unittest.mock import patch, MagicMock

from click.testing import CliRunner

from therapy import store
from therapy.cli.analyze import analyze as analyze_cmd
from therapy.analysis import ResponseAnalysis


def _seed_response(db):
    conn = store.init_db(db)
    store.record(conn, "a@b.de", "Name", 1, "sent")
    import datetime as dt
    store.record_response(
        conn, contact_email="a@b.de", reply_message_id="<r@x.de>", folder="INBOX",
        from_addr="a@b.de", subject="Re", received_at=dt.datetime(2026, 6, 27, tzinfo=dt.timezone.utc),
        body_text="Kein Platz.", matched_via="address",
    )
    conn.close()


_ANALYSIS = ResponseAnalysis(
    outcome="declined", accepting_new_patients=False, appointment_offered=False,
    contact_method=None, phone_number=None, phone_call_times=None, waitlist=False,
    waitlist_estimate=None, decline_reason="keine Kapazitaet", requires_action=False,
    next_step=None, language="de", summary="Absage.", relevant_excerpt="Kein Platz.",
    confidence="high",
)


def test_analyze_stores_results(tmp_path):
    db = str(tmp_path / "outreach.db")
    _seed_response(db)
    runner = CliRunner()
    with patch("therapy.cli.analyze.load_analysis_config") as cfg, \
         patch("therapy.cli.analyze.build_client") as build, \
         patch("therapy.cli.analyze.analyze_one", return_value=_ANALYSIS):
        cfg.return_value = MagicMock(openrouter_model="m")
        build.return_value = MagicMock()
        result = runner.invoke(analyze_cmd, ["--db", db])
    assert result.exit_code == 0
    conn = store.init_db(db)
    try:
        assert store.count_analyzed(conn) == 1
        assert store.search_responses(conn, outcome="declined")
    finally:
        conn.close()


def test_analyze_dry_run_writes_nothing(tmp_path):
    db = str(tmp_path / "outreach.db")
    _seed_response(db)
    runner = CliRunner()
    with patch("therapy.cli.analyze.load_analysis_config") as cfg, \
         patch("therapy.cli.analyze.build_client") as build, \
         patch("therapy.cli.analyze.analyze_one", return_value=_ANALYSIS):
        cfg.return_value = MagicMock(openrouter_model="m")
        build.return_value = MagicMock()
        result = runner.invoke(analyze_cmd, ["--db", db, "--dry-run"])
    assert result.exit_code == 0
    conn = store.init_db(db)
    try:
        assert store.count_analyzed(conn) == 0
    finally:
        conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_analyze.py -v`
Expected: FAIL (`ModuleNotFoundError: therapy.cli.analyze`).

- [ ] **Step 3: Implement the command**

Create `therapy/cli/analyze.py`:

```python
from __future__ import annotations

from collections.abc import Callable

import click

# Aliased: the Click command below is named `analyze`, so the analysis function is
# imported under a distinct name to avoid the command shadowing it at call time.
from therapy.analysis import ResponseAnalysis, analyze as analyze_one, build_client
from therapy.config import load_analysis_config
from therapy.store import init_db, store_analysis, unanalyzed_responses


def analyze_pending(
    conn,
    client,
    model: str,
    *,
    limit: int | None,
    dry_run: bool,
    echo: Callable[..., None],
) -> tuple[int, int]:
    """Analyze unanalyzed responses. Returns (analyzed, failed). Per-row errors don't abort."""
    rows = unanalyzed_responses(conn, limit=limit)
    if not rows:
        echo("No unanalyzed responses.")
        return 0, 0
    analyzed = failed = 0
    for row in rows:
        try:
            res: ResponseAnalysis = analyze_one(client, model, row["body_text"])
        except Exception as e:  # network/validation — record nothing, continue
            echo(f"  FAILED  id={row['id']} ({row['from_addr']}): {e}")
            failed += 1
            continue
        echo(f"  [{res.outcome}] {row['from_addr']}: {res.summary}")
        if not dry_run:
            store_analysis(
                conn, row["id"], model=model,
                analysis_json=res.model_dump_json(),
                outcome=res.outcome, accepting_new_patients=res.accepting_new_patients,
                appointment_offered=res.appointment_offered, contact_method=res.contact_method,
                phone_number=res.phone_number, phone_call_times=res.phone_call_times,
                waitlist=res.waitlist, waitlist_estimate=res.waitlist_estimate,
                decline_reason=res.decline_reason, requires_action=res.requires_action,
                next_step=res.next_step, language=res.language, summary=res.summary,
                relevant_excerpt=res.relevant_excerpt, confidence=res.confidence,
            )
        analyzed += 1
    return analyzed, failed


_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


@click.command()
@click.option("--db", **_DB)
@click.option("--limit", type=int, metavar="N", help="Analyze at most N responses.")
@click.option("--dry-run", is_flag=True, help="Call the LLM and print results, but do not write the DB.")
def analyze(db: str, limit: int | None, dry_run: bool) -> None:  # noqa: F811 - Click command shadows import intentionally
    """Analyze stored therapist replies with an LLM (OpenRouter) into structured fields."""
    try:
        config = load_analysis_config()
    except ValueError as e:
        click.secho(f"Configuration error: {e}", fg="red", err=True)
        click.echo("Did you set OPENROUTER_API_KEY and OPENROUTER_MODEL in your .env?", err=True)
        raise SystemExit(1)

    conn = init_db(db)
    try:
        client = build_client(config)
        analyzed, failed = analyze_pending(
            conn, client, config.openrouter_model, limit=limit, dry_run=dry_run, echo=click.echo
        )
    finally:
        conn.close()

    mode = "DRY RUN — " if dry_run else ""
    click.echo(f"\n{mode}Analysis complete: {analyzed} analyzed, {failed} failed")
    if failed > 0 and analyzed == 0:
        raise SystemExit(1)
```

> The Click command function is named `analyze`; the analysis function is imported as `analyze_one` (above) so the command never shadows it. The test patches `therapy.cli.analyze.analyze_one` accordingly.

Register in `therapy/cli/__init__.py`:

```python
import therapy.cli.analyze as _analyze_module

cli.add_command(_analyze_module.analyze)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_analyze.py -v && uv run therapy --help`
Expected: tests PASS; `analyze` appears in the command list.

- [ ] **Step 5: Commit**

```bash
git add therapy/cli/analyze.py therapy/cli/__init__.py tests/cli/test_analyze.py
git commit -m "feat: therapy analyze command (LLM structured extraction)"
```

---

### Task 9: `therapy responses` view + `status` response counts

**Files:**
- Create: `therapy/cli/responses.py`
- Modify: `therapy/cli/inspect.py:18-37`, `therapy/cli/__init__.py`
- Test: `tests/cli/test_responses_cli.py`

**Interfaces:**
- Consumes: `store.search_responses`, `store.count_response_status`, `store.count_unanalyzed`, `store.count_analyzed`, `store.init_db`.
- Produces: Click command `responses` registered on the `cli` group; extended `status` output.

- [ ] **Step 1: Write the failing test**

Create `tests/cli/test_responses_cli.py`:

```python
import datetime as dt

from click.testing import CliRunner

from therapy import store
from therapy.cli.responses import responses as responses_cmd
from therapy.cli.inspect import status


def _seed(db):
    conn = store.init_db(db)
    store.record(conn, "a@b.de", "Mueller", 1, "sent")
    store.record_response(
        conn, contact_email="a@b.de", reply_message_id="<r@x.de>", folder="INBOX",
        from_addr="a@b.de", subject="Re: Anfrage",
        received_at=dt.datetime(2026, 6, 27, tzinfo=dt.timezone.utc),
        body_text="Kein Platz.", matched_via="address",
    )
    rid = conn.execute("SELECT id FROM responses").fetchone()["id"]
    store.store_analysis(
        conn, rid, model="m", analysis_json='{"outcome":"declined"}', outcome="declined",
        accepting_new_patients=False, appointment_offered=False, contact_method=None,
        phone_number=None, phone_call_times=None, waitlist=False, waitlist_estimate=None,
        decline_reason="keine Kapazitaet", requires_action=False, next_step=None,
        language="de", summary="Absage.", relevant_excerpt="Kein Platz.", confidence="high",
    )
    store.recompute_response_statuses(conn)
    conn.close()


def test_responses_lists_and_filters(tmp_path):
    db = str(tmp_path / "outreach.db")
    _seed(db)
    runner = CliRunner()
    out = runner.invoke(responses_cmd, ["--db", db, "--outcome", "declined"])
    assert out.exit_code == 0
    assert "a@b.de" in out.output
    assert "declined" in out.output
    none = runner.invoke(responses_cmd, ["--db", db, "--outcome", "accepted"])
    assert "No matching responses" in none.output


def test_status_shows_response_counts(tmp_path):
    db = str(tmp_path / "outreach.db")
    _seed(db)
    runner = CliRunner()
    out = runner.invoke(status, ["--db", db])
    assert out.exit_code == 0
    assert "Responses" in out.output or "response_found" in out.output.lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_responses_cli.py -v`
Expected: FAIL (`ModuleNotFoundError: therapy.cli.responses`).

- [ ] **Step 3: Implement the view command**

Create `therapy/cli/responses.py`:

```python
from __future__ import annotations

import click

from therapy.store import init_db, search_responses

_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


@click.command()
@click.option("--db", **_DB)
@click.option("--outcome", default=None, help="Filter by analyzed outcome (e.g. declined, accepted).")
@click.option("--search", default=None, help="Case-insensitive substring over from_addr/subject/summary/outcome.")
@click.option("--unanalyzed", is_flag=True, help="Only responses not yet analyzed.")
@click.option("--limit", type=int, default=None, help="Max rows to show.")
def responses(db: str, outcome: str | None, search: str | None, unanalyzed: bool, limit: int | None) -> None:
    """List or filter therapist replies found by `check` (and analyzed by `analyze`)."""
    conn = init_db(db)
    try:
        rows = search_responses(
            conn, outcome=outcome, search=search, unanalyzed=unanalyzed, limit=limit
        )
    finally:
        conn.close()
    if not rows:
        click.echo("No matching responses.")
        return
    for r in rows:
        tag = r["outcome"] or "unanalyzed"
        line = f"{r['received_at']}  [{tag}]  {r['from_addr']}  ({r['folder']})  {r['subject'] or ''}"
        if r["summary"]:
            line += f"\n        {r['summary']}"
        click.echo(line)
```

Register in `therapy/cli/__init__.py`:

```python
import therapy.cli.responses as _responses_module

cli.add_command(_responses_module.responses)
```

- [ ] **Step 4: Extend `status` with response counts**

In `therapy/cli/inspect.py`, add to the import list from `therapy.store`:

```python
    count_analyzed,
    count_response_status,
    count_unanalyzed,
```

Then in the `status` function, before the `finally:`, after the existing `click.echo(f"Failed ...")` line, add:

```python
        responded = count_response_status(conn, "response_found")
        unchecked = count_response_status(conn, "unchecked")
        click.echo(f"Responses : {responded} found, {unchecked} unchecked")
        click.echo(f"Analyzed  : {count_analyzed(conn)} ({count_unanalyzed(conn)} pending)")
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_responses_cli.py -v && uv run therapy --help`
Expected: tests PASS; `responses` appears in the command list.

- [ ] **Step 6: Commit**

```bash
git add therapy/cli/responses.py therapy/cli/inspect.py therapy/cli/__init__.py tests/cli/test_responses_cli.py
git commit -m "feat: therapy responses view and status response counts"
```

---

### Task 10: Full-suite verification + docs

**Files:**
- Modify: `CLAUDE.md`

- [ ] **Step 1: Run the entire test suite**

Run: `uv run pytest`
Expected: PASS — all existing and new tests green.

- [ ] **Step 2: Smoke-test the CLI help**

Run: `uv run therapy --help`
Expected: lists `scrape, ingest, send, status, log, providers, migrate, check, analyze, responses`.

- [ ] **Step 3: Document the new commands**

In `CLAUDE.md`, under the `## Commands` block, add after the `send` examples:

```bash
uv run therapy check --dry-run             # read-only IMAP scan, print matched replies
uv run therapy check                       # store matched replies, update response_status
uv run therapy analyze --dry-run           # LLM-analyze pending replies, print only
uv run therapy analyze                      # write structured analysis to the DB
uv run therapy responses --outcome declined # view/filter analyzed replies
```

Add a short subsection under `## Architecture` → `### Modules` describing `imap_reader.py` (read-only IMAP, EXAMINE + BODY.PEEK), `responses.py` (matching + CHECK), and `analysis.py` (OpenRouter structured extraction, ZDR routing), plus the `responses` table and the `contact_log.sent_message_id`/`response_status` columns. Match the existing terse, single-responsibility bullet style.

- [ ] **Step 4: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: document check/analyze/responses commands and response pipeline"
```

- [ ] **Step 5: Push the branch**

Run:
```bash
git push -u origin feat/response-checking
```

---

## Notes for the implementer

- **Never run `therapy check` or `therapy analyze` against the live mailbox/API as part of implementation.** All tests use stubs/fakes. A real run is the user's call.
- If `tests/cli/` lacks an `__init__.py`, check whether the existing CLI tests need one and mirror the convention (the repo already has `tests/cli/`).
- Keep the IMAP module free of any write verb. If you ever feel the need to mark mail read or move it, stop — that violates the core constraint.
