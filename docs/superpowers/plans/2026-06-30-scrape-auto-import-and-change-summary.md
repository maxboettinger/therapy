# Scrape Auto-Import + Rich Change Summary Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `therapy scrape` and `therapy scrape-kvs` auto-import their results into the SQLite catalogue (still writing the JSON file), and report the actual catalogue change (new / updated / unchanged rows + emailable-inbox delta) after every import.

**Architecture:** `upsert_providers` gains a returned `UpsertStats` report (new/updated/unchanged classification computed from the pre-write row it already fetches, plus emailable before/after). A single `ui.render_import_summary` Panel renders it. A thin `apply_providers_to_db` coordinator wraps open/upsert/close so `ingest`, `scrape`, and `scrape-kvs` share one code path. The scrape commands gain `--db` / `--no-db` options.

**Tech Stack:** Python 3.14, uv, Click, rich, SQLite (stdlib `sqlite3`), pytest.

## Global Constraints

- Run everything through `uv run` (e.g. `uv run pytest`).
- All user-facing output goes through `therapy/ui.py` (rich) — no bare `print`/`click.echo`. Reference Theme style names, not raw colours. Wrap dynamic strings in `rich.text.Text`.
- Modules use `from __future__ import annotations` and modern type hints (`X | None`).
- The DB (`data/outreach.db`) and `.env` are gitignored — never commit them. Tests must never write to the real `data/outreach.db`: always pass a `tmp_path` DB or `--no-db`.
- TDD: write the failing test first, watch it fail, then implement. Commit after each task.

---

### Task 1: `UpsertStats` and `upsert_providers` returns a change report

**Files:**
- Modify: `therapy/store.py` (add dataclass + imports near top; change `upsert_providers`, lines ~283-353)
- Test: `tests/test_store.py`

**Interfaces:**
- Produces: `UpsertStats` (frozen dataclass) with fields `total: int`, `new: int`, `updated: int`, `unchanged: int`, `by_source: dict[str, int]`, `emailable_before: int`, `emailable_after: int`. `upsert_providers(conn, providers) -> UpsertStats` (was `-> None`; existing callers that ignore the return value keep working).

- [ ] **Step 1: Write the failing tests**

Add to `tests/test_store.py` (the `conn` fixture and `_provider` helper already exist there):

```python
def test_upsert_stats_counts_new(conn):
    stats = store.upsert_providers(conn, [_provider(1, email="a@b.de"), _provider(2)])
    assert stats.total == 2
    assert stats.new == 2
    assert stats.updated == 0
    assert stats.unchanged == 0
    assert stats.by_source == {"116117": 2}
    assert stats.emailable_before == 0
    assert stats.emailable_after == 1  # only praxis 1 has an email


def test_upsert_stats_counts_unchanged_on_identical_reinsert(conn):
    store.upsert_providers(conn, [_provider(1, email="a@b.de")])
    stats = store.upsert_providers(conn, [_provider(1, email="a@b.de")])
    assert stats.new == 0
    assert stats.updated == 0
    assert stats.unchanged == 1
    assert stats.emailable_before == 1
    assert stats.emailable_after == 1


def test_upsert_stats_counts_updated_on_content_change(conn):
    store.upsert_providers(conn, [_provider(1, email="a@b.de")])
    # same provider_uid (name+address unchanged), but tel differs -> updated
    stats = store.upsert_providers(conn, [_provider(1, email="a@b.de", tel="030 999")])
    assert stats.new == 0
    assert stats.updated == 1
    assert stats.unchanged == 0
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/test_store.py -k upsert_stats -v`
Expected: FAIL with `AttributeError: 'NoneType' object has no attribute 'total'` (upsert_providers returns None).

- [ ] **Step 3: Add the dataclass and imports**

At the top of `therapy/store.py`, add to the imports (after the existing `import sqlite3` / stdlib block):

```python
from collections import Counter
from dataclasses import dataclass
```

Then add this dataclass just above `def init_db(` (after the `_CREATE_*` constants):

