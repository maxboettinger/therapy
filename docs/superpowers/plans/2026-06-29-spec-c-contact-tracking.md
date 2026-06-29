# Spec C — Multi-Channel Contact Tracking (Phone) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let the owner log and track phone calls to providers (outcomes, a worklist, a unified funnel) without modifying the working email pipeline.

**Architecture:** A new append-only `contact_attempts` table (keyed by `provider_uid`, channel='phone') with a small store API; three read/write CLI commands (`log-call`, `call-list`, `calls`) and a phone section added to `status`; all rendering through `therapy/ui.py`. The email-keyed `contact_log` and the send/check/analyze flow are untouched.

**Tech Stack:** Python 3.14, uv, Click, rich, SQLite (stdlib `sqlite3`), `zoneinfo`, pytest.

## Global Constraints

- Python `>=3.14`; run via `uv run`. Every module starts with `from __future__ import annotations`; modern type hints.
- All user-facing output via `therapy/ui.py` (rich) — no bare `print`/`click.echo`; wrap dynamic data in `rich.text.Text`; reference Theme style names.
- `data/outreach.db`/`.env` gitignored. TDD; pure/queryable logic in the store, presentation in `ui`.
- **Additive only** — do NOT modify `contact_log`, `is_sent`, `send`, `check`, `analyze`, `responses`, or the email funnel. `contact_attempts` is **append-only**.
- `PHONE_OUTCOMES` is exactly: `("no_answer", "voicemail_left", "reached_appointment", "reached_waitlist", "reached_full", "reached_declined", "reached_callback")`.
- `channel` default `'phone'`. Reuse Spec A `provider_from_row`; Spec B `callable_providers`. Times local Europe/Berlin where "now" is needed.

---

### Task 1: `contact_attempts` table + `PHONE_OUTCOMES` + `log_call`

**Files:**
- Modify: `therapy/store.py`
- Test: `tests/test_contact_attempts.py`

**Interfaces:**
- Produces:
  - `PHONE_OUTCOMES: tuple[str, ...]` (the 7-set above).
  - `contact_attempts` table created in `init_db`.
  - `log_call(conn, provider_uid: str, outcome: str, note: str | None = None) -> None` — insert one attempt; raise `ValueError` if `outcome not in PHONE_OUTCOMES`.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_contact_attempts.py
import pytest

from therapy import store


def _db(tmp_path):
    return store.init_db(str(tmp_path / "c.db"))


def test_log_call_inserts_attempt(tmp_path):
    conn = _db(tmp_path)
    store.log_call(conn, "uid1", "reached_appointment", note="intake 7 July")
    row = conn.execute("SELECT * FROM contact_attempts").fetchone()
    assert row["provider_uid"] == "uid1"
    assert row["channel"] == "phone"
    assert row["outcome"] == "reached_appointment"
    assert row["note"] == "intake 7 July"
    assert row["attempted_at"]  # default timestamp set
    conn.close()


def test_log_call_rejects_unknown_outcome(tmp_path):
    conn = _db(tmp_path)
    with pytest.raises(ValueError):
        store.log_call(conn, "uid1", "not_a_real_outcome")
    conn.close()


def test_phone_outcomes_set():
    assert store.PHONE_OUTCOMES == (
        "no_answer", "voicemail_left", "reached_appointment", "reached_waitlist",
        "reached_full", "reached_declined", "reached_callback",
    )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_contact_attempts.py -v`
Expected: FAIL (`log_call`/`PHONE_OUTCOMES`/table missing).

- [ ] **Step 3: Write minimal implementation**

Add near the other `_CREATE_*` constants in `store.py`:

```python
PHONE_OUTCOMES: tuple[str, ...] = (
    "no_answer", "voicemail_left", "reached_appointment", "reached_waitlist",
    "reached_full", "reached_declined", "reached_callback",
)

