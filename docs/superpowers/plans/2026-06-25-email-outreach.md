# Email Outreach System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a safe, idempotent, throttled CLI tool that sends personalized plain-text emails to therapist providers from `data/providers.csv`, logging every attempt to SQLite to prevent double-sends.

**Architecture:** A `outreach/` Python package with one file per responsibility (config, db, template, mailer, runner), wired together by a `send_outreach.py` entry point. SQLite is the idempotency store — checked before every send, written atomically after. The send loop catches all SMTP errors per-provider and continues, so one bad address never aborts the batch.

**Tech Stack:** Python 3.14 stdlib (`smtplib`, `sqlite3`, `csv`, `email`, `argparse`, `random`, `time`, `uuid`), `python-dotenv` for `.env` loading, `pytest` for tests. No other external dependencies.

## Global Constraints

- Python >= 3.14 (project requirement)
- Use `uv run` prefix for all `python` and `pytest` commands
- All paths in `.env` are relative to the project root (`/Users/max/github/therapy/`)
- Idempotency key is `praxis_id` (integer) — never email
- `status="sent"` entries in DB are permanent — never overwrite a sent record
- `status="failed"` entries are retried on re-run (upserted via `INSERT OR REPLACE`)
- `--dry-run` must never touch SMTP or write to DB
- `--test-email` sends to the override address but does NOT write to DB (provider stays unsent)
- Delay is skipped after the last email and in `--dry-run` mode
- SMTP: STARTTLS on port 587, one persistent connection for the whole batch

---

## File Map

| File | Responsibility |
|------|---------------|
| `pyproject.toml` | Add `python-dotenv`, `pytest` dev dep, pytest config |
| `.env.example` | Template for user credentials — never committed with real values |
| `templates/outreach_email.txt` | Placeholder email body with `{anrede}` |
| `outreach/__init__.py` | Empty package marker |
| `outreach/config.py` | `Config` dataclass + `load_config()` from `.env` |
| `outreach/db.py` | `init_db()`, `is_sent()`, `record()` |
| `outreach/template.py` | `load_template()`, `parse_salutation()`, `render()` |
| `outreach/mailer.py` | `connect()`, `build_message()`, `send_with_retry()` |
| `outreach/runner.py` | `load_providers()`, `RunResult`, `run()` |
| `send_outreach.py` | `argparse` CLI, calls `run()`, prints summary |
| `tests/test_db.py` | Unit tests for db module |
| `tests/test_template.py` | Unit tests for template module |
| `tests/test_mailer.py` | Unit tests for mailer with mock SMTP |
| `tests/test_runner.py` | Integration tests for runner with mocks |

---

## Task 1: Project Scaffolding

**Files:**
- Modify: `pyproject.toml`
- Create: `.env.example`
- Create: `templates/outreach_email.txt`
- Create: `outreach/__init__.py`
- Create: `tests/__init__.py`

**Interfaces:**
- Produces: `uv run pytest` works; `outreach` is importable; `.env.example` documents all required vars

- [ ] **Step 1: Add python-dotenv and pytest to pyproject.toml**

Open `pyproject.toml` and replace its content with:

```toml
[project]
name = "therapy"
version = "0.1.0"
description = "Data mining and automation for navigating the German healthcare system"
requires-python = ">=3.14"
dependencies = [
    "beautifulsoup4>=4.12",
    "lxml>=5.0",
    "pandas>=2.2",
    "jupyter>=1.1",
    "ipykernel>=6.29",
    "openpyxl>=3.1",
    "python-dotenv>=1.0",
]

[dependency-groups]
dev = [
    "pytest>=8.0",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

- [ ] **Step 2: Sync dependencies**

```bash
uv sync --group dev
```

Expected: resolves and installs `python-dotenv` and `pytest` with no errors.

- [ ] **Step 3: Create directory structure**

```bash
mkdir -p outreach templates tests
touch outreach/__init__.py tests/__init__.py
```

- [ ] **Step 4: Create `.env.example`**

Create `.env.example` at project root:

```env
# Copy this file to .env and fill in your real values.
# NEVER commit .env to version control.

# SMTP server (Hetzner-hosted domain)
SMTP_HOST=mail.yourdomain.de
SMTP_PORT=587
SMTP_USER=you@yourdomain.de
SMTP_PASSWORD=your_password_here

# Sender display info (shown in email client)
FROM_NAME=Vorname Nachname
FROM_EMAIL=you@yourdomain.de
EMAIL_SUBJECT=Anfrage wegen Therapieplatz