```python
@dataclass(frozen=True)
class UpsertStats:
    """Outcome of an ``upsert_providers`` call, for a human-readable import summary."""
    total: int                 # providers processed (new + updated + unchanged)
    new: int                   # provider_uid not previously in the DB
    updated: int               # existed, but merged content differs from stored
    unchanged: int             # existed, merged content identical to stored
    by_source: dict[str, int]  # incoming composition, e.g. {"116117": 218}
    emailable_before: int      # distinct emailable inboxes in the DB before the upsert
    emailable_after: int       # distinct emailable inboxes in the DB after the upsert
```

- [ ] **Step 4: Make `upsert_providers` classify and return stats**

Replace the body of `upsert_providers` (keep the docstring) so it classifies each provider before writing and returns `UpsertStats`. The INSERT statement is unchanged — only the surrounding loop and the return are new:

```python
def upsert_providers(conn: sqlite3.Connection, providers: list[Provider]) -> UpsertStats:
    """...keep existing docstring..."""
    from therapy.ingest import merge_providers  # local import — avoids future cycle risk

    emailable_before = len(emailable_providers(conn))
    new = updated = unchanged = 0
    merged_list: list[Provider] = []
    for incoming in providers:
        existing_row = conn.execute(
            "SELECT * FROM providers WHERE provider_uid=?", (incoming.provider_uid,)
        ).fetchone()
        if existing_row is not None:
            existing = provider_from_row(existing_row)
            merged = merge_providers([incoming, existing])[0]
            if _provider_params(merged) == _provider_params(existing):
                unchanged += 1
            else:
                updated += 1
        else:
            merged = incoming
            new += 1

        params = _provider_params(merged)
        conn.execute(
            """
            INSERT INTO providers (
                provider_uid, praxis_id, source, anrede, titel, vorname, name, namezusatz,
                geschlecht, email, tel, fax, handy, web, strasse, hausnummer, plz, ort,
                lat, lon, distance_m, geoeffnet, fachgebiete, psy, sprechzeiten,
                sources_json, raw_json, last_seen_at, last_synced_at
            ) VALUES (
                :provider_uid, :praxis_id, :source, :anrede, :titel, :vorname, :name,
                :namezusatz, :geschlecht, :email, :tel, :fax, :handy, :web, :strasse,
                :hausnummer, :plz, :ort, :lat, :lon, :distance_m, :geoeffnet, :fachgebiete,
                :psy, :sprechzeiten, :sources_json, :raw_json, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT(provider_uid) DO UPDATE SET
                praxis_id=COALESCE(excluded.praxis_id, providers.praxis_id),
                source=excluded.source,
                anrede=excluded.anrede, titel=excluded.titel, vorname=excluded.vorname,
                name=excluded.name, namezusatz=excluded.namezusatz,
                geschlecht=excluded.geschlecht,
                email=excluded.email, tel=excluded.tel,
                fax=excluded.fax, handy=excluded.handy, web=excluded.web,
                strasse=excluded.strasse, hausnummer=excluded.hausnummer, plz=excluded.plz,
                ort=excluded.ort,
                lat=COALESCE(excluded.lat, providers.lat),
                lon=COALESCE(excluded.lon, providers.lon),
                distance_m=COALESCE(excluded.distance_m, providers.distance_m),
                geoeffnet=excluded.geoeffnet, fachgebiete=excluded.fachgebiete,
                psy=excluded.psy, sprechzeiten=excluded.sprechzeiten,
                sources_json=excluded.sources_json, raw_json=excluded.raw_json,
                last_seen_at=CURRENT_TIMESTAMP, last_synced_at=CURRENT_TIMESTAMP
            """,
            params,
        )
        merged_list.append(merged)
    conn.commit()

    for p in merged_list:
        for source, slots in slots_from_provider(p).items():
            replace_availability(conn, p.provider_uid, source, slots)

    emailable_after = len(emailable_providers(conn))
    return UpsertStats(
        total=len(providers), new=new, updated=updated, unchanged=unchanged,
        by_source=dict(Counter(p.source for p in providers)),
        emailable_before=emailable_before, emailable_after=emailable_after,
    )
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/test_store.py -v`
Expected: PASS (new `upsert_stats` tests + all existing store tests still green).