_CREATE_CONTACT_ATTEMPTS = """
CREATE TABLE IF NOT EXISTS contact_attempts (
    id           INTEGER PRIMARY KEY,
    provider_uid TEXT NOT NULL,
    channel      TEXT NOT NULL DEFAULT 'phone',
    outcome      TEXT NOT NULL,
    note         TEXT,
    attempted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
_CREATE_CONTACT_ATTEMPTS_INDEX = (
    "CREATE INDEX IF NOT EXISTS idx_contact_attempts_provider "
    "ON contact_attempts(provider_uid)"
)
```

In `init_db`, after the other table creates (and before the final `conn.commit()`):

```python
    conn.execute(_CREATE_CONTACT_ATTEMPTS)
    conn.execute(_CREATE_CONTACT_ATTEMPTS_INDEX)
```

Add the function:

```python
def log_call(
    conn: sqlite3.Connection, provider_uid: str, outcome: str, note: str | None = None
) -> None:
    """Append a phone call attempt for a provider (append-only event log)."""
    if outcome not in PHONE_OUTCOMES:
        raise ValueError(f"unknown phone outcome: {outcome!r}")
    conn.execute(
        "INSERT INTO contact_attempts (provider_uid, channel, outcome, note) "
        "VALUES (?, 'phone', ?, ?)",
        (provider_uid, outcome, note),
    )
    conn.commit()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_contact_attempts.py -v`
Expected: PASS. Then `uv run pytest tests/test_store.py -q` — existing store tests still pass.

- [ ] **Step 5: Commit**

```bash
git add therapy/store.py tests/test_contact_attempts.py
git commit -m "feat: contact_attempts table + PHONE_OUTCOMES + log_call"
```

---

### Task 2: Phone query helpers

**Files:**
- Modify: `therapy/store.py`
- Test: `tests/test_contact_attempts.py`

**Interfaces:**
- Consumes: `provider_from_row`, `PHONE_OUTCOMES`, `log_call`.
- Produces:
  - `recent_attempts(conn, limit: int = 20, outcome: str | None = None) -> list[sqlite3.Row]` — newest first, joined to providers (cols incl. `name, vorname, tel, outcome, note, attempted_at`).
  - `call_list_rows(conn, uncontacted_only: bool = False) -> list[sqlite3.Row]` — every provider with a non-empty `tel`, LEFT-joined to its latest attempt; columns `provider_uid, name, vorname, titel, tel, plz, ort, last_outcome, last_at`; ordered uncontacted-first then name.
  - `phone_outcome_counts(conn) -> dict[str, int]` — providers grouped by their latest phone outcome.
  - `count_providers_with_phone(conn) -> int`; `count_uncontacted_phone(conn) -> int`.
  - `callable_targets(conn, term: str) -> list[Provider]` — all providers (incl. phone-only) whose name/vorname/ort/tel contains `term` (case-insensitive).

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_contact_attempts.py
from therapy.models import Provider


def _provider(conn, name, tel="0341 1", **ov):
    rec = {"id": None, "anrede": "Frau", "name": name, "vorname": ov.get("vorname", "A"),
           "tel": tel, "plz": "04103", "strasse": ov.get("strasse", "Hauptstr"),
           "hausnummer": ov.get("hausnummer", "1"), "ort": "Leipzig"}
    p = Provider.from_kvs(rec)
    store.upsert_providers(conn, [p])
    return p


def test_call_list_uncontacted_first_then_named(tmp_path):
    conn = _db(tmp_path)
    a = _provider(conn, "Behrens", hausnummer="1")
    b = _provider(conn, "Albrecht", hausnummer="2")
    store.log_call(conn, a.provider_uid, "no_answer")  # a is contacted
    rows = store.call_list_rows(conn)
    # uncontacted (Albrecht) first; contacted (Behrens) after, carrying its outcome
    assert rows[0]["name"] == "Albrecht" and rows[0]["last_outcome"] is None
    assert rows[-1]["name"] == "Behrens" and rows[-1]["last_outcome"] == "no_answer"
    only = store.call_list_rows(conn, uncontacted_only=True)
    assert [r["name"] for r in only] == ["Albrecht"]
    conn.close()


def test_phone_outcome_counts_uses_latest(tmp_path):
    conn = _db(tmp_path)
    a = _provider(conn, "Behrens")
    store.log_call(conn, a.provider_uid, "no_answer")
    store.log_call(conn, a.provider_uid, "reached_appointment")  # later wins
    assert store.phone_outcome_counts(conn) == {"reached_appointment": 1}
    conn.close()


def test_counts_with_and_without_phone(tmp_path):
    conn = _db(tmp_path)
    _provider(conn, "Behrens", tel="0341 1")
    _provider(conn, "NoPhone", tel="", hausnummer="9")
    assert store.count_providers_with_phone(conn) == 1
    assert store.count_uncontacted_phone(conn) == 1
    conn.close()


def test_callable_targets_matches_name_and_phone_incl_phone_only(tmp_path):
    conn = _db(tmp_path)
    _provider(conn, "Behrens", tel="0341 2535847")
    assert [p.name for p in store.callable_targets(conn, "behrens")] == ["Behrens"]
    assert [p.name for p in store.callable_targets(conn, "2535847")] == ["Behrens"]
    conn.close()


def test_recent_attempts_orders_and_filters(tmp_path):
    conn = _db(tmp_path)
    a = _provider(conn, "Behrens")
    store.log_call(conn, a.provider_uid, "no_answer")
    store.log_call(conn, a.provider_uid, "reached_full")
    allrows = store.recent_attempts(conn)
    assert allrows[0]["outcome"] == "reached_full"  # newest first
    assert len(store.recent_attempts(conn, outcome="no_answer")) == 1
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_contact_attempts.py -k "call_list or outcome_counts or counts_with or callable_targets or recent_attempts" -v`
Expected: FAIL (helpers undefined).

- [ ] **Step 3: Write minimal implementation**

```python
# add to therapy/store.py
_LATEST_ATTEMPT_CTE = """
WITH latest AS (
    SELECT provider_uid, outcome, attempted_at,
           ROW_NUMBER() OVER (
               PARTITION BY provider_uid ORDER BY attempted_at DESC, id DESC
           ) AS rn
    FROM contact_attempts WHERE channel='phone'
)
"""


def recent_attempts(
    conn: sqlite3.Connection, limit: int = 20, outcome: str | None = None
) -> list[sqlite3.Row]:
    sql = (
        "SELECT a.id, a.provider_uid, a.outcome, a.note, a.attempted_at, "
        "p.name, p.vorname, p.tel "
        "FROM contact_attempts a LEFT JOIN providers p ON p.provider_uid=a.provider_uid "
        "WHERE a.channel='phone'"
    )
    params: list[object] = []
    if outcome is not None:
        sql += " AND a.outcome=?"
        params.append(outcome)
    sql += " ORDER BY a.attempted_at DESC, a.id DESC LIMIT ?"
    params.append(limit)
    return conn.execute(sql, params).fetchall()


def call_list_rows(
    conn: sqlite3.Connection, uncontacted_only: bool = False
) -> list[sqlite3.Row]:
    sql = _LATEST_ATTEMPT_CTE + """
        SELECT p.provider_uid, p.name, p.vorname, p.titel, p.tel, p.plz, p.ort,
               l.outcome AS last_outcome, l.attempted_at AS last_at
        FROM providers p
        LEFT JOIN latest l ON l.provider_uid = p.provider_uid AND l.rn = 1
        WHERE p.tel IS NOT NULL AND p.tel <> ''
    """
    if uncontacted_only:
        sql += " AND l.outcome IS NULL"
    sql += " ORDER BY (l.outcome IS NOT NULL), p.name"
    return conn.execute(sql).fetchall()


def phone_outcome_counts(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute(
        _LATEST_ATTEMPT_CTE
        + "SELECT outcome, COUNT(*) FROM latest WHERE rn=1 GROUP BY outcome"
    ).fetchall()
    return {r[0]: r[1] for r in rows}


def count_providers_with_phone(conn: sqlite3.Connection) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM providers WHERE tel IS NOT NULL AND tel <> ''"
    ).fetchone()[0]


def count_uncontacted_phone(conn: sqlite3.Connection) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM providers p WHERE p.tel IS NOT NULL AND p.tel <> '' "
        "AND NOT EXISTS (SELECT 1 FROM contact_attempts a "
        "WHERE a.provider_uid = p.provider_uid)"
    ).fetchone()[0]


def callable_targets(conn: sqlite3.Connection, term: str) -> list[Provider]:
    """All providers whose name/vorname/ort/tel contains ``term`` (case-insensitive)."""
    needle = f"%{term.lower()}%"
    rows = conn.execute(
        "SELECT * FROM providers WHERE "
        "LOWER(name) LIKE ? OR LOWER(vorname) LIKE ? OR LOWER(ort) LIKE ? "
        "OR LOWER(IFNULL(tel,'')) LIKE ? "
        "ORDER BY name, vorname",
        (needle, needle, needle, needle),
    ).fetchall()
    return [provider_from_row(r) for r in rows]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_contact_attempts.py -v`
Expected: PASS. Then `uv run pytest -q` — full suite green.

- [ ] **Step 5: Commit**

```bash
git add therapy/store.py tests/test_contact_attempts.py
git commit -m "feat: phone query helpers (call_list, outcome counts, callable_targets)"
```

---

### Task 3: `therapy log-call` command

**Files:**
- Create: `therapy/cli/log_call.py`
- Modify: `therapy/cli/__init__.py`
- Test: `tests/cli/test_log_call.py`

**Interfaces:**
- Consumes: `store.callable_targets`, `store.log_call`, `store.PHONE_OUTCOMES`, `ui`.
- Produces: a `log-call` Click command.

- [ ] **Step 1: Write the failing test**

```python
# tests/cli/test_log_call.py
from click.testing import CliRunner

from therapy import store
from therapy.cli import cli
from therapy.models import Provider


def _seed(db, *names):
    conn = store.init_db(db)
    for i, n in enumerate(names):
        store.upsert_providers(conn, [Provider.from_kvs({
            "anrede": "Frau", "name": n, "vorname": "A", "tel": f"0341 {i}",
            "plz": "04103", "strasse": "S", "hausnummer": str(i), "ort": "Leipzig"})])
    conn.close()


def test_log_call_single_match_logs(tmp_path):
    db = str(tmp_path / "a.db"); _seed(db, "Behrens")
    r = CliRunner().invoke(cli, ["log-call", "behrens", "--outcome", "reached_full",
                                 "--note", "voll", "--db", db])
    assert r.exit_code == 0, r.output
    conn = store.init_db(db)
    row = conn.execute("SELECT outcome, note FROM contact_attempts").fetchone()
    assert row["outcome"] == "reached_full" and row["note"] == "voll"
    conn.close()


def test_log_call_disambiguates_multiple(tmp_path):
    db = str(tmp_path / "b.db"); _seed(db, "Mueller", "Muellerow")
    # both match "muller"? use a common substring "muelle"; pick #2 via stdin
    r = CliRunner().invoke(cli, ["log-call", "muelle", "--outcome", "no_answer", "--db", db],
                           input="2\n")
    assert r.exit_code == 0, r.output
    conn = store.init_db(db)
    assert conn.execute("SELECT COUNT(*) FROM contact_attempts").fetchone()[0] == 1
    conn.close()


def test_log_call_no_match_errors(tmp_path):
    db = str(tmp_path / "c.db"); _seed(db, "Behrens")
    r = CliRunner().invoke(cli, ["log-call", "zzz", "--outcome", "no_answer", "--db", db])
    assert r.exit_code == 1
    assert "no provider" in r.output.lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_log_call.py -v`
Expected: FAIL (`No such command 'log-call'`).

- [ ] **Step 3: Write minimal implementation**

```python
# therapy/cli/log_call.py
from __future__ import annotations

import click

from therapy import ui
from therapy.store import PHONE_OUTCOMES, callable_targets, init_db, log_call


@click.command(name="log-call")
@click.argument("search")
@click.option("--outcome", type=click.Choice(PHONE_OUTCOMES), required=True,
              help="Call outcome.")
@click.option("--note", default=None, help="Optional free-text note.")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True,
              help="SQLite database path.")
def log_call_cmd(search: str, outcome: str, note: str | None, db: str) -> None:
    """Log a phone call to a provider matched by name/phone."""
    conn = init_db(db)
    try:
        matches = callable_targets(conn, search)
        if not matches:
            ui.print_error(f"No provider matches {search!r}.")
            raise SystemExit(1)
        if len(matches) == 1:
            chosen = matches[0]
        else:
            chosen = _disambiguate(matches)
        log_call(conn, chosen.provider_uid, outcome, note)
    finally:
        conn.close()
    name = ", ".join(p for p in (chosen.full_last_name, chosen.vorname) if p)
    ui.success(f"Logged '{outcome}' for {name} ({chosen.tel or 'no phone'}).")


def _disambiguate(matches: list) -> object:
    grid = ui.Table.grid(padding=(0, 2))
    grid.add_column(style="label", justify="right")
    grid.add_column()
    for i, p in enumerate(matches, start=1):
        label = ", ".join(x for x in (p.full_last_name, p.vorname) if x)
        loc = " ".join(x for x in (str(p.plz or "").strip(), p.ort or "") if x)
        grid.add_row(str(i), ui.Text(f"{label}  {p.tel or ''}  {loc}", style="value"))
    ui.console.print(ui.Panel(grid, title="multiple matches", border_style="info",
                              box=ui.box.ROUNDED, expand=False))
    idx = click.prompt("Which provider? (number)", type=click.IntRange(1, len(matches)))
    return matches[idx - 1]
```

Register in `therapy/cli/__init__.py` (append):

```python
import therapy.cli.log_call as _log_call_module

cli.add_command(_log_call_module.log_call_cmd)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/cli/test_log_call.py -v`
Expected: PASS. Then `uv run therapy log-call --help` shows `--outcome` choices.

- [ ] **Step 5: Commit**

```bash
git add therapy/cli/log_call.py therapy/cli/__init__.py tests/cli/test_log_call.py
git commit -m "feat: therapy log-call command (name/phone match + disambiguation)"
```

---

### Task 4: `call-list` + `calls` commands + renderers + outcome styles

**Files:**
- Create: `therapy/cli/call_list.py`
- Modify: `therapy/ui.py`, `therapy/cli/__init__.py`
- Test: `tests/cli/test_call_list.py`

**Interfaces:**
- Consumes: `store.call_list_rows`, `store.recent_attempts`, `store.callable_providers` (Spec B), `ui`.
- Produces:
  - `ui.PHONE_OUTCOME_STYLES: dict[str, str]`, `ui.render_call_list(rows)`, `ui.render_calls(rows)`.
  - `call-list` and `calls` Click commands.

- [ ] **Step 1: Write the failing test**

```python
# tests/cli/test_call_list.py
from click.testing import CliRunner

from therapy import store
from therapy.cli import cli
from therapy.models import Provider


def _seed(db):
    conn = store.init_db(db)
    for i, n in enumerate(["Behrens", "Albrecht"]):
        store.upsert_providers(conn, [Provider.from_kvs({
            "anrede": "Frau", "name": n, "vorname": "A", "tel": f"0341 {i}",
            "plz": "04103", "strasse": "S", "hausnummer": str(i), "ort": "Leipzig"})])
    store.log_call(conn, Provider.from_kvs({
        "anrede": "Frau", "name": "Behrens", "vorname": "A", "plz": "04103",
        "strasse": "S", "hausnummer": "0", "ort": "Leipzig"}).provider_uid, "reached_full")
    conn.close()


def test_call_list_shows_worklist(tmp_path):
    db = str(tmp_path / "a.db"); _seed(db)
    r = CliRunner().invoke(cli, ["call-list", "--db", db])
    assert r.exit_code == 0, r.output
    assert "Albrecht" in r.output and "Behrens" in r.output


def test_call_list_uncontacted_filter(tmp_path):
    db = str(tmp_path / "b.db"); _seed(db)
    r = CliRunner().invoke(cli, ["call-list", "--uncontacted", "--db", db])
    assert r.exit_code == 0
    assert "Albrecht" in r.output and "Behrens" not in r.output


def test_calls_view_lists_attempts(tmp_path):
    db = str(tmp_path / "c.db"); _seed(db)
    r = CliRunner().invoke(cli, ["calls", "--db", db])
    assert r.exit_code == 0
    assert "reached_full" in r.output or "reached full" in r.output
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_call_list.py -v`
Expected: FAIL (`No such command 'call-list'`).

- [ ] **Step 3: Write minimal implementation**

In `therapy/ui.py` add the styles + renderers:

```python
PHONE_OUTCOME_STYLES: dict[str, str] = {
    "reached_appointment": "bold green",
    "reached_waitlist": "green",
    "reached_callback": "yellow",
    "no_answer": "yellow",
    "voicemail_left": "yellow",
    "reached_full": "red3",
    "reached_declined": "red3",
}


def render_call_list(rows: Iterable[Mapping[str, Any]]) -> None:
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True,
                  caption_style="table.caption")
    table.add_column("Name", no_wrap=True, overflow="ellipsis", ratio=2)
    table.add_column("Phone", style="success", no_wrap=True)
    table.add_column("Location", style="muted", no_wrap=True, overflow="ellipsis", ratio=1)
    table.add_column("Last call", no_wrap=True)
    n = 0
    for r in rows:
        n += 1
        name = ", ".join(p for p in (_get(r, "name"), _get(r, "vorname")) if p)
        loc = " ".join(p for p in (str(_get(r, "plz") or "").strip(), _get(r, "ort") or "") if p)
        outcome = _get(r, "last_outcome")
        if outcome:
            last = Text(outcome.replace("_", " "), style=PHONE_OUTCOME_STYLES.get(outcome, "info"))
            last.append(f"  {_short_dt(_get(r, 'last_at'))}", style="muted")
        else:
            last = Text("— not called", style="muted")
        table.add_row(_txt(name), _txt(_get(r, "tel") or "—"), _txt(loc), last)
    table.caption = f"{n} provider{'' if n == 1 else 's'} with a phone"
    console.print(table)


def render_calls(rows: Iterable[Mapping[str, Any]]) -> None:
    table = Table(box=box.SIMPLE_HEAVY, header_style="heading", expand=True,
                  caption_style="table.caption")
    table.add_column("When", style="muted", no_wrap=True)
    table.add_column("Outcome", no_wrap=True)
    table.add_column("Provider", no_wrap=True, overflow="ellipsis", ratio=1)
    table.add_column("Note", no_wrap=True, overflow="ellipsis", ratio=2)
    n = 0
    for r in rows:
        n += 1
        name = ", ".join(p for p in (_get(r, "name"), _get(r, "vorname")) if p)
        outcome = _get(r, "outcome") or ""
        table.add_row(
            _short_dt(_get(r, "attempted_at")),
            Text(outcome.replace("_", " "), style=PHONE_OUTCOME_STYLES.get(outcome, "info")),
            _txt(name or _get(r, "provider_uid")),
            Text(str(_get(r, "note") or ""), style="muted"),
        )
    table.caption = f"{n} call{'' if n == 1 else 's'} logged"
    console.print(table)
```

Create `therapy/cli/call_list.py`:

```python
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import click

from therapy import ui
from therapy.store import call_list_rows, callable_providers, init_db, recent_attempts

_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True,
           help="SQLite database path.")
_BERLIN = ZoneInfo("Europe/Berlin")


@click.command(name="call-list")
@click.option("--db", **_DB)
@click.option("--uncontacted", is_flag=True, help="Only providers never called.")
@click.option("--reachable-now", is_flag=True, help="Only those whose phone window is open now.")
def call_list_cmd(db: str, uncontacted: bool, reachable_now: bool) -> None:
    """Phone worklist: providers with a phone, uncontacted first."""
    conn = init_db(db)
    try:
        rows = call_list_rows(conn, uncontacted_only=uncontacted)
        if reachable_now:
            now = dt.datetime.now(_BERLIN)
            reachable = {
                h["provider_uid"]
                for h in callable_providers(conn, weekday=now.weekday(),
                                            time_hhmm=now.strftime("%H:%M"))
            }
            rows = [r for r in rows if r["provider_uid"] in reachable]
    finally:
        conn.close()
    if not rows:
        ui.info("No providers with a phone to call.")
        return
    ui.render_call_list(rows)


@click.command(name="calls")
@click.option("--db", **_DB)
@click.option("--outcome", default=None, help="Filter by outcome.")
@click.option("--limit", type=int, default=20, show_default=True, help="Max rows.")
def calls_cmd(db: str, outcome: str | None, limit: int) -> None:
    """Recent logged phone call attempts."""
    conn = init_db(db)
    try:
        rows = recent_attempts(conn, limit=limit, outcome=outcome)
    finally:
        conn.close()
    if not rows:
        ui.info("No calls logged yet.")
        return
    ui.render_calls(rows)
```

Register both in `therapy/cli/__init__.py` (append):

```python
import therapy.cli.call_list as _call_list_module

cli.add_command(_call_list_module.call_list_cmd)
cli.add_command(_call_list_module.calls_cmd)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/cli/test_call_list.py -v`
Expected: PASS. Then `uv run therapy --help` lists `call-list` and `calls`.

- [ ] **Step 5: Commit**

```bash
git add therapy/cli/call_list.py therapy/ui.py therapy/cli/__init__.py tests/cli/test_call_list.py
git commit -m "feat: call-list worklist + calls view + phone outcome styles/renderers"
```

---

### Task 5: Phone section in `status`

**Files:**
- Modify: `therapy/ui.py`, `therapy/cli/inspect.py`
- Test: `tests/cli/test_inspect_cli.py`

**Interfaces:**
- Consumes: `store.count_providers_with_phone`, `store.count_uncontacted_phone`, `store.phone_outcome_counts`, `ui.PHONE_OUTCOME_STYLES`.
- Produces: `ui.render_phone_status(with_phone: int, uncontacted: int, outcome_counts: Mapping[str, int]) -> None`; the `status` command renders it after the existing panels.

- [ ] **Step 1: Write the failing test**

```python
# add to tests/cli/test_inspect_cli.py
def test_status_shows_phone_section(tmp_path):
    from click.testing import CliRunner
    from therapy import store
    from therapy.cli import cli
    from therapy.models import Provider
    db = str(tmp_path / "p.db")
    conn = store.init_db(db)
    p = Provider.from_kvs({"anrede": "Frau", "name": "Behrens", "vorname": "A",
                           "tel": "0341 1", "plz": "04103", "strasse": "S",
                           "hausnummer": "1", "ort": "Leipzig"})
    store.upsert_providers(conn, [p])
    store.log_call(conn, p.provider_uid, "reached_appointment")
    conn.close()
    r = CliRunner().invoke(cli, ["status", "--db", db])
    assert r.exit_code == 0, r.output
    assert "Phone" in r.output  # the phone section heading
    assert "with phone" in r.output.lower() or "uncontacted" in r.output.lower()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_inspect_cli.py -k phone -v`
Expected: FAIL (no phone section).

- [ ] **Step 3: Write minimal implementation**

In `therapy/ui.py`:

```python
def render_phone_status(
    with_phone: int, uncontacted: int, outcome_counts: Mapping[str, int]
) -> None:
    """Phone-channel funnel: reachable inventory + breakdown by latest call outcome."""
    parts: list[Any] = [_heading("Phone")]
    called = with_phone - uncontacted
    summary = (
        Text(f"{with_phone} with phone", "value")
        + Text("  ·  ", "muted")
        + Text(f"{called} called", "info" if called else "muted")
        + Text("  ·  ", "muted")
        + Text(f"{uncontacted} uncontacted", "warning" if uncontacted else "muted")
    )
    parts.append(summary)
    counts = dict(outcome_counts or {})
    if counts:
        top = max(counts.values())
        ranked = sorted(
            counts.items(),
            key=lambda kv: (list(PHONE_OUTCOME_STYLES).index(kv[0])
                            if kv[0] in PHONE_OUTCOME_STYLES else 99, -kv[1]),
        )
        grid = Table.grid(padding=(0, 2))
        grid.add_column(no_wrap=True)
        grid.add_column(justify="right", no_wrap=True)
        grid.add_column(no_wrap=True)
        for outcome, n in ranked:
            style = PHONE_OUTCOME_STYLES.get(outcome, "info")
            grid.add_row(Text(outcome.replace("_", " "), style=style),
                         Text(f"{n:,}", style=style), _bar(n / top, 18, style))
        parts += [Text(""), grid]
    console.print(
        Panel(Group(*parts), title="phone status", title_align="left",
              border_style="table.title", box=box.ROUNDED, expand=False, padding=(1, 2))
    )
```

In `therapy/cli/inspect.py` `status`: import the three counts and render the section. Add to the imports from `therapy.store`:

```python
    count_providers_with_phone,
    count_uncontacted_phone,
    phone_outcome_counts,
```

In the `status` function, gather inside the `try` block and render after the existing
`ui.render_status(...)` / `by_source` panel:

```python
        with_phone = count_providers_with_phone(conn)
        uncontacted_phone = count_uncontacted_phone(conn)
        phone_outcomes = phone_outcome_counts(conn)
```

After the `by_source` panel block:

```python
    if with_phone:
        ui.render_phone_status(with_phone, uncontacted_phone, phone_outcomes)
```

(Move the three `count_*` calls inside the `try` and the `render_phone_status` call after
`conn.close()`, mirroring how `by_source` is gathered in the `try` and rendered after.)

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/cli/test_inspect_cli.py -v`
Expected: PASS (existing status tests still pass + the new one).

- [ ] **Step 5: Commit**

```bash
git add therapy/ui.py therapy/cli/inspect.py tests/cli/test_inspect_cli.py
git commit -m "feat: phone section in status (unified email+phone funnel)"
```

---

### Task 6: Docs + final verification

**Files:**
- Modify: `CLAUDE.md`, `therapy/docs.md`, `README.md` (if it lists commands)

- [ ] **Step 1: Document the new commands in `CLAUDE.md`**

Add under Commands:

```bash
uv run therapy call-list                     # phone worklist, uncontacted first
uv run therapy call-list --reachable-now     # only those reachable by phone right now
uv run therapy log-call "behrens" --outcome reached_full --note "voll"  # log a call
uv run therapy calls --outcome reached_appointment   # recent logged calls
```

Add an Architecture note: phone contact is tracked in an append-only `contact_attempts`
table (channel='phone', `PHONE_OUTCOMES`), separate from the email-keyed `contact_log`;
`log-call` records outcomes, `call-list` is the worklist, `calls` lists attempts, and
`status` shows a unified email+phone funnel.

- [ ] **Step 2: Update `therapy/docs.md`**

Add one-line responsibilities for `therapy/cli/log_call.py` and `therapy/cli/call_list.py`;
note the `contact_attempts` table + phone helpers on the `store.py` line and the new phone
renderers on the `ui.py` line.

- [ ] **Step 3: Final verification**

Run: `uv run pytest -v` → all pass, pristine.
Run: `uv run therapy --help` → `log-call`, `call-list`, `calls` listed.

- [ ] **Step 4: Commit**

```bash
git add CLAUDE.md therapy/docs.md README.md
git commit -m "docs: document phone contact tracking (log-call, call-list, calls, status)"
```

---

## Self-Review

**1. Spec coverage:**
- `contact_attempts` table + `PHONE_OUTCOMES` → Task 1. ✓
- `log_call` + query helpers (`recent_attempts`, `call_list_rows`, `phone_outcome_counts`, `count_providers_with_phone`, `count_uncontacted_phone`, `callable_targets`) → Tasks 1–2. ✓
- `log-call` (search + disambiguation + no-match) → Task 3. ✓
- `call-list` (uncontacted-first, `--uncontacted`, `--reachable-now`) + `calls` → Task 4. ✓
- Unified funnel (phone section in `status`) → Task 5. ✓
- Per-outcome colours (`PHONE_OUTCOME_STYLES`) → Task 4. ✓
- Additive / email untouched → no task modifies `contact_log`/`send`/`check`/`analyze`/`responses`. ✓
- Error handling (bad outcome → ValueError + click.Choice; no-match exit 1; empty views friendly) → Tasks 1/3/4. ✓
- Tests offline → every task. ✓

**2. Placeholder scan:** No TBD/"add error handling"/"similar to"; every code step has complete code.

**3. Type consistency:** `PHONE_OUTCOMES` tuple identical in Tasks 1/3; `log_call(conn, provider_uid, outcome, note=None)` consistent (Task 1 def, Tasks 3 call); `call_list_rows(conn, uncontacted_only=False)` and `recent_attempts(conn, limit=20, outcome=None)` match between Task 2 (def) and Task 4 (call); `callable_targets(conn, term)->list[Provider]` consistent (Task 2 def, Task 3 use); `render_call_list`/`render_calls`/`render_phone_status`/`PHONE_OUTCOME_STYLES` defined in Task 4/5 and used there; `callable_providers(conn, weekday, time_hhmm)` (Spec B) call in Task 4 matches its signature. `provider_from_row` reused for `callable_targets`.

**Note for the implementer:** `tests/cli/test_inspect_cli.py` already exists (Spec A added a source-breakdown test there); add the phone test to it without disturbing existing status assertions.
