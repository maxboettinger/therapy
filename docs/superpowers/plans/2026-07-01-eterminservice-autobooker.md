# eTerminservice Auto-Booker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** When a new eTerminservice slot appears for the owner's Vermittlungscode, autonomously book the first one via the `pi` agent driving Playwright, notifying the outcome on Telegram — booking at most once, ever.

**Architecture:** A new tested `therapy autobook` CLI command reuses the existing `ets.check.run_check` to detect new slots, guards against double-booking (local `ets_bookings` record + the portal's `/status` string), then invokes an injected `pi_runner` that renders a prompt and shells out to `pi -p` (which writes/runs Playwright on the fly). Every external effect — the ETS client, the pi subprocess, the Telegram notifier — is an injectable parameter so the orchestration is unit-testable without a browser, subprocess, or network. `automations/` holds only the cron wrapper, the pi prompt template, and gitignored logs.

**Tech Stack:** Python 3.14, uv, click, rich, sqlite3 (stdlib), Playwright (already a dep, driven by pi), `pi` CLI agent.

## Global Constraints

- Python 3.14; run **everything** through `uv run` (e.g. `uv run pytest`, `uv run therapy …`).
- Every module starts with `from __future__ import annotations`; use modern type hints (`X | None`).
- Config dataclasses are `@dataclass(frozen=True)`, loaded via the `_require()` pattern in `therapy/config.py` (raises `ValueError` naming the first missing/empty var).
- All user-facing output goes through `therapy/ui.py` (rich) — no bare `print`/`click.echo`. Reference Theme style names, not raw colours.
- `.env` and `data/outreach.db` are gitignored — never commit them. `automations/logs/` will also be gitignored (holds PII).
- This books a real, irreversible medical appointment: default to `--dry-run` when verifying; guardrails (book-once, abort-on-ambiguity, kill-switch) are mandatory, not optional.
- Follow TDD: write the failing test first, watch it fail, implement minimally, watch it pass, commit.

---

## File structure

- Create: `therapy/autobook.py` — `PiResult`, `AutobookResult`, `run_autobook()` orchestration.
- Create: `therapy/pi_agent.py` — `render_book_prompt()` (pure) + `run_pi()` (real `pi_runner`).
- Create: `therapy/cli/autobook.py` — the `autobook` command.
- Create: `automations/book_prompt.md` — pi prompt template.
- Create: `automations/autobook.sh` — cron wrapper (portable mkdir-lock; macOS has no `flock`).
- Create: `automations/README.md` — crontab line, enable/disable, logs.
- Create: `tests/test_autobook.py`, `tests/test_pi_agent.py`; extend `tests/test_config.py`, `tests/test_store.py`, `tests/test_cli.py` (or the existing CLI test module).
- Modify: `therapy/config.py` — `PatientConfig` + `load_patient_config()`.
- Modify: `therapy/store.py` — `ets_bookings` table + `record_ets_booking`/`has_ets_booking`/`is_already_booked`.
- Modify: `therapy/ui.py` — `render_autobook()`.
- Modify: `therapy/cli/__init__.py` — register `autobook`.
- Modify: `.env.example`, `.gitignore`, `README.md`, `CLAUDE.md`.

---

## Task 1: `PatientConfig` in `therapy/config.py`

**Files:**
- Modify: `therapy/config.py` (add after `TelegramConfig`, ~line 139)
- Test: `tests/test_config.py`

**Interfaces:**
- Produces: `PatientConfig` frozen dataclass with fields `first_name, last_name, birthdate, insurance, insurance_number, phone, email, street, plz, city` (all `str`); `load_patient_config() -> PatientConfig`.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_config.py`:

```python
def test_load_patient_config_reads_all_fields(monkeypatch):
    from therapy.config import load_patient_config
    for k, v in {
        "PATIENT_FIRST_NAME": "Max", "PATIENT_LAST_NAME": "Muster",
        "PATIENT_BIRTHDATE": "01.01.1990", "PATIENT_INSURANCE": "TK",
        "PATIENT_INSURANCE_NUMBER": "A123456789", "PATIENT_PHONE": "0341 123",
        "PATIENT_EMAIL": "max@example.de", "PATIENT_STREET": "Hauptstr. 1",
        "PATIENT_PLZ": "04103", "PATIENT_CITY": "Leipzig",
    }.items():
        monkeypatch.setenv(k, v)
    cfg = load_patient_config()
    assert cfg.first_name == "Max"
    assert cfg.insurance_number == "A123456789"
    assert cfg.city == "Leipzig"


def test_load_patient_config_missing_var_raises(monkeypatch):
    from therapy.config import load_patient_config
    for k in ("PATIENT_FIRST_NAME", "PATIENT_LAST_NAME", "PATIENT_BIRTHDATE",
              "PATIENT_INSURANCE", "PATIENT_INSURANCE_NUMBER", "PATIENT_PHONE",
              "PATIENT_EMAIL", "PATIENT_STREET", "PATIENT_PLZ", "PATIENT_CITY"):
        monkeypatch.delenv(k, raising=False)
    import pytest
    with pytest.raises(ValueError, match="PATIENT_FIRST_NAME"):
        load_patient_config()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_config.py -k patient_config -v`
Expected: FAIL with `ImportError: cannot import name 'load_patient_config'`.

- [ ] **Step 3: Write minimal implementation**

Add to `therapy/config.py` after `load_telegram_config`:

```python
@dataclass(frozen=True)
class PatientConfig:
    first_name: str
    last_name: str
    birthdate: str          # DD.MM.YYYY
    insurance: str          # Krankenkasse
    insurance_number: str   # Versichertennummer / KVNR
    phone: str
    email: str
    street: str
    plz: str
    city: str


def load_patient_config() -> PatientConfig:
    return PatientConfig(
        first_name=_require("PATIENT_FIRST_NAME"),
        last_name=_require("PATIENT_LAST_NAME"),
        birthdate=_require("PATIENT_BIRTHDATE"),
        insurance=_require("PATIENT_INSURANCE"),
        insurance_number=_require("PATIENT_INSURANCE_NUMBER"),
        phone=_require("PATIENT_PHONE"),
        email=_require("PATIENT_EMAIL"),
        street=_require("PATIENT_STREET"),
        plz=_require("PATIENT_PLZ"),
        city=_require("PATIENT_CITY"),
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_config.py -k patient_config -v`
Expected: PASS (both tests).

- [ ] **Step 5: Commit**

```bash
git add therapy/config.py tests/test_config.py
git commit -m "feat: add PatientConfig loaded from PATIENT_* env vars"
```

---

## Task 2: `ets_bookings` table + booking helpers in `therapy/store.py`

**Files:**
- Modify: `therapy/store.py` (add `_CREATE_ETS_BOOKINGS` near `_CREATE_ETS_SLOTS` ~line 141; register in `init_db` ~line 190; add functions near the other `ets_` functions ~line 990)
- Test: `tests/test_store.py`

**Interfaces:**
- Consumes: `init_db(db_path) -> sqlite3.Connection` (existing).
- Produces:
  - `record_ets_booking(conn, *, slot_uid: str, praxis_name: str | None, slot_datetime: str | None, detail: str, screenshot_path: str | None, raw_json: str) -> None`
  - `has_ets_booking(conn) -> bool`
  - `is_already_booked(conn, status_text: str | None) -> bool`

- [ ] **Step 1: Write the failing test**

Add to `tests/test_store.py`:

```python
def test_ets_booking_record_and_has(tmp_path):
    from therapy import store
    conn = store.init_db(str(tmp_path / "t.db"))
    assert store.has_ets_booking(conn) is False
    store.record_ets_booking(
        conn, slot_uid="abc123", praxis_name="Dr. Behrens",
        slot_datetime="2026-07-10 09:00", detail="booked ok",
        screenshot_path="automations/logs/s.png", raw_json="{}",
    )
    assert store.has_ets_booking(conn) is True


def test_is_already_booked_logic(tmp_path):
    from therapy import store
    conn = store.init_db(str(tmp_path / "t.db"))
    # No record + portal says "none booked" -> not booked.
    assert store.is_already_booked(
        conn, "Sie haben bisher noch keine Termine gebucht. Bis 06.07.2026 ...") is False
    # No record + empty/unknown status -> do NOT infer booked (avoid blocking).
    assert store.is_already_booked(conn, "") is False
    assert store.is_already_booked(conn, None) is False
    # No record + portal status lacks the "none booked" phrase -> booked.
    assert store.is_already_booked(conn, "Sie haben einen Termin gebucht am 10.07.") is True
    # A local record always means booked, regardless of status.
    store.record_ets_booking(conn, slot_uid="x", praxis_name=None,
                             slot_datetime=None, detail="", screenshot_path=None, raw_json="{}")
    assert store.is_already_booked(conn, "noch keine Termine gebucht") is True
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_store.py -k ets_booking -v`
Expected: FAIL with `AttributeError: module 'therapy.store' has no attribute 'record_ets_booking'`.

- [ ] **Step 3: Write minimal implementation**

Add the table constant near `_CREATE_ETS_SLOTS` (after its closing `"""`, ~line 153):

```python
_CREATE_ETS_BOOKINGS = """
CREATE TABLE IF NOT EXISTS ets_bookings (
    slot_uid        TEXT PRIMARY KEY,
    praxis_name     TEXT,
    slot_datetime   TEXT,
    detail          TEXT,
    screenshot_path TEXT,
    raw_json        TEXT,
    booked_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
```

Register it in `init_db`, immediately after `conn.execute(_CREATE_ETS_SLOTS)` (~line 190):

```python
    conn.execute(_CREATE_ETS_SLOTS)
    conn.execute(_CREATE_ETS_BOOKINGS)
```

Add the functions after `select_unnotified_open_ets_slots` (~line 990):

```python
def record_ets_booking(
    conn: sqlite3.Connection,
    *,
    slot_uid: str,
    praxis_name: str | None,
    slot_datetime: str | None,
    detail: str,
    screenshot_path: str | None,
    raw_json: str,
) -> None:
    """Record a completed booking. INSERT OR REPLACE so a re-run is idempotent."""
    conn.execute(
        """INSERT OR REPLACE INTO ets_bookings
               (slot_uid, praxis_name, slot_datetime, detail, screenshot_path, raw_json)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (slot_uid, praxis_name, slot_datetime, detail, screenshot_path, raw_json),
    )
    conn.commit()


def has_ets_booking(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT 1 FROM ets_bookings LIMIT 1").fetchone() is not None


def is_already_booked(conn: sqlite3.Connection, status_text: str | None) -> bool:
    """True if the single-use code has already been spent.

    A local booking record is authoritative. The portal /status string is a
    secondary signal: only treat it as 'booked' when it is non-empty AND lacks the
    'noch keine Termine gebucht' phrase — an empty/unknown status must NOT block
    booking (that would be a false positive that disarms the booker permanently)."""
    if has_ets_booking(conn):
        return True
    s = (status_text or "").strip()
    if not s:
        return False
    return "noch keine Termine gebucht" not in s
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_store.py -k ets_booking -v`
Expected: PASS (both tests).

- [ ] **Step 5: Commit**

```bash
git add therapy/store.py tests/test_store.py
git commit -m "feat: add ets_bookings table and book-once guard helpers"
```

---

## Task 3: pi prompt template + `render_book_prompt()` in `therapy/pi_agent.py`

**Files:**
- Create: `automations/book_prompt.md`
- Create: `therapy/pi_agent.py` (only `render_book_prompt` in this task)
- Test: `tests/test_pi_agent.py`

**Interfaces:**
- Consumes: `PatientConfig` (Task 1), `therapy.ets.parse.Slot` (existing: fields `praxis_name`, `bsnr`, `slot_datetime`, `termin_typ`, `raw`).
- Produces: `render_book_prompt(template: str, *, slot: Slot, booking_url: str, patient: PatientConfig, result_path: str, screenshot_path: str) -> str`.

- [ ] **Step 1: Write the failing test**

Create `tests/test_pi_agent.py`:

```python
from __future__ import annotations

from therapy.config import PatientConfig
from therapy.ets.parse import Slot


def _patient() -> PatientConfig:
    return PatientConfig(
        first_name="Max", last_name="Muster", birthdate="01.01.1990",
        insurance="TK", insurance_number="A123456789", phone="0341 123",
        email="max@example.de", street="Hauptstr. 1", plz="04103", city="Leipzig",
    )


def test_render_book_prompt_substitutes_all_placeholders():
    from therapy.pi_agent import render_book_prompt
    template = (
        "URL={{booking_url}} P={{slot_practice}} T={{slot_datetime}} "
        "TYP={{slot_typ}} NAME={{first_name}} {{last_name}} DOB={{birthdate}} "
        "KK={{insurance}} VNR={{insurance_number}} TEL={{phone}} MAIL={{email}} "
        "ADR={{street}} {{plz}} {{city}} RES={{result_path}} SHOT={{screenshot_path}}"
    )
    slot = Slot(praxis_name="Dr. Behrens", bsnr="123", slot_datetime="2026-07-10 09:00",
                termin_typ="Erstgespräch", raw={})
    out = render_book_prompt(
        template, slot=slot, booking_url="https://ets/book",
        patient=_patient(), result_path="/l/result.json", screenshot_path="/l/s.png",
    )
    assert "{{" not in out                       # every placeholder replaced
    assert "URL=https://ets/book" in out
    assert "P=Dr. Behrens" in out
    assert "VNR=A123456789" in out
    assert "RES=/l/result.json" in out
    assert "SHOT=/l/s.png" in out


def test_render_book_prompt_handles_missing_slot_fields():
    from therapy.pi_agent import render_book_prompt
    slot = Slot(praxis_name="X", bsnr=None, slot_datetime=None, termin_typ=None, raw={})
    out = render_book_prompt("T={{slot_datetime}} TYP={{slot_typ}}", slot=slot,
                             booking_url="u", patient=_patient(),
                             result_path="r", screenshot_path="s")
    assert out == "T= TYP="
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_pi_agent.py -k render_book_prompt -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.pi_agent'`.

- [ ] **Step 3a: Write the prompt template**

Create `automations/book_prompt.md`:

```markdown
You are booking a psychotherapy appointment on the German KBV eTerminservice portal.
This books a REAL, IRREVERSIBLE medical appointment. Follow these instructions exactly.

## Task
1. Using the project's installed Playwright (run it headless via `uv run python ...`),
   open this booking URL: {{booking_url}}
2. Select the FIRST available appointment. The slot we detected is:
   - Practice: {{slot_practice}}
   - Time: {{slot_datetime}}
   - Type: {{slot_typ}}
   (If the exact slot is gone, take the first available one instead.)
3. Proceed through the booking flow and fill the form with this patient data:
   - Name: {{first_name}} {{last_name}}
   - Geburtsdatum: {{birthdate}}
   - Krankenkasse: {{insurance}}
   - Versichertennummer: {{insurance_number}}
   - Telefon: {{phone}}
   - E-Mail: {{email}}
   - Adresse: {{street}}, {{plz}} {{city}}
4. CONFIRM the booking.
5. Save a screenshot of the confirmation page to: {{screenshot_path}}

## Hard rules
- Your autonomy is over WHICH slot only. If the form requires data you were NOT given,
  or anything is ambiguous, DO NOT guess — abort WITHOUT confirming and report ABORTED.
- Never book more than one appointment.
- On any error, report FAILED with the reason.

## Reporting (required)
Write a JSON file to {{result_path}} with exactly these keys:
  {"status": "SUCCESS" | "FAILED" | "ABORTED",
   "detail": "<short human explanation>",
   "practice": "<practice name or null>",
   "slot": "<slot date/time or null>",
   "screenshot": "{{screenshot_path}} or null>"}
Also print `BOOKING_RESULT: <STATUS>` as the very last line of your output.
```

- [ ] **Step 3b: Write minimal implementation**

Create `therapy/pi_agent.py`:

```python
from __future__ import annotations

from therapy.config import PatientConfig
from therapy.ets.parse import Slot


def render_book_prompt(
    template: str,
    *,
    slot: Slot,
    booking_url: str,
    patient: PatientConfig,
    result_path: str,
    screenshot_path: str,
) -> str:
    """Substitute {{placeholders}} in the pi prompt template. Pure string replacement."""
    replacements = {
        "{{booking_url}}": booking_url,
        "{{slot_practice}}": slot.praxis_name or "",
        "{{slot_datetime}}": slot.slot_datetime or "",
        "{{slot_typ}}": slot.termin_typ or "",
        "{{first_name}}": patient.first_name,
        "{{last_name}}": patient.last_name,
        "{{birthdate}}": patient.birthdate,
        "{{insurance}}": patient.insurance,
        "{{insurance_number}}": patient.insurance_number,
        "{{phone}}": patient.phone,
        "{{email}}": patient.email,
        "{{street}}": patient.street,
        "{{plz}}": patient.plz,
        "{{city}}": patient.city,
        "{{result_path}}": result_path,
        "{{screenshot_path}}": screenshot_path,
    }
    out = template
    for key, value in replacements.items():
        out = out.replace(key, value)
    return out
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_pi_agent.py -k render_book_prompt -v`
Expected: PASS (both tests).

- [ ] **Step 5: Commit**

```bash
git add automations/book_prompt.md therapy/pi_agent.py tests/test_pi_agent.py
git commit -m "feat: add pi prompt template and render_book_prompt"
```

---

## Task 4: `run_pi()` real pi runner in `therapy/pi_agent.py`

**Files:**
- Modify: `therapy/pi_agent.py`
- Test: `tests/test_pi_agent.py`

**Interfaces:**
- Consumes: `render_book_prompt` (Task 3), `Slot`, `PatientConfig`.
- Produces:
  - `PiResult` — imported/re-used from `therapy.autobook` is NOT yet built, so define `PiResult` HERE is wrong; instead this task returns a plain object. **To avoid a circular import, `PiResult` is defined in Task 5 (`therapy/autobook.py`) and imported here.** Since Task 5 depends on this signature, `run_pi(slot: Slot, booking_url: str, *, patient: PatientConfig, template_path: str, log_dir: str, cmd: str = "pi", timeout: int = 600) -> "PiResult"`.

> Implementation note: import `PiResult` lazily inside `run_pi` (`from therapy.autobook import PiResult`) to keep module import order clean. Do Task 5 first if you prefer, then this task; the tests below monkeypatch `subprocess.run` so they do not need a real `pi`.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_pi_agent.py`:

```python
import json
import subprocess


def _slot():
    return Slot(praxis_name="Dr. Behrens", bsnr="1", slot_datetime="2026-07-10 09:00",
                termin_typ="Erst", raw={})


def _template(tmp_path):
    p = tmp_path / "book_prompt.md"
    p.write_text("RES={{result_path}} SHOT={{screenshot_path}} URL={{booking_url}}")
    return str(p)


def test_run_pi_reads_result_file(tmp_path, monkeypatch):
    from therapy import pi_agent

    def fake_run(argv, **kwargs):
        # pi would write the result file; simulate a SUCCESS.
        res = [a for a in argv]  # argv is [cmd, "-p", prompt]
        prompt = res[2]
        # extract the result path we embedded via the template
        result_path = prompt.split("RES=", 1)[1].split(" ", 1)[0]
        with open(result_path, "w") as f:
            json.dump({"status": "SUCCESS", "detail": "ok", "practice": "Dr. Behrens",
                       "slot": "2026-07-10 09:00", "screenshot": "s.png"}, f)
        return subprocess.CompletedProcess(argv, 0, stdout="BOOKING_RESULT: SUCCESS\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = pi_agent.run_pi(_slot(), "https://ets/book", patient=_patient(),
                             template_path=_template(tmp_path), log_dir=str(tmp_path / "logs"))
    assert result.status == "SUCCESS"
    assert result.practice == "Dr. Behrens"


def test_run_pi_falls_back_to_stdout_marker(tmp_path, monkeypatch):
    from therapy import pi_agent

    def fake_run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 0, stdout="blah\nBOOKING_RESULT: ABORTED\n", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = pi_agent.run_pi(_slot(), "u", patient=_patient(),
                             template_path=_template(tmp_path), log_dir=str(tmp_path / "logs"))
    assert result.status == "ABORTED"


def test_run_pi_missing_binary_returns_failed(tmp_path, monkeypatch):
    from therapy import pi_agent

    def fake_run(argv, **kwargs):
        raise FileNotFoundError("no pi")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = pi_agent.run_pi(_slot(), "u", patient=_patient(),
                             template_path=_template(tmp_path), log_dir=str(tmp_path / "logs"))
    assert result.status == "FAILED"
    assert "pi" in result.detail


def test_run_pi_timeout_returns_failed(tmp_path, monkeypatch):
    from therapy import pi_agent

    def fake_run(argv, **kwargs):
        raise subprocess.TimeoutExpired(cmd=argv, timeout=1)

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = pi_agent.run_pi(_slot(), "u", patient=_patient(),
                             template_path=_template(tmp_path), log_dir=str(tmp_path / "logs"),
                             timeout=1)
    assert result.status == "FAILED"
    assert "timed out" in result.detail
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_pi_agent.py -k run_pi -v`
Expected: FAIL with `AttributeError: module 'therapy.pi_agent' has no attribute 'run_pi'`.

- [ ] **Step 3: Write minimal implementation**

Append to `therapy/pi_agent.py` (add imports at top: `import json`, `import re`, `import subprocess`, `from datetime import datetime`, `from pathlib import Path`):

```python
def _read_pi_result(result_path: Path, stdout: str) -> "PiResult":
    from therapy.autobook import PiResult
    if result_path.exists():
        try:
            data = json.loads(result_path.read_text())
            return PiResult(
                status=str(data.get("status", "FAILED")),
                detail=str(data.get("detail", "")),
                practice=data.get("practice"),
                slot=data.get("slot"),
                screenshot=data.get("screenshot"),
            )
        except json.JSONDecodeError:
            pass
    m = re.search(r"BOOKING_RESULT:\s*(SUCCESS|FAILED|ABORTED)", stdout)
    if m:
        return PiResult(m.group(1), "parsed from stdout marker", None, None, None)
    return PiResult("FAILED", "pi produced no result file or marker", None, None, None)


def run_pi(
    slot: Slot,
    booking_url: str,
    *,
    patient: PatientConfig,
    template_path: str,
    log_dir: str,
    cmd: str = "pi",
    timeout: int = 600,
) -> "PiResult":
    """Render the prompt, run `pi -p` (which drives Playwright), and read pi's result.
    Never raises: a missing binary, timeout, or unreadable result becomes PiResult(FAILED)."""
    from therapy.autobook import PiResult

    ts = datetime.now().strftime("%Y%m%dT%H%M%S")
    logs = Path(log_dir)
    logs.mkdir(parents=True, exist_ok=True)
    result_path = logs / f"result-{ts}.json"
    screenshot_path = logs / f"screenshot-{ts}.png"

    prompt = render_book_prompt(
        Path(template_path).read_text(),
        slot=slot, booking_url=booking_url, patient=patient,
        result_path=str(result_path), screenshot_path=str(screenshot_path),
    )
    (logs / f"prompt-{ts}.md").write_text(prompt)

    try:
        proc = subprocess.run([cmd, "-p", prompt], capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return PiResult("FAILED", f"pi binary not found: {cmd}", None, None, None)
    except subprocess.TimeoutExpired:
        return PiResult("FAILED", f"pi timed out after {timeout}s", None, None, None)

    (logs / f"transcript-{ts}.log").write_text(
        (proc.stdout or "") + "\n---STDERR---\n" + (proc.stderr or "")
    )
    return _read_pi_result(result_path, proc.stdout or "")
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_pi_agent.py -k run_pi -v`
Expected: PASS (all four). Note: these depend on `PiResult` from Task 5 — if running this task first, implement the `PiResult` dataclass from Task 5 Step 3 now.

- [ ] **Step 5: Commit**

```bash
git add therapy/pi_agent.py tests/test_pi_agent.py
git commit -m "feat: add run_pi to invoke pi and parse its booking result"
```

---

## Task 5: `run_autobook()` orchestration in `therapy/autobook.py`

**Files:**
- Create: `therapy/autobook.py`
- Test: `tests/test_autobook.py`

**Interfaces:**
- Consumes: `therapy.ets.check.run_check` + `booking_url` (existing), `therapy.store.is_already_booked`/`record_ets_booking` (Task 2), `therapy.ets.parse.Slot`, `TelegramConfig`/`EtsConfig`.
- Produces:
  - `PiResult(status: str, detail: str, practice: str | None, slot: str | None, screenshot: str | None)` frozen dataclass.
  - `AutobookResult(checked, already_booked: bool, attempted_slot: Slot | None, pi_result: PiResult | None, booked: bool, notified: bool)` frozen dataclass.
  - `run_autobook(ets_cfg, telegram_cfg, conn, *, dry_run: bool, client=client, pi_runner: Callable[[Slot, str], PiResult], notifier: Callable[[TelegramConfig, str], None]) -> AutobookResult`.

- [ ] **Step 1: Write the failing test**

Create `tests/test_autobook.py`:

```python
from __future__ import annotations

import json

from therapy import store
from therapy.autobook import PiResult, run_autobook
from therapy.config import EtsConfig, TelegramConfig

ETS = EtsConfig(code="C", plz="04103", leistungen="G601", radius=10)
TG = TelegramConfig(bot_token="t", chat_id="c")


class FakeClient:
    """Stand-in for therapy.ets.client with injectable search/status payloads."""
    def __init__(self, search_payload, status_text):
        self._search = search_payload
        self._status = status_text
    def login(self, cfg, **kw): return {}
    def search(self, cfg, **kw): return self._search
    def status(self, cfg, **kw): return self._status


def _one_slot_payload():
    return {"praxen": {"123": {"name": "Dr. Behrens", "bsnr": "123",
            "slots": [{"datum": "2026-07-10 09:00", "typ": "Erst"}]}}}


def _no_slot_payload():
    return {"praxen": {}}


NONE_BOOKED = "Sie haben bisher noch keine Termine gebucht. Bis 06.07.2026 ..."


def _conn(tmp_path):
    return store.init_db(str(tmp_path / "t.db"))


def test_no_new_slots_is_noop(tmp_path):
    notes = []
    pi_calls = []
    res = run_autobook(
        ETS, TG, _conn(tmp_path), dry_run=False,
        client=FakeClient(_no_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: (pi_calls.append(1) or PiResult("SUCCESS", "", None, None, None)),
        notifier=lambda cfg, text: notes.append(text),
    )
    assert res.attempted_slot is None
    assert pi_calls == []          # pi never invoked
    assert notes == []             # no notification


def test_already_booked_via_status_skips_pi(tmp_path):
    pi_calls = []
    res = run_autobook(
        ETS, TG, _conn(tmp_path), dry_run=False,
        client=FakeClient(_one_slot_payload(), "Sie haben einen Termin gebucht am 10.07."),
        pi_runner=lambda slot, url: (pi_calls.append(1) or PiResult("SUCCESS", "", None, None, None)),
        notifier=lambda cfg, text: None,
    )
    assert res.already_booked is True
    assert pi_calls == []


def test_new_slot_success_records_booking_and_notifies(tmp_path):
    conn = _conn(tmp_path)
    notes = []
    res = run_autobook(
        ETS, TG, conn, dry_run=False,
        client=FakeClient(_one_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: PiResult("SUCCESS", "done", "Dr. Behrens", "2026-07-10 09:00", "s.png"),
        notifier=lambda cfg, text: notes.append(text),
    )
    assert res.booked is True
    assert store.has_ets_booking(conn) is True
    assert any("✅" in n for n in notes)
    # Booking is recorded -> a second run is disarmed even though status still says "none booked".
    res2 = run_autobook(
        ETS, TG, conn, dry_run=False,
        client=FakeClient(_one_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: PiResult("SUCCESS", "SHOULD NOT RUN", None, None, None),
        notifier=lambda cfg, text: None,
    )
    assert res2.already_booked is True


def test_new_slot_pi_failure_notifies_with_url_no_record(tmp_path):
    conn = _conn(tmp_path)
    notes = []
    res = run_autobook(
        ETS, TG, conn, dry_run=False,
        client=FakeClient(_one_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: PiResult("ABORTED", "form asked for something", None, None, None),
        notifier=lambda cfg, text: notes.append(text),
    )
    assert res.booked is False
    assert store.has_ets_booking(conn) is False
    assert any("❌" in n and "http" in n for n in notes)


def test_dry_run_touches_nothing(tmp_path):
    conn = _conn(tmp_path)
    pi_calls = []
    res = run_autobook(
        ETS, TG, conn, dry_run=True,
        client=FakeClient(_one_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: (pi_calls.append(1) or PiResult("SUCCESS", "", None, None, None)),
        notifier=lambda cfg, text: pi_calls.append("notify"),
    )
    assert res.attempted_slot is not None       # would-be slot reported
    assert res.booked is False
    assert pi_calls == []                        # neither pi nor notifier invoked
    assert store.has_ets_booking(conn) is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_autobook.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.autobook'`.

- [ ] **Step 3: Write minimal implementation**

Create `therapy/autobook.py`:

```python
from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

from therapy import store
from therapy.config import EtsConfig, TelegramConfig
from therapy.ets import client as _client
from therapy.ets.check import booking_url, run_check
from therapy.ets.parse import Slot, slot_identity


@dataclass(frozen=True)
class PiResult:
    status: str                  # "SUCCESS" | "FAILED" | "ABORTED"
    detail: str
    practice: str | None
    slot: str | None
    screenshot: str | None


@dataclass(frozen=True)
class AutobookResult:
    checked: object              # ets.check.CheckResult
    already_booked: bool
    attempted_slot: Slot | None
    pi_result: PiResult | None
    booked: bool
    notified: bool


PiRunner = Callable[[Slot, str], PiResult]
Notifier = Callable[[TelegramConfig, str], None]


def _safe_notify(notifier: Notifier, cfg: TelegramConfig, text: str) -> bool:
    """Best-effort notify: a Telegram failure must not crash a recorded booking."""
    try:
        notifier(cfg, text)
        return True
    except Exception:
        return False


def run_autobook(
    ets_cfg: EtsConfig,
    telegram_cfg: TelegramConfig,
    conn,
    *,
    dry_run: bool,
    client=_client,
    pi_runner: PiRunner,
    notifier: Notifier,
) -> AutobookResult:
    # 1. Detect + record open/new slots (no generic "new slot" ping — we send our own).
    checked = run_check(ets_cfg, None, conn, dry_run=dry_run, notify=False, client=client)

    # 2. Book-once guard: local record OR portal /status.
    if store.is_already_booked(conn, checked.status):
        return AutobookResult(checked, True, None, None, False, False)

    # 3. Nothing new -> nothing to do.
    if not checked.new_slots:
        return AutobookResult(checked, False, None, None, False, False)

    slot = checked.new_slots[0]

    # 4. dry-run: report the would-be slot; invoke neither pi nor Telegram; write nothing.
    if dry_run:
        return AutobookResult(checked, False, slot, None, False, False)

    url = booking_url(ets_cfg)
    _safe_notify(notifier, telegram_cfg,
                 f"🤖 Termin gefunden bei {slot.praxis_name} ({slot.slot_datetime or '?'}) "
                 f"— buche automatisch…")

    pi_result = pi_runner(slot, url)

    if pi_result.status == "SUCCESS":
        store.record_ets_booking(
            conn, slot_uid=slot_identity(slot), praxis_name=slot.praxis_name,
            slot_datetime=slot.slot_datetime, detail=pi_result.detail,
            screenshot_path=pi_result.screenshot,
            raw_json=json.dumps(slot.raw, ensure_ascii=False),
        )
        notified = _safe_notify(notifier, telegram_cfg,
                                f"✅ Termin gebucht: {pi_result.practice or slot.praxis_name} "
                                f"— {pi_result.slot or slot.slot_datetime or '?'}")
        return AutobookResult(checked, False, slot, pi_result, True, notified)

    notified = _safe_notify(notifier, telegram_cfg,
                            f"❌ Auto-Buchung fehlgeschlagen ({pi_result.status}: {pi_result.detail}). "
                            f"Bitte manuell buchen: {url}")
    return AutobookResult(checked, False, slot, pi_result, False, notified)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_autobook.py -v`
Expected: PASS (all five).

- [ ] **Step 5: Commit**

```bash
git add therapy/autobook.py tests/test_autobook.py
git commit -m "feat: add run_autobook orchestration with book-once guard"
```

---

## Task 6: `render_autobook()` in `therapy/ui.py`

**Files:**
- Modify: `therapy/ui.py` (add after `render_termine`, ~line 359)
- Test: `tests/test_ui.py` (if it exists; otherwise fold a smoke assertion into `tests/test_autobook.py` via `CliRunner` in Task 7 and skip a dedicated UI test here)

**Interfaces:**
- Consumes: `AutobookResult` (Task 5).
- Produces: `render_autobook(result, *, dry_run: bool) -> None`.

- [ ] **Step 1: Write the failing test**

Add to `tests/test_autobook.py` (reuses fixtures already in that file):

```python
def test_render_autobook_smoke(tmp_path, capsys):
    from therapy import ui
    from therapy.autobook import AutobookResult, PiResult
    from therapy.ets.parse import Slot
    slot = Slot(praxis_name="Dr. Behrens", bsnr="1", slot_datetime="2026-07-10 09:00",
                termin_typ="Erst", raw={})

    class _Checked:  # minimal stand-in for CheckResult
        open_slots = [slot]; new_slots = [slot]; gone_count = 0
        status = "Sie haben bisher noch keine Termine gebucht"; notified = False

    result = AutobookResult(_Checked(), False, slot,
                            PiResult("SUCCESS", "ok", "Dr. Behrens", "2026-07-10 09:00", "s.png"),
                            True, True)
    ui.render_autobook(result, dry_run=False)
    out = capsys.readouterr().out
    assert "Dr. Behrens" in out
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_autobook.py -k render_autobook -v`
Expected: FAIL with `AttributeError: module 'therapy.ui' has no attribute 'render_autobook'`.

- [ ] **Step 3: Write minimal implementation**

Add to `therapy/ui.py` after `render_termine` (mirror its Panel/Table style; `_txt`, `console`, `Panel`, `Table`, `box`, `info` are already imported/defined in the module):

```python
def render_autobook(result, *, dry_run: bool) -> None:
    """Render an autobook run: what was attempted and the booking outcome."""
    title = "autobook (dry-run)" if dry_run else "autobook"
    summary = Table.grid(padding=(0, 2))
    summary.add_column(style="label", justify="right")
    summary.add_column()
    if result.already_booked:
        summary.add_row("Status", _txt("bereits gebucht — übersprungen", "success"))
    elif result.attempted_slot is None:
        summary.add_row("Status", _txt("kein neuer Termin"))
    else:
        s = result.attempted_slot
        summary.add_row("Termin", _txt(f"{s.praxis_name} — {s.slot_datetime or '?'}"))
        if dry_run:
            summary.add_row("Aktion", _txt("dry-run: keine Buchung"))
        else:
            pi = result.pi_result
            summary.add_row("pi", _txt(pi.status if pi else "—",
                                       "success" if result.booked else "failure"))
            summary.add_row("Gebucht", _txt("ja" if result.booked else "nein",
                                            "success" if result.booked else "failure"))
            summary.add_row("Benachrichtigt", _txt("ja" if result.notified else "nein"))
    console.print(Panel(summary, title=title, border_style="info", box=box.ROUNDED, expand=False))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_autobook.py -k render_autobook -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add therapy/ui.py tests/test_autobook.py
git commit -m "feat: add render_autobook UI panel"
```

---

## Task 7: `autobook` CLI command + registration

**Files:**
- Create: `therapy/cli/autobook.py`
- Modify: `therapy/cli/__init__.py` (append registration after the ets block, ~line 74)
- Test: `tests/test_cli.py` (or the existing CLI test module; use `click.testing.CliRunner`)

**Interfaces:**
- Consumes: `load_ets_config`, `load_telegram_config`, `load_patient_config`, `run_autobook`, `pi_agent.run_pi`, `ui.render_autobook`, `store.init_db`.
- Produces: `autobook` click command.

- [ ] **Step 1: Write the failing test**

Add to the CLI test module (e.g. `tests/test_cli.py`):

```python
def test_autobook_dry_run_invokes_no_pi(tmp_path, monkeypatch):
    from click.testing import CliRunner
    from therapy.cli import cli
    import therapy.autobook as autobook_mod

    # Required env for the three configs.
    env = {
        "ETS_CODE": "C", "ETS_PLZ": "04103", "ETS_LEISTUNGEN": "G601", "ETS_RADIUS": "10",
        "TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHAT_ID": "c",
        "PATIENT_FIRST_NAME": "Max", "PATIENT_LAST_NAME": "Muster",
        "PATIENT_BIRTHDATE": "01.01.1990", "PATIENT_INSURANCE": "TK",
        "PATIENT_INSURANCE_NUMBER": "A1", "PATIENT_PHONE": "0341",
        "PATIENT_EMAIL": "m@e.de", "PATIENT_STREET": "Str 1",
        "PATIENT_PLZ": "04103", "PATIENT_CITY": "Leipzig",
        "OUTREACH_DB": str(tmp_path / "t.db"),
    }
    for k, v in env.items():
        monkeypatch.setenv(k, v)

    # Stub run_check so no network is hit: monkeypatch the client used by run_autobook.
    from therapy.ets import client as ets_client
    monkeypatch.setattr(ets_client, "login", lambda cfg, **kw: {})
    monkeypatch.setattr(ets_client, "search", lambda cfg, **kw: {"praxen": {}})
    monkeypatch.setattr(ets_client, "status", lambda cfg, **kw:
                        "Sie haben bisher noch keine Termine gebucht")

    # Patch the name in the CLI module's namespace (it did `from ... import run_pi`).
    called = []
    monkeypatch.setattr("therapy.cli.autobook.run_pi",
                        lambda *a, **k: called.append(1))

    result = CliRunner().invoke(cli, ["autobook", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert called == []            # pi never invoked in dry-run
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_cli.py -k autobook -v`
Expected: FAIL — `Error: No such command 'autobook'.` (exit code non-zero).

- [ ] **Step 3: Write minimal implementation**

Create `therapy/cli/autobook.py`:

```python
from __future__ import annotations

import functools
import os

import click

from therapy import ui
from therapy.autobook import run_autobook
from therapy.config import load_ets_config, load_patient_config, load_telegram_config
from therapy.ets import client
from therapy.ets.client import EtsError
from therapy.ets.notify import send_telegram
from therapy.pi_agent import run_pi
from therapy.store import init_db

DEFAULT_DB = "data/outreach.db"
DEFAULT_TEMPLATE = "automations/book_prompt.md"
DEFAULT_LOG_DIR = "automations/logs"


@click.command(name="autobook")
@click.option("--db", default=DEFAULT_DB, envvar="OUTREACH_DB", show_default=True,
              help="SQLite database to record bookings in.")
@click.option("--dry-run", is_flag=True, help="Detect only; print the would-be slot, no pi, no DB write.")
@click.option("--code", default=None, help="Override ETS_CODE (Vermittlungscode).")
@click.option("--plz", default=None, help="Override ETS_PLZ.")
@click.option("--radius", default=None, type=int, help="Override ETS_RADIUS (km).")
def autobook(db: str, dry_run: bool, code: str | None, plz: str | None, radius: int | None) -> None:
    """Auto-book the first new eTerminservice slot via the pi agent."""
    if os.getenv("AUTOBOOK_ENABLED", "true").lower() in ("0", "false", "no"):
        ui.info("autobook is disabled (AUTOBOOK_ENABLED=false).")
        return

    try:
        ets_cfg = load_ets_config()
        patient = load_patient_config()
        telegram_cfg = load_telegram_config()
    except ValueError as e:
        ui.print_error(str(e), hint="Set the ETS_*, PATIENT_*, and TELEGRAM_* vars in .env.")
        raise SystemExit(1)

    import dataclasses
    overrides = {k: v for k, v in {"code": code, "plz": plz, "radius": radius}.items()
                 if v is not None}
    if overrides:
        ets_cfg = dataclasses.replace(ets_cfg, **overrides)

    pi_runner = functools.partial(
        run_pi, patient=patient,
        template_path=DEFAULT_TEMPLATE, log_dir=DEFAULT_LOG_DIR,
        cmd=os.getenv("PI_COMMAND", "pi"),
        timeout=int(os.getenv("PI_TIMEOUT_SECONDS", "600")),
    )

    conn = init_db(db)
    try:
        with ui.console.status("[label]Prüfe eTerminservice…", spinner="dots"):
            result = run_autobook(
                ets_cfg, telegram_cfg, conn,
                dry_run=dry_run, client=client,
                pi_runner=pi_runner, notifier=send_telegram,
            )
    except EtsError as e:
        hint = "The Vermittlungscode may have expired." if e.status == 401 else None
        ui.print_error(f"autobook failed: {e}", hint=hint)
        raise SystemExit(1)
    finally:
        conn.close()

    ui.render_autobook(result, dry_run=dry_run)
```

> Note: `functools.partial(run_pi, patient=…, …)` yields a callable `(slot, booking_url) -> PiResult`, matching the `PiRunner` type. In the CLI test, `run_pi` is monkeypatched, so the partial calls the stub.

Register in `therapy/cli/__init__.py` after the ets block:

```python
import therapy.cli.autobook as _autobook_module

cli.add_command(_autobook_module.autobook)
```

Verify `ui.info` exists (used above) — it is referenced by `render_termine` (`info("Keine Termine verfügbar.")`), so it is already defined in `therapy/ui.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_cli.py -k autobook -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add therapy/cli/autobook.py therapy/cli/__init__.py tests/test_cli.py
git commit -m "feat: add 'therapy autobook' command"
```

---

## Task 8: cron wrapper, kill-switch, `.gitignore`, `.env.example`

**Files:**
- Create: `automations/autobook.sh`
- Create: `automations/README.md`
- Modify: `.gitignore`
- Modify: `.env.example`

**Interfaces:** none (operational glue). No unit test; verified by running the wrapper in dry-run.

- [ ] **Step 1: Write the cron wrapper**

Create `automations/autobook.sh`:

```bash
#!/usr/bin/env bash
# Cron entrypoint for the eTerminservice auto-booker. Run every 30 min, e.g.:
#   */30 * * * * /Users/max/github/therapy/automations/autobook.sh
set -euo pipefail

# Resolve project root (this script lives in automations/).
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Cron has a minimal PATH: add uv and pi (bun) locations.
export PATH="$HOME/.bun/bin:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

# Kill-switch: create automations/.disabled to pause without editing crontab.
[ -f automations/.disabled ] && exit 0

mkdir -p automations/logs
LOG="automations/logs/autobook-$(date +%F).log"

# Portable single-instance lock (macOS has no flock): mkdir is atomic.
LOCK="automations/.lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  echo "$(date '+%F %T') another run holds the lock; skipping" >> "$LOG"
  exit 0
fi
trap 'rmdir "$LOCK"' EXIT

echo "$(date '+%F %T') autobook start" >> "$LOG"
uv run therapy autobook >> "$LOG" 2>&1
echo "$(date '+%F %T') autobook end" >> "$LOG"
```

Make it executable:

```bash
chmod +x automations/autobook.sh
```

- [ ] **Step 2: Write `automations/README.md`**

Create `automations/README.md`:

```markdown
# automations/ — eTerminservice auto-booker cron

`autobook.sh` is the cron entrypoint. It cd's to the project root, adds `uv`/`pi` to PATH,
takes a single-instance lock, and runs `uv run therapy autobook`, appending to
`logs/autobook-YYYY-MM-DD.log`.

## Install the cron job (macOS)

```bash
crontab -e
# add:
*/30 * * * * /Users/max/github/therapy/automations/autobook.sh
```

macOS note: cron needs Full Disk Access (System Settings → Privacy & Security) to run under
launchd, and `pi`'s provider credentials must be reachable from cron — put them in pi's own
config (`~/.pi`) or export them in `autobook.sh`, since cron does not load your shell profile.

## Enable / disable

- Pause without touching crontab: `touch automations/.disabled` (wrapper exits immediately).
- Resume: `rm automations/.disabled`.
- Or set `AUTOBOOK_ENABLED=false` in `.env`.

## After a booking

A successful booking is recorded in the `ets_bookings` table, which permanently disarms the
booker (it will skip on every future run). To re-arm for a new code, delete that row.

## Logs & artifacts (gitignored)

`logs/` holds per-day run logs, the rendered pi prompt, pi's transcript, its result JSON, and
the confirmation screenshot. These may contain personal data — never commit them.

## Stale lock

If a run is killed uncleanly the lock dir may remain. Clear it with `rmdir automations/.lock`.

## Try it safely

```bash
uv run therapy autobook --dry-run   # detect + show the would-be slot; no pi, no DB write
```
```

- [ ] **Step 3: Update `.gitignore`**

Append to `.gitignore`:

```
# auto-booker runtime artifacts (may contain PII)
automations/logs/
automations/.lock
automations/.disabled
```

- [ ] **Step 4: Update `.env.example`**

Append to `.env.example`:

```
# Patient data for the auto-booker (therapy autobook) — filled into the pi booking prompt
PATIENT_FIRST_NAME=Max
PATIENT_LAST_NAME=Mustermann
PATIENT_BIRTHDATE=01.01.1990
PATIENT_INSURANCE=Techniker Krankenkasse
PATIENT_INSURANCE_NUMBER=A123456789
PATIENT_PHONE=0341 1234567
PATIENT_EMAIL=you@example.de
PATIENT_STREET=Hauptstraße 1
PATIENT_PLZ=04103
PATIENT_CITY=Leipzig

# Auto-booker behaviour (optional)
AUTOBOOK_ENABLED=true
PI_COMMAND=pi
PI_TIMEOUT_SECONDS=600
```

- [ ] **Step 5: Verify wrapper runs in dry-run, then commit**

Run (requires a filled `.env`; if `.env` is not configured, skip the run and just commit):

```bash
AUTOBOOK_ENABLED=true uv run therapy autobook --dry-run
```
Expected: an "autobook (dry-run)" panel; no pi invocation, no DB write.

```bash
git add automations/autobook.sh automations/README.md .gitignore .env.example
git commit -m "feat: add autobook cron wrapper, kill-switch, and env template"
```

---

## Task 9: Documentation (README + CLAUDE.md)

**Files:**
- Modify: `README.md`
- Modify: `CLAUDE.md`

**Interfaces:** none.

- [ ] **Step 1: Update `README.md`**

Add an "Auto-booking" subsection under the "Appointment poller (eTerminservice)" section:

```markdown
### Auto-booking (`therapy autobook`)

`termine` only notifies. `autobook` goes one step further: when a **new** slot appears it
books the **first** one automatically via the `pi` agent (which drives Playwright), then
Telegram-messages the outcome.

```bash
uv run therapy autobook --dry-run   # detect + show the would-be slot; no pi, no DB write
uv run therapy autobook             # detect and auto-book a new slot
```

- **Books at most once, ever.** A completed booking is recorded in `ets_bookings`; combined
  with the portal's own `/status`, that permanently disarms the booker so the single-use
  Vermittlungscode is never spent twice.
- **Fails safe.** If pi can't complete the booking (ambiguous form, error, timeout) you get a
  Telegram message with the manual booking URL, so you never silently lose a slot.
- **Patient data** for the form comes from the `PATIENT_*` vars in `.env` (see Configuration).
- **Scheduling** is via cron — see [`automations/README.md`](automations/README.md).
```

Add to the Configuration table:

```markdown
| Auto-booker (`autobook`) | `PATIENT_FIRST_NAME`, `PATIENT_LAST_NAME`, `PATIENT_BIRTHDATE`, `PATIENT_INSURANCE`, `PATIENT_INSURANCE_NUMBER`, `PATIENT_PHONE`, `PATIENT_EMAIL`, `PATIENT_STREET`, `PATIENT_PLZ`, `PATIENT_CITY`; optional `AUTOBOOK_ENABLED`, `PI_COMMAND`, `PI_TIMEOUT_SECONDS` |
```

- [ ] **Step 2: Update `CLAUDE.md`**

Under the `termine` command list, add:

```
uv run therapy autobook --dry-run        # detect only; show would-be slot, no pi, no DB write
uv run therapy autobook                  # auto-book the first new slot via the pi agent
```

Add a "Fourth capability — auto-booker" note after the eTerminservice architecture section:

```markdown
### Auto-booker (`therapy/autobook.py`, `therapy/pi_agent.py`)
`autobook` extends the poller from notify-only to notify-and-book. `run_autobook` reuses
`ets.check.run_check` to detect new slots, guards against double-booking via
`store.is_already_booked` (local `ets_bookings` record OR the portal `/status` string), and
on a new slot invokes an injected `pi_runner` — `pi_agent.run_pi`, which renders
`automations/book_prompt.md`, shells out to `pi -p` (pi writes/runs Playwright on the fly),
and parses pi's result file (fallback: a `BOOKING_RESULT:` stdout marker). Every effect
(`client`, `pi_runner`, `notifier`) is injectable, so `run_autobook` is unit-tested without a
browser/subprocess/network. A SUCCESS writes `ets_bookings` (self-disarm) and Telegram-pings
✅; any failure pings ❌ with the manual booking URL. Cron drives it via
`automations/autobook.sh` (portable mkdir-lock, `.disabled` kill-switch). The `ets_bookings`
table books the single-use code at most once, ever.
```

Add to the DB tables list:

```markdown
- `ets_bookings` — one row per completed auto-booking, keyed by `slot_uid`. Its presence
  permanently disarms `autobook` (the single-use code is spent).
```

- [ ] **Step 3: Commit**

```bash
git add README.md CLAUDE.md
git commit -m "docs: document the autobook command and cron setup"
```

---

## Final verification

- [ ] **Run the full suite**

Run: `uv run pytest`
Expected: all tests pass (existing suite + the new `test_autobook.py`, `test_pi_agent.py`, and the `test_config.py`/`test_store.py`/CLI additions).

- [ ] **Dry-run the command end to end** (with a filled `.env`)

Run: `uv run therapy autobook --dry-run`
Expected: an "autobook (dry-run)" panel reporting either "kein neuer Termin" or the would-be slot; no pi invocation, no DB write.
```