- [ ] **Step 6: Commit**

```bash
git add therapy/store.py tests/test_store.py
git commit -m "feat: upsert_providers returns UpsertStats change report"
```

---

### Task 2: `render_import_summary` renderer

**Files:**
- Modify: `therapy/ui.py` (add `TYPE_CHECKING` to the typing import on line ~20; add the renderer)
- Test: `tests/test_ui_import_summary.py` (create)

**Interfaces:**
- Consumes: `UpsertStats` from `therapy.store` (Task 1).
- Produces: `render_import_summary(stats: UpsertStats, *, db_path: str) -> None` — prints a Panel to `ui.console`.

- [ ] **Step 1: Write the failing test**

Create `tests/test_ui_import_summary.py`:

```python
from __future__ import annotations

from therapy import ui
from therapy.store import UpsertStats


def test_render_import_summary_shows_counts_and_delta():
    stats = UpsertStats(
        total=218, new=0, updated=4, unchanged=214,
        by_source={"116117": 218}, emailable_before=109, emailable_after=109,
    )
    with ui.console.capture() as cap:
        ui.render_import_summary(stats, db_path="data/outreach.db")
    out = cap.get()
    assert "New" in out and "Updated" in out and "Unchanged" in out
    assert "218" in out and "4" in out and "214" in out
    assert "109 → 109" in out
    assert "data/outreach.db" in out
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/test_ui_import_summary.py -v`
Expected: FAIL with `AttributeError: module 'therapy.ui' has no attribute 'render_import_summary'`.

- [ ] **Step 3: Implement the renderer**

In `therapy/ui.py`, change the typing import line:

```python
from typing import Any
```
to:
```python
from typing import TYPE_CHECKING, Any
```

Add near the other module-level imports (after the `from typing import ...` line is fine), guarded so it never couples at runtime:

```python
if TYPE_CHECKING:
    from therapy.store import UpsertStats
```

Then add the renderer (place it just after `render_status`, around line 237):

```python
def render_import_summary(stats: UpsertStats, *, db_path: str) -> None:
    """Panel summarising a catalogue import: new/updated/unchanged + emailable delta."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style="label", justify="right", no_wrap=True)
    grid.add_column()

    by_source = "  ".join(f"{s} {n}" for s, n in sorted(stats.by_source.items()))
    grid.add_row("In file(s)", Text(f"{stats.total}", "value") + Text(f"  ({by_source})", "muted"))
    grid.add_row("New", Text(f"{stats.new}", "success" if stats.new else "muted"))
    grid.add_row("Updated", Text(f"{stats.updated}", "info" if stats.updated else "muted"))
    grid.add_row("Unchanged", Text(f"{stats.unchanged}", "muted"))

    delta = stats.emailable_after - stats.emailable_before
    delta_txt = Text(f"  ({'+' if delta >= 0 else ''}{delta})", "success" if delta > 0 else "muted")
    grid.add_row(
        "Emailable",
        Text(f"{stats.emailable_before} → {stats.emailable_after}", "value") + delta_txt,
    )
    grid.add_row("Database", Text(db_path, "muted"))

    console.print(Panel(grid, title="catalogue updated", title_align="left",
                        border_style="success", box=box.ROUNDED, expand=False, padding=(1, 2)))
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest tests/test_ui_import_summary.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add therapy/ui.py tests/test_ui_import_summary.py
git commit -m "feat: render_import_summary panel for catalogue imports"
```

---

### Task 3: `apply_providers_to_db` coordinator + `ingest` uses the rich summary

**Files:**
- Modify: `therapy/ingest.py` (add coordinator + imports)
- Modify: `therapy/cli/ingest.py` (use coordinator + renderer)
- Test: `tests/cli/test_ingest_cli.py` (update assertion)