# Throttle between sends (seconds, randomised between min and max)
DELAY_MIN_SECONDS=30
DELAY_MAX_SECONDS=60

# File paths (relative to project root)
PROVIDERS_CSV=data/providers.csv
CONTACT_LOG_DB=data/contact_log.db
EMAIL_TEMPLATE=templates/outreach_email.txt
```

- [ ] **Step 5: Create placeholder email template**

Create `templates/outreach_email.txt`:

```
{anrede}

ich wende mich an Sie, weil ich auf der Suche nach einem Therapieplatz bin und Ihre Praxis bei meiner Recherche aufgefallen ist.

[Hier Ihren persönlichen Text einfügen.]

Mit freundlichen Grüßen,
[Ihr Name]
```

> **Note for user:** Replace this placeholder text with your actual email body before running. The only required placeholder is `{anrede}` — it is replaced automatically with the correct formal German salutation (e.g. "Sehr geehrte Frau Dr. Müller,").

- [ ] **Step 6: Verify pytest runs (zero tests, no errors)**

```bash
uv run pytest
```

Expected output contains: `no tests ran` or `0 passed` — no import errors.

- [ ] **Step 7: Commit**

```bash
git add pyproject.toml uv.lock .env.example templates/outreach_email.txt outreach/__init__.py tests/__init__.py
git commit -m "feat: scaffold email outreach package structure"
```

---

## Task 2: Config Module

**Files:**
- Create: `outreach/config.py`
- Create: `tests/test_config.py`

**Interfaces:**
- Produces:
  ```python
  from outreach.config import Config, load_config
  # Config fields: smtp_host, smtp_port, smtp_user, smtp_password,
  #                from_name, from_email, email_subject,
  #                delay_min_seconds, delay_max_seconds,
  #                providers_csv, contact_log_db, email_template
  # load_config() -> Config  (reads from environment / .env file)
  ```

- [ ] **Step 1: Write the failing test**

Create `tests/test_config.py`:

```python
import os
import pytest
from outreach.config import Config, load_config


def test_load_config_from_env(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "mail.test.de")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "user@test.de")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.setenv("FROM_NAME", "Test User")
    monkeypatch.setenv("FROM_EMAIL", "user@test.de")
    monkeypatch.setenv("EMAIL_SUBJECT", "Anfrage")
    monkeypatch.setenv("DELAY_MIN_SECONDS", "5")
    monkeypatch.setenv("DELAY_MAX_SECONDS", "10")
    monkeypatch.setenv("PROVIDERS_CSV", "data/providers.csv")
    monkeypatch.setenv("CONTACT_LOG_DB", "data/contact_log.db")
    monkeypatch.setenv("EMAIL_TEMPLATE", "templates/outreach_email.txt")

    cfg = load_config()

    assert cfg.smtp_host == "mail.test.de"
    assert cfg.smtp_port == 587
    assert cfg.smtp_user == "user@test.de"
    assert cfg.smtp_password == "secret"
    assert cfg.from_name == "Test User"
    assert cfg.from_email == "user@test.de"
    assert cfg.email_subject == "Anfrage"
    assert cfg.delay_min_seconds == 5.0
    assert cfg.delay_max_seconds == 10.0
    assert cfg.providers_csv == "data/providers.csv"
    assert cfg.contact_log_db == "data/contact_log.db"
    assert cfg.email_template == "templates/outreach_email.txt"


def test_load_config_missing_required_var(monkeypatch):
    # Unset all env vars to simulate missing config
    for key in ["SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD",
                "FROM_NAME", "FROM_EMAIL", "EMAIL_SUBJECT",
                "DELAY_MIN_SECONDS", "DELAY_MAX_SECONDS",
                "PROVIDERS_CSV", "CONTACT_LOG_DB", "EMAIL_TEMPLATE"]:
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(ValueError, match="SMTP_HOST"):
        load_config()
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/test_config.py -v
```

Expected: `ImportError: cannot import name 'load_config' from 'outreach.config'`

- [ ] **Step 3: Implement `outreach/config.py`**

```python
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    from_name: str
    from_email: str
    email_subject: str
    delay_min_seconds: float
    delay_max_seconds: float
    providers_csv: str
    contact_log_db: str
    email_template: str