**Interfaces:**
- Consumes: `UpsertStats`, `init_db`, `upsert_providers` from `therapy.store`; `render_import_summary` from `therapy.ui`.
- Produces: `apply_providers_to_db(providers: list[Provider], db: str) -> UpsertStats`.

- [ ] **Step 1: Write the failing test (update the existing one)**

Replace the body of `test_ingest_loads_into_db` in `tests/cli/test_ingest_cli.py` so it asserts the new summary output:

```python
def test_ingest_loads_into_db(tmp_path):
    page = tmp_path / "p.json"
    _write_page(page, {"id": "1", "anrede": "Frau", "name": "Behrens", "email": "a@b.de"})
    db = tmp_path / "out.db"
    result = CliRunner().invoke(cli, ["ingest", str(page), "--db", str(db)])
    assert result.exit_code == 0, result.output
    assert "New" in result.output            # rich import summary, not the old one-liner
    assert "catalogue updated" in result.output
    conn = init_db(str(db))
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    conn.close()
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/cli/test_ingest_cli.py -v`
Expected: FAIL (output still says "Ingested 1 providers", lacks "catalogue updated").

- [ ] **Step 3: Add the coordinator to `therapy/ingest.py`**

Add to the imports at the top of `therapy/ingest.py`:

```python
from therapy.store import UpsertStats, init_db, upsert_providers
```

Add this function at the end of the module:

```python
def apply_providers_to_db(providers: list[Provider], db: str) -> UpsertStats:
    """Open the DB, upsert the providers, close, and return the change report."""
    conn = init_db(db)
    try:
        return upsert_providers(conn, providers)
    finally:
        conn.close()
```

- [ ] **Step 4: Rewrite `therapy/cli/ingest.py` to use it**

Replace the whole file with:

```python
from __future__ import annotations

import click

from therapy import ui
from therapy.ingest import apply_providers_to_db, load_providers


@click.command()
@click.argument("json_paths", nargs=-1, required=True, metavar="JSON...")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")
def ingest(json_paths: tuple[str, ...], db: str) -> None:
    """Merge hand-saved 116117 and/or KVS JSON file(s) into the provider catalogue.

    The `scrape` and `scrape-kvs` commands import automatically; use `ingest` only for
    JSON you captured manually.
    """
    providers = load_providers(*json_paths)
    stats = apply_providers_to_db(providers, db)
    ui.render_import_summary(stats, db_path=db)
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest tests/cli/test_ingest_cli.py tests/test_ingest.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add therapy/ingest.py therapy/cli/ingest.py tests/cli/test_ingest_cli.py
git commit -m "feat: ingest renders rich import summary via apply_providers_to_db"
```

---

### Task 4: `scrape` (116117) auto-imports with `--db` / `--no-db`

**Files:**
- Modify: `therapy/cli/scrape.py` (add options + import block after writing the file)
- Test: `tests/cli/test_scrape_cli.py` (update existing test, add two new)

**Interfaces:**
- Consumes: `apply_providers_to_db`, `load_providers` from `therapy.ingest`; `render_import_summary` from `therapy.ui`.
- Produces: `scrape` CLI now imports into the DB by default; `--no-db` skips it.

- [ ] **Step 1: Write the failing tests**

In `tests/cli/test_scrape_cli.py`, FIRST update the existing `test_scrape_writes_output` to pass `--no-db` (it only checks the file; without `--no-db` it would now mutate the real `data/outreach.db`):

```python
def test_scrape_writes_output(tmp_path, monkeypatch):
    out = tmp_path / "results.json"
    monkeypatch.setattr(
        "therapy.cli.scrape.crawl_area",
        lambda *a, **k: [{"id": "1", "name": "X", "lat": 51.3, "lon": 12.3, "email": "a@b.de"}],
    )
    monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: types.SimpleNamespace(search=object()))
    result = CliRunner().invoke(
        cli, ["scrape", "--lat", "51.3", "--lon", "12.3", "--radius", "5",
              "--out", str(out), "--no-db"]
    )
    assert result.exit_code == 0, result.output
    assert out.exists()
    assert "1 unique providers" in result.output
```

Then ADD:

```python
def test_scrape_imports_into_db_by_default(tmp_path, monkeypatch):
    out = tmp_path / "results.json"
    db = tmp_path / "out.db"
    monkeypatch.setattr(
        "therapy.cli.scrape.crawl_area",
        lambda *a, **k: [{"id": "1", "anrede": "Frau", "name": "X",
                          "lat": 51.3, "lon": 12.3, "email": "a@b.de"}],
    )
    monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: types.SimpleNamespace(search=object()))
    result = CliRunner().invoke(
        cli, ["scrape", "--lat", "51.3", "--lon", "12.3", "--radius", "5",
              "--out", str(out), "--db", str(db)]
    )
    assert result.exit_code == 0, result.output
    assert "catalogue updated" in result.output
    from therapy.store import init_db
    conn = init_db(str(db))
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    conn.close()


def test_scrape_no_db_does_not_create_db(tmp_path, monkeypatch):
    out = tmp_path / "results.json"
    db = tmp_path / "out.db"
    monkeypatch.setattr(
        "therapy.cli.scrape.crawl_area",
        lambda *a, **k: [{"id": "1", "anrede": "Frau", "name": "X",
                          "lat": 51.3, "lon": 12.3, "email": "a@b.de"}],
    )
    monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: types.SimpleNamespace(search=object()))
    result = CliRunner().invoke(
        cli, ["scrape", "--lat", "51.3", "--lon", "12.3", "--radius", "5",
              "--out", str(out), "--db", str(db), "--no-db"]
    )
    assert result.exit_code == 0, result.output
    assert not db.exists()
    assert "catalogue updated" not in result.output
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/cli/test_scrape_cli.py -v`
Expected: FAIL with `no such option: --db` / `no such option: --no-db`.

- [ ] **Step 3: Implement the options and import block**

In `therapy/cli/scrape.py`, add to the imports at the top:

```python
from therapy.ingest import apply_providers_to_db, load_providers
```

Add a module constant next to `DEFAULT_OUT`:

```python
DEFAULT_DB = "data/outreach.db"
```

Add two options to the `scrape` command decorator (after the existing `--no-backup` option):

```python
@click.option("--db", default=DEFAULT_DB, envvar="OUTREACH_DB", show_default=True, help="SQLite database to import into.")
@click.option("--no-db", is_flag=True, help="Write the JSON file but do not import into the database.")
```

Add `db: str, no_db: bool` to the `scrape(...)` signature (append them to the parameter list).

At the very end of the function body (after the existing `ui.console.print(ui.Panel(summary, ...))` block), append:

```python
    if no_db:
        ui.info(f"Skipped DB import (--no-db). Run `therapy ingest {out_path}` to import later.")
        return
    try:
        providers = load_providers(str(out_path))
        stats = apply_providers_to_db(providers, db)
    except Exception as e:  # noqa: BLE001 — file is safe on disk; surface and let user recover
        ui.print_error(
            f"Scrape saved to {out_path} but the DB import failed: {e}",
            hint=f"Recover with: therapy ingest {out_path}",
        )
        raise SystemExit(1)
    ui.render_import_summary(stats, db_path=db)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/cli/test_scrape_cli.py -v`
Expected: PASS (all three tests).

- [ ] **Step 5: Commit**

```bash
git add therapy/cli/scrape.py tests/cli/test_scrape_cli.py
git commit -m "feat: scrape auto-imports into the DB (with --no-db opt-out)"
```

---

### Task 5: `scrape-kvs` auto-imports with `--db` / `--no-db`

**Files:**
- Modify: `therapy/cli/scrape_kvs.py` (add options + import block after writing the file)
- Test: `tests/cli/test_scrape_kvs.py` (update existing test, add two new)