def _require(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise ValueError(f"Missing required environment variable: {key}")
    return value


def load_config() -> Config:
    return Config(
        smtp_host=_require("SMTP_HOST"),
        smtp_port=int(_require("SMTP_PORT")),
        smtp_user=_require("SMTP_USER"),
        smtp_password=_require("SMTP_PASSWORD"),
        from_name=_require("FROM_NAME"),
        from_email=_require("FROM_EMAIL"),
        email_subject=_require("EMAIL_SUBJECT"),
        delay_min_seconds=float(_require("DELAY_MIN_SECONDS")),
        delay_max_seconds=float(_require("DELAY_MAX_SECONDS")),
        providers_csv=_require("PROVIDERS_CSV"),
        contact_log_db=_require("CONTACT_LOG_DB"),
        email_template=_require("EMAIL_TEMPLATE"),
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_config.py -v
```

Expected: `2 passed`

- [ ] **Step 5: Commit**

```bash
git add outreach/config.py tests/test_config.py
git commit -m "feat: add Config dataclass with .env loading"
```

---

## Task 3: Database Module

**Files:**
- Create: `outreach/db.py`
- Create: `tests/test_db.py`

**Interfaces:**
- Consumes: nothing from prior tasks
- Produces:
  ```python
  from outreach.db import init_db, is_sent, record
  # init_db(db_path: str) -> sqlite3.Connection
  # is_sent(conn, praxis_id: int) -> tuple[bool, str | None]
  #   Returns (True, "2026-06-25 14:03:11") if status="sent", else (False, None)
  # record(conn, praxis_id: int, name: str, email: str,
  #        status: str, error_msg: str | None = None) -> None
  #   status must be "sent" or "failed"
  #   Uses INSERT OR REPLACE — safe to call for retries on "failed" records
  ```

- [ ] **Step 1: Write the failing tests**

Create `tests/test_db.py`:

```python
import sqlite3
import pytest
from outreach.db import init_db, is_sent, record


@pytest.fixture
def conn(tmp_path):
    db_path = str(tmp_path / "test.db")
    connection = init_db(db_path)
    yield connection
    connection.close()


def test_init_db_creates_table(conn):
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='contact_log'"
    )
    assert cursor.fetchone() is not None


def test_is_sent_returns_false_for_unknown_provider(conn):
    sent, contacted_at = is_sent(conn, praxis_id=999)
    assert sent is False
    assert contacted_at is None


def test_record_sent_and_is_sent_returns_true(conn):
    record(conn, praxis_id=1, name="Frau Müller", email="m@test.de", status="sent")
    sent, contacted_at = is_sent(conn, praxis_id=1)
    assert sent is True
    assert contacted_at is not None


def test_is_sent_returns_false_for_failed_status(conn):
    record(conn, praxis_id=2, name="Herr Meier", email="meier@test.de",
           status="failed", error_msg="connection refused")
    sent, contacted_at = is_sent(conn, praxis_id=2)
    assert sent is False
    assert contacted_at is None


def test_record_failed_then_sent_upserts_correctly(conn):
    # First attempt fails
    record(conn, praxis_id=3, name="Frau Test", email="t@test.de",
           status="failed", error_msg="timeout")
    assert is_sent(conn, praxis_id=3)[0] is False

    # Second attempt succeeds — upsert replaces the failed record
    record(conn, praxis_id=3, name="Frau Test", email="t@test.de", status="sent")
    assert is_sent(conn, praxis_id=3)[0] is True


def test_record_sent_stores_all_fields(conn):
    record(conn, praxis_id=4, name="Herr Dr. Braun", email="braun@test.de", status="sent")
    row = conn.execute(
        "SELECT praxis_id, name, email, status, error_msg FROM contact_log WHERE praxis_id=4"
    ).fetchone()
    assert row == (4, "Herr Dr. Braun", "braun@test.de", "sent", None)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_db.py -v
```

Expected: `ImportError: cannot import name 'init_db' from 'outreach.db'`

- [ ] **Step 3: Implement `outreach/db.py`**

```python
from __future__ import annotations

import sqlite3

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS contact_log (
    praxis_id    INTEGER PRIMARY KEY,
    name         TEXT NOT NULL,
    email        TEXT NOT NULL,
    status       TEXT NOT NULL,
    error_msg    TEXT,
    contacted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute(_CREATE_TABLE)
    conn.commit()
    return conn


def is_sent(conn: sqlite3.Connection, praxis_id: int) -> tuple[bool, str | None]:
    row = conn.execute(
        "SELECT contacted_at FROM contact_log WHERE praxis_id=? AND status='sent'",
        (praxis_id,),
    ).fetchone()
    if row:
        return True, row[0]
    return False, None


def record(
    conn: sqlite3.Connection,
    praxis_id: int,
    name: str,
    email: str,
    status: str,
    error_msg: str | None = None,
) -> None:
    conn.execute(
        """INSERT OR REPLACE INTO contact_log
           (praxis_id, name, email, status, error_msg, contacted_at)
           VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        (praxis_id, name, email, status, error_msg),
    )
    conn.commit()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_db.py -v
```

Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add outreach/db.py tests/test_db.py
git commit -m "feat: add SQLite contact log with idempotent record/check"
```

---

## Task 4: Template Module

**Files:**
- Create: `outreach/template.py`
- Create: `tests/test_template.py`

**Interfaces:**
- Consumes: nothing from prior tasks
- Produces:
  ```python
  from outreach.template import load_template, parse_salutation, render
  # load_template(path: str) -> str
  # parse_salutation(full_name: str) -> str
  #   "Frau Dr. Annett Neugebauer-Kokott" -> "Sehr geehrte Frau Dr. Neugebauer-Kokott,"
  #   "Herr Janek Heller"                 -> "Sehr geehrter Herr Heller,"
  #   "Frau Manuela Busse"                -> "Sehr geehrte Frau Busse,"
  #   "Herr Dr. Uwe Streibhardt"          -> "Sehr geehrter Herr Dr. Streibhardt,"
  # render(template: str, full_name: str) -> str
  #   Replaces {anrede} in template with parse_salutation(full_name)
  ```

- [ ] **Step 1: Write the failing tests**

Create `tests/test_template.py`:

```python
import pytest
from outreach.template import load_template, parse_salutation, render


# --- parse_salutation ---

def test_salutation_frau_with_dr():
    result = parse_salutation("Frau Dr. Annett Neugebauer-Kokott")
    assert result == "Sehr geehrte Frau Dr. Neugebauer-Kokott,"


def test_salutation_herr_without_dr():
    result = parse_salutation("Herr Janek Heller")
    assert result == "Sehr geehrter Herr Heller,"


def test_salutation_frau_without_dr():
    result = parse_salutation("Frau Manuela Busse")
    assert result == "Sehr geehrte Frau Busse,"


def test_salutation_herr_with_dr():
    result = parse_salutation("Herr Dr. Uwe Streibhardt")
    assert result == "Sehr geehrter Herr Dr. Streibhardt,"


def test_salutation_unknown_gender_raises():
    with pytest.raises(ValueError, match="Cannot parse salutation"):
        parse_salutation("Dr. Unknown Format")


# --- render ---

def test_render_replaces_anrede():
    template = "{anrede}\n\nIch suche einen Therapieplatz."
    result = render(template, "Frau Dr. Annett Neugebauer-Kokott")
    assert result.startswith("Sehr geehrte Frau Dr. Neugebauer-Kokott,")
    assert "Ich suche einen Therapieplatz." in result


def test_render_leaves_rest_of_template_unchanged():
    template = "{anrede}\n\nFester Text hier."
    result = render(template, "Herr Heller")
    assert "Fester Text hier." in result


# --- load_template ---

def test_load_template_reads_file(tmp_path):
    template_file = tmp_path / "email.txt"
    template_file.write_text("{anrede}\n\nTestinhalt.", encoding="utf-8")
    content = load_template(str(template_file))
    assert "{anrede}" in content
    assert "Testinhalt." in content


def test_load_template_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_template(str(tmp_path / "nonexistent.txt"))
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_template.py -v
```

Expected: `ImportError: cannot import name 'load_template' from 'outreach.template'`

- [ ] **Step 3: Implement `outreach/template.py`**

```python
from __future__ import annotations


def load_template(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def parse_salutation(full_name: str) -> str:
    """
    Parses a German provider name into a formal salutation.

    Expected format: [Frau|Herr] [Dr.] Firstname Lastname
    Returns e.g.: "Sehr geehrte Frau Dr. Neugebauer-Kokott,"
    """
    tokens = full_name.strip().split()

    if not tokens or tokens[0] not in ("Frau", "Herr"):
        raise ValueError(f"Cannot parse salutation from name: {full_name!r}")

    gender_token = tokens[0]
    adjective = "geehrte" if gender_token == "Frau" else "geehrter"

    has_title = len(tokens) > 1 and tokens[1] == "Dr."
    title = "Dr. " if has_title else ""

    last_name = tokens[-1]

    return f"Sehr {adjective} {gender_token} {title}{last_name},"


def render(template: str, full_name: str) -> str:
    salutation = parse_salutation(full_name)
    return template.replace("{anrede}", salutation)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_template.py -v
```

Expected: `9 passed`

- [ ] **Step 5: Commit**

```bash
git add outreach/template.py tests/test_template.py
git commit -m "feat: add template module with German salutation parsing"
```

---

## Task 5: Mailer Module

**Files:**
- Create: `outreach/mailer.py`
- Create: `tests/test_mailer.py`

**Interfaces:**
- Consumes:
  ```python
  from outreach.config import Config  # smtp_host, smtp_port, smtp_user, smtp_password,
                                       # from_name, from_email, email_subject
  ```
- Produces:
  ```python
  from outreach.mailer import connect, build_message, send_with_retry
  # connect(config: Config) -> smtplib.SMTP
  #   Opens STARTTLS connection on config.smtp_port, logs in, returns connected SMTP object
  # build_message(config: Config, to_email: str, body: str) -> email.message.EmailMessage
  #   Sets From, Reply-To, To, Subject, Date, Message-ID, Content-Type, MIME-Version
  # send_with_retry(smtp: smtplib.SMTP, config: Config, to_email: str, body: str) -> smtplib.SMTP
  #   Sends message. On SMTPServerDisconnected: reconnects once and retries.
  #   Returns the (possibly new) SMTP connection for the caller to reuse.
  #   Raises on all other errors — caller handles them.
  ```

- [ ] **Step 1: Write the failing tests**

Create `tests/test_mailer.py`:

```python
import smtplib
from unittest.mock import MagicMock, patch, call
import pytest
from outreach.config import Config
from outreach.mailer import build_message, send_with_retry


@pytest.fixture
def config():
    return Config(
        smtp_host="mail.test.de",
        smtp_port=587,
        smtp_user="user@test.de",
        smtp_password="secret",
        from_name="Test User",
        from_email="user@test.de",
        email_subject="Anfrage Therapieplatz",
        delay_min_seconds=0,
        delay_max_seconds=0,
        providers_csv="data/providers.csv",
        contact_log_db="data/contact_log.db",
        email_template="templates/outreach_email.txt",
    )


def test_build_message_sets_required_headers(config):
    msg = build_message(config, "recipient@example.de", "Hello body")
    assert msg["To"] == "recipient@example.de"
    assert "Test User" in msg["From"]
    assert "user@test.de" in msg["From"]
    assert msg["Subject"] == "Anfrage Therapieplatz"
    assert msg["Message-ID"] is not None
    assert msg["Date"] is not None
    assert msg["Reply-To"] is not None


def test_build_message_body_is_plain_text(config):
    msg = build_message(config, "recipient@example.de", "Plain text body here")
    payload = msg.get_payload(decode=True).decode("utf-8")
    assert "Plain text body here" in payload
    assert msg.get_content_type() == "text/plain"


def test_build_message_unique_message_ids(config):
    msg1 = build_message(config, "a@test.de", "body")
    msg2 = build_message(config, "b@test.de", "body")
    assert msg1["Message-ID"] != msg2["Message-ID"]


def test_send_with_retry_sends_message(config):
    smtp = MagicMock(spec=smtplib.SMTP)
    result = send_with_retry(smtp, config, "recipient@test.de", "Hello")
    smtp.send_message.assert_called_once()
    assert result is smtp


def test_send_with_retry_reconnects_on_disconnect(config):
    smtp = MagicMock(spec=smtplib.SMTP)
    smtp.send_message.side_effect = [smtplib.SMTPServerDisconnected(), None]

    new_smtp = MagicMock(spec=smtplib.SMTP)

    with patch("outreach.mailer.connect", return_value=new_smtp) as mock_connect:
        result = send_with_retry(smtp, config, "recipient@test.de", "Hello")

    mock_connect.assert_called_once_with(config)
    assert new_smtp.send_message.call_count == 1
    assert result is new_smtp


def test_send_with_retry_propagates_smtp_recipients_refused(config):
    smtp = MagicMock(spec=smtplib.SMTP)
    smtp.send_message.side_effect = smtplib.SMTPRecipientsRefused({"bad@email": (550, b"User unknown")})

    with pytest.raises(smtplib.SMTPRecipientsRefused):
        send_with_retry(smtp, config, "bad@email", "body")
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_mailer.py -v
```

Expected: `ImportError: cannot import name 'build_message' from 'outreach.mailer'`

- [ ] **Step 3: Implement `outreach/mailer.py`**

```python
from __future__ import annotations

import smtplib
import uuid
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from outreach.config import Config


def connect(config: Config) -> smtplib.SMTP:
    smtp = smtplib.SMTP(config.smtp_host, config.smtp_port)
    smtp.ehlo()
    smtp.starttls()
    smtp.ehlo()
    smtp.login(config.smtp_user, config.smtp_password)
    return smtp


def build_message(config: Config, to_email: str, body: str) -> EmailMessage:
    domain = config.from_email.split("@")[1]
    msg = EmailMessage()
    msg["From"] = f"{config.from_name} <{config.from_email}>"
    msg["Reply-To"] = f"{config.from_name} <{config.from_email}>"
    msg["To"] = to_email
    msg["Subject"] = config.email_subject
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=domain)
    msg["MIME-Version"] = "1.0"
    msg.set_content(body, charset="utf-8")
    return msg


def send_with_retry(
    smtp: smtplib.SMTP, config: Config, to_email: str, body: str
) -> smtplib.SMTP:
    """Send email, reconnecting once on disconnect. Returns active SMTP connection."""
    msg = build_message(config, to_email, body)
    try:
        smtp.send_message(msg)
    except smtplib.SMTPServerDisconnected:
        smtp = connect(config)
        smtp.send_message(msg)
    return smtp
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_mailer.py -v
```

Expected: `6 passed`

- [ ] **Step 5: Commit**

```bash
git add outreach/mailer.py tests/test_mailer.py
git commit -m "feat: add SMTP mailer with STARTTLS and disconnect retry"
```

---

## Task 6: Runner Module

**Files:**
- Create: `outreach/runner.py`
- Create: `tests/test_runner.py`

**Interfaces:**
- Consumes:
  ```python
  from outreach.config import Config
  from outreach.db import init_db, is_sent, record
  from outreach.template import load_template, render
  from outreach.mailer import connect, send_with_retry
  ```
- Produces:
  ```python
  from outreach.runner import RunResult, load_providers, run
  # load_providers(csv_path: str) -> list[dict]
  #   Returns all rows from providers.csv as dicts, sorted by praxis_id ascending
  #   Each dict has at minimum: "praxis_id" (str), "name" (str), "email" (str)
  #
  # RunResult: dataclass with fields sent: int, failed: int, skipped: int
  #
  # run(config: Config,
  #     dry_run: bool = False,
  #     test_email: str | None = None,
  #     limit: int | None = None) -> RunResult
  #   - Filters providers to those with non-empty email
  #   - Applies --limit to first N providers (by praxis_id order) with email
  #   - --dry-run: prints what would be sent, no SMTP, no DB writes
  #   - --test-email addr: sends first provider to addr, no DB write, then exits
  #   - Checks DB before each send; skips status="sent" entries
  #   - Records "sent" or "failed" after each real send attempt
  #   - Sleeps random(delay_min, delay_max) between sends (not after the last one)
  #   - Handles KeyboardInterrupt: exits cleanly after printing summary
  ```

- [ ] **Step 1: Write the failing tests**

Create `tests/test_runner.py`:

```python
import csv
import smtplib
import pytest
from unittest.mock import MagicMock, patch, call
from outreach.config import Config
from outreach.runner import RunResult, load_providers, run


@pytest.fixture
def config(tmp_path):
    db_path = str(tmp_path / "test.db")
    csv_path = str(tmp_path / "providers.csv")
    template_path = str(tmp_path / "email.txt")

    with open(template_path, "w", encoding="utf-8") as f:
        f.write("{anrede}\n\nTestnachricht.")

    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["praxis_id", "name", "email", "specialty"])
        writer.writeheader()
        writer.writerow({"praxis_id": "1", "name": "Frau Müller", "email": "mueller@test.de", "specialty": "Psychotherapie"})
        writer.writerow({"praxis_id": "2", "name": "Herr Meier", "email": "meier@test.de", "specialty": "Psychotherapie"})
        writer.writerow({"praxis_id": "3", "name": "Frau Koch", "email": "", "specialty": "Psychotherapie"})  # no email

    return Config(
        smtp_host="mail.test.de",
        smtp_port=587,
        smtp_user="user@test.de",
        smtp_password="secret",
        from_name="Test User",
        from_email="user@test.de",
        email_subject="Anfrage",
        delay_min_seconds=0,
        delay_max_seconds=0,
        providers_csv=csv_path,
        contact_log_db=db_path,
        email_template=template_path,
    )


def test_load_providers_filters_empty_email(config):
    providers = load_providers(config.providers_csv)
    assert len(providers) == 2
    assert all(p["email"] for p in providers)


def test_load_providers_sorted_by_praxis_id(config):
    providers = load_providers(config.providers_csv)
    ids = [int(p["praxis_id"]) for p in providers]
    assert ids == sorted(ids)


def test_run_dry_run_returns_correct_counts(config):
    result = run(config, dry_run=True)
    assert result.sent == 2
    assert result.failed == 0
    assert result.skipped == 0


def test_run_dry_run_writes_nothing_to_db(config):
    run(config, dry_run=True)
    # DB file should not exist (never initialised in dry-run... or if it is, table is empty)
    import sqlite3, os
    if os.path.exists(config.contact_log_db):
        conn = sqlite3.connect(config.contact_log_db)
        count = conn.execute("SELECT COUNT(*) FROM contact_log").fetchone()[0]
        conn.close()
        assert count == 0


def test_run_sends_to_all_providers_with_email(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config)
    assert result.sent == 2
    assert result.failed == 0
    assert result.skipped == 0
    assert mock_smtp.send_message.call_count == 2


def test_run_skips_already_sent(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        run(config)           # first run: sends 2
        result = run(config)  # second run: skips 2

    assert result.sent == 0
    assert result.skipped == 2


def test_run_limit_restricts_to_n_providers(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config, limit=1)
    assert result.sent == 1
    assert mock_smtp.send_message.call_count == 1


def test_run_records_failed_on_smtp_error(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    mock_smtp.send_message.side_effect = smtplib.SMTPRecipientsRefused({"x": (550, b"err")})
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config, limit=1)
    assert result.failed == 1
    assert result.sent == 0


def test_run_failed_provider_is_retried_on_rerun(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    mock_smtp.send_message.side_effect = [
        smtplib.SMTPRecipientsRefused({"x": (550, b"err")}),  # first run: fails
        None,  # second run: succeeds
        None,  # second run: second provider also succeeds
    ]
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result1 = run(config, limit=1)
        result2 = run(config, limit=1)
    assert result1.failed == 1
    assert result2.sent == 1


def test_run_test_email_sends_to_override_address(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config, test_email="override@test.de")

    assert mock_smtp.send_message.call_count == 1
    sent_msg = mock_smtp.send_message.call_args[0][0]
    assert sent_msg["To"] == "override@test.de"
    assert result.sent == 1


def test_run_test_email_does_not_write_to_db(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        run(config, test_email="override@test.de")
        result = run(config, limit=1)

    # Provider 1 should NOT be marked sent — test run didn't record it
    assert result.sent == 1
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_runner.py -v
```

Expected: `ImportError: cannot import name 'RunResult' from 'outreach.runner'`

- [ ] **Step 3: Implement `outreach/runner.py`**

```python
from __future__ import annotations

import csv
import random
import smtplib
import time
from dataclasses import dataclass, field

from outreach.config import Config
from outreach.db import init_db, is_sent, record
from outreach.mailer import connect, send_with_retry
from outreach.template import load_template, render


@dataclass
class RunResult:
    sent: int = 0
    failed: int = 0
    skipped: int = 0


def load_providers(csv_path: str) -> list[dict]:
    """Load providers with a non-empty email, sorted by praxis_id ascending."""
    with open(csv_path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rows = [r for r in rows if r.get("email", "").strip()]
    rows.sort(key=lambda r: int(r["praxis_id"]))
    return rows


def run(
    config: Config,
    dry_run: bool = False,
    test_email: str | None = None,
    limit: int | None = None,
) -> RunResult:
    template = load_template(config.email_template)
    providers = load_providers(config.providers_csv)

    if limit is not None:
        providers = providers[:limit]

    total = len(providers)
    result = RunResult()

    # --dry-run: simulate only, no DB or SMTP
    if dry_run:
        for i, provider in enumerate(providers, 1):
            from outreach.template import parse_salutation
            anrede = parse_salutation(provider["name"])
            print(f"[{i:03d}/{total:03d}] DRY-RUN → {provider['email']} ({provider['name']})")
            print(f"           Anrede: {anrede}")
            result.sent += 1
        return result

    # --test-email: send one real email to override address, no DB write
    if test_email is not None:
        provider = providers[0]
        body = render(template, provider["name"])
        smtp = connect(config)
        try:
            send_with_retry(smtp, config, test_email, body)
            print(f"[TEST] Sent to {test_email} using provider: {provider['name']}")
            result.sent = 1
        except Exception as e:
            print(f"[TEST] FAILED: {e}")
            result.failed = 1
        finally:
            try:
                smtp.quit()
            except Exception:
                pass
        return result

    # Normal run
    conn = init_db(config.contact_log_db)
    smtp = connect(config)

    try:
        for i, provider in enumerate(providers, 1):
            praxis_id = int(provider["praxis_id"])
            name = provider["name"]
            email = provider["email"]

            already_sent, contacted_at = is_sent(conn, praxis_id)
            if already_sent:
                print(f"[{i:03d}/{total:03d}] SKIP   → already sent on {contacted_at}")
                result.skipped += 1
                continue

            body = render(template, name)
            t0 = time.monotonic()

            try:
                smtp = send_with_retry(smtp, config, email, body)
                elapsed = time.monotonic() - t0
                record(conn, praxis_id, name, email, "sent")
                print(f"[{i:03d}/{total:03d}] Sending → {email} ({name}) ... OK ({elapsed:.1f}s)")
                result.sent += 1
            except Exception as e:
                record(conn, praxis_id, name, email, "failed", str(e))
                print(f"[{i:03d}/{total:03d}] FAILED → {email} — {e}")
                result.failed += 1

            # Sleep between sends, not after the last one
            is_last = i == total or (result.sent + result.failed + result.skipped) == total
            if not is_last:
                delay = random.uniform(config.delay_min_seconds, config.delay_max_seconds)
                if delay > 0:
                    time.sleep(delay)

    except KeyboardInterrupt:
        print("\nInterrupted.")

    finally:
        try:
            smtp.quit()
        except Exception:
            pass
        conn.close()

    return result
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_runner.py -v
```

Expected: `11 passed`

- [ ] **Step 5: Run full test suite to check for regressions**

```bash
uv run pytest -v
```

Expected: all prior tests still pass.

- [ ] **Step 6: Commit**

```bash
git add outreach/runner.py tests/test_runner.py
git commit -m "feat: add orchestration runner with idempotent send loop"
```

---

## Task 7: CLI Entry Point

**Files:**
- Create: `send_outreach.py`

**Interfaces:**
- Consumes:
  ```python
  from outreach.config import load_config
  from outreach.runner import run, RunResult
  ```
- Produces: `python send_outreach.py [--dry-run] [--test-email ADDR] [--limit N]`

- [ ] **Step 1: Implement `send_outreach.py`**

```python
#!/usr/bin/env python3
"""
Entry point for the therapist outreach email sender.

Usage:
    python send_outreach.py                        # Send to all unsent providers
    python send_outreach.py --dry-run              # Preview without sending
    python send_outreach.py --test-email you@x.de  # Send first provider to your address
    python send_outreach.py --limit 3              # Send to first 3 providers only

Requires a .env file in the project root. See .env.example.
"""

import argparse
import sys

from outreach.config import load_config
from outreach.runner import run


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Send personalised outreach emails to therapist providers."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate the full run without sending any emails or writing to the DB.",
    )
    parser.add_argument(
        "--test-email",
        metavar="ADDRESS",
        help="Send the first provider's email to this address only (no DB write).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        metavar="N",
        help="Process only the first N providers (by praxis_id order).",
    )
    args = parser.parse_args()

    try:
        config = load_config()
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        print("Did you copy .env.example to .env and fill in your credentials?", file=sys.stderr)
        sys.exit(1)

    result = run(
        config,
        dry_run=args.dry_run,
        test_email=args.test_email,
        limit=args.limit,
    )

    mode = "DRY RUN — " if args.dry_run else ""
    print(
        f"\n{mode}Run complete: "
        f"{result.sent} sent, {result.failed} failed, {result.skipped} skipped (already sent)"
    )

    if result.failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Verify the CLI help works**

```bash
uv run python send_outreach.py --help
```

Expected output contains:
```
usage: send_outreach.py [-h] [--dry-run] [--test-email ADDRESS] [--limit N]
```

- [ ] **Step 3: Run full test suite one final time**

```bash
uv run pytest -v
```

Expected: all tests pass.

- [ ] **Step 4: Dry-run against the real dataset**

```bash
uv run python send_outreach.py --dry-run
```

Expected: prints all 69 providers with their rendered salutations, ends with `DRY RUN — Run complete: 69 sent, 0 failed, 0 skipped`.

- [ ] **Step 5: Commit**

```bash
git add send_outreach.py
git commit -m "feat: add CLI entry point for email outreach sender"
```

---

## Manual Testing Sequence (after full implementation)

Run these steps in order before sending real emails:

1. `uv run python send_outreach.py --dry-run` — all 69 salutations render correctly
2. Populate `.env` with real SMTP credentials
3. `uv run python send_outreach.py --test-email perplexity@bttngr.de` — verify real delivery, check spam folder
4. `uv run python send_outreach.py --limit 3` — send 3 real emails, check DB: `sqlite3 data/contact_log.db "SELECT * FROM contact_log;"`
5. `uv run python send_outreach.py --limit 3` again — verify all 3 are SKIPPED (idempotency confirmed)
6. `uv run python send_outreach.py` — full run