**Interfaces:**
- Consumes: `apply_providers_to_db`, `load_providers` from `therapy.ingest`; `render_import_summary` from `therapy.ui`.
- Produces: `scrape-kvs` CLI now imports into the DB by default; `--no-db` skips it.

- [ ] **Step 1: Write the failing tests**

In `tests/cli/test_scrape_kvs.py`, FIRST update `test_scrape_kvs_writes_payload` to pass `--no-db` (it only checks the file):

```python
def test_scrape_kvs_writes_payload(tmp_path, monkeypatch):
    recs = [{"source": "kvs", "anrede": "Frau", "name": "Behrens", "vorname": "A",
             "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
             "tel": "0341 1"}]
    monkeypatch.setattr("therapy.cli.scrape_kvs.scrape_kvs", lambda *a, **k: recs)
    out = tmp_path / "kvs.json"
    result = CliRunner().invoke(
        cli, ["scrape-kvs", "--plz", "04103", "--radius", "5", "--out", str(out), "--no-db"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["source"] == "kvs"
    assert len(payload["providers"]) == 1
```

Then ADD:

```python
def test_scrape_kvs_imports_into_db_by_default(tmp_path, monkeypatch):
    recs = [{"source": "kvs", "anrede": "Frau", "name": "Behrens", "vorname": "A",
             "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
             "tel": "0341 1"}]
    monkeypatch.setattr("therapy.cli.scrape_kvs.scrape_kvs", lambda *a, **k: recs)
    out = tmp_path / "kvs.json"
    db = tmp_path / "out.db"
    result = CliRunner().invoke(
        cli, ["scrape-kvs", "--plz", "04103", "--radius", "5", "--out", str(out), "--db", str(db)]
    )
    assert result.exit_code == 0, result.output
    assert "catalogue updated" in result.output
    from therapy.store import init_db
    conn = init_db(str(db))
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    conn.close()


def test_scrape_kvs_no_db_does_not_create_db(tmp_path, monkeypatch):
    recs = [{"source": "kvs", "anrede": "Frau", "name": "Behrens", "vorname": "A",
             "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
             "tel": "0341 1"}]
    monkeypatch.setattr("therapy.cli.scrape_kvs.scrape_kvs", lambda *a, **k: recs)
    out = tmp_path / "kvs.json"
    db = tmp_path / "out.db"
    result = CliRunner().invoke(
        cli, ["scrape-kvs", "--plz", "04103", "--radius", "5",
              "--out", str(out), "--db", str(db), "--no-db"]
    )
    assert result.exit_code == 0, result.output
    assert not db.exists()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/cli/test_scrape_kvs.py -v`
Expected: FAIL with `no such option: --db`.

- [ ] **Step 3: Implement the options and import block**

In `therapy/cli/scrape_kvs.py`, add to the imports at the top:

```python
from therapy.ingest import apply_providers_to_db, load_providers
```

Add a constant next to `DEFAULT_OUT`:

```python
DEFAULT_DB = "data/outreach.db"
```

Add two options to the `scrape_kvs_cmd` decorator (after the existing `--dry-run` option):

```python
@click.option("--db", default=DEFAULT_DB, envvar="OUTREACH_DB", show_default=True, help="SQLite database to import into.")
@click.option("--no-db", is_flag=True, help="Write the JSON file but do not import into the database.")
```

Add `db: str, no_db: bool` to the `scrape_kvs_cmd(...)` signature.

Replace the final `ui.success(...)` line (currently "Scraped N KVS providers ... Run `therapy ingest` ...") with:

```python
    if no_db:
        ui.success(f"Scraped {len(records)} KVS providers into {out_path}.")
        ui.info(f"Skipped DB import (--no-db). Run `therapy ingest {out_path}` to import later.")
        return
    ui.success(f"Scraped {len(records)} KVS providers into {out_path}.")
    try:
        providers = load_providers(str(out_path))
        stats = apply_providers_to_db(providers, db)
    except Exception as e:  # noqa: BLE001 — file is safe on disk; surface and let user recover
        ui.print_error(
            f"Scrape saved to {out_path} but the DB import failed: {e}",
            hint=f"Recover with: therapy ingest {out_path}",
        )
        raise SystemExit(1)
    ui.render_import_summary(stats, db_path=db)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/cli/test_scrape_kvs.py -v`
Expected: PASS (all three tests).

- [ ] **Step 5: Commit**

```bash
git add therapy/cli/scrape_kvs.py tests/cli/test_scrape_kvs.py
git commit -m "feat: scrape-kvs auto-imports into the DB (with --no-db opt-out)"
```

---

### Task 6: Update docs and run the full suite

**Files:**
- Modify: `CLAUDE.md` (Commands block + Architecture notes)

- [ ] **Step 1: Update the Commands block in `CLAUDE.md`**

In the `## Commands` fenced block, update the scrape/ingest lines to reflect auto-import. Replace:

```bash
uv run therapy scrape --radius 10         # crawl 116117 -> data/search_results.json
uv run therapy ingest data/page1.json     # merge JSON page(s) into the DB
```
with:
```bash
uv run therapy scrape --radius 10         # crawl 116117 -> JSON + auto-import into the DB
uv run therapy scrape --radius 10 --no-db # crawl only; write JSON, leave the DB untouched
uv run therapy ingest data/page1.json     # import a HAND-SAVED JSON page (scrape auto-imports)
```

And in the KV-Sachsen block, replace:

```bash
uv run therapy scrape-kvs --plz 04103 --radius 5              # crawl KV-Sachsen -> data/kvs/kvs_results.json
uv run therapy ingest data/kvs/kvs_results.json               # merge KVS providers into the catalogue
```
with:
```bash
uv run therapy scrape-kvs --plz 04103 --radius 5             # crawl KV-Sachsen -> JSON + auto-import
uv run therapy scrape-kvs --plz 04103 --radius 5 --no-db     # crawl only; write JSON, skip DB import
```

- [ ] **Step 2: Update the Architecture note for `ingest.py` and the scrape commands**

In the `### Modules` list, update the `ingest.py` bullet to note that `scrape`/`scrape-kvs` now call `apply_providers_to_db` automatically and `ingest` is for hand-saved files. Add one sentence to the `store.py` bullet noting `upsert_providers` returns `UpsertStats` (new/updated/unchanged + emailable delta) rendered by `ui.render_import_summary`. Keep edits to one or two sentences each; match the existing terse style.

- [ ] **Step 3: Run the full suite**

Run: `uv run pytest`
Expected: PASS — all tests green (no network/browser is hit; scrape/KVS crawls are monkeypatched).

- [ ] **Step 4: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: scrape/scrape-kvs auto-import; ingest is for hand-saved JSON"
```

---

## Self-Review

**Spec coverage:**
- Goal 1 (report actual change) → Tasks 1 (stats) + 2 (renderer). ✓
- Goal 2 (auto-import with `--no-db`, file kept, `ingest` for hand-saved) → Tasks 3 (coordinator + ingest), 4 (scrape), 5 (scrape-kvs). ✓
- "Keep JSON file AND upsert" → Tasks 4/5 write the file first, then import. ✓
- "`--no-db` opt-out" → Tasks 4/5. ✓
- Error handling (file safe on disk, recover via `ingest`) → Tasks 4/5 try/except. ✓
- Emailable delta exercised with a shared inbox → Task 1 covers emailable via the email/no-email `_provider` cases; the rendered delta is covered in Task 2. (KVS bug is explicitly out of scope per the spec.)

**Placeholder scan:** No TBD/TODO; every code step shows complete code. ✓

**Type consistency:** `UpsertStats` fields are identical in Task 1 (definition), Task 2 (construction in test + renderer access), and Tasks 4/5 (passed through). `apply_providers_to_db(providers, db) -> UpsertStats` and `render_import_summary(stats, *, db_path=...)` signatures match across all call sites. ✓
