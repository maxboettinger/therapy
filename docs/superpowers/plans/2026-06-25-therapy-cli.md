# Therapy CLI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Unify the scrape, ingest, send, and migrate behaviors into one coherent, modular `therapy` Click CLI with read-only inspection commands, preserving the tested domain logic's behavior.

**Architecture:** Rename the `outreach/` package to `therapy/` and add a thin `therapy/cli/` layer of Click wrappers (one module per command group) that delegate to the unchanged domain functions. Config is lazy: `scrape` loads nothing, inspection/ingest/migrate take a `--db` path (Click `envvar`), and only `send` loads the full SMTP `Config`.

**Tech Stack:** Python 3.14, uv, Click, SQLite (stdlib), pytest + `click.testing.CliRunner`.

## Global Constraints

- Python `>=3.14`; run everything through `uv run`.
- Every module uses `from __future__ import annotations` and modern type hints (`X | None`).
- `data/outreach.db` and `.env` are gitignored — never commit them.
- This is real outreach to real people: live sending must stay behind `--yes` or an interactive confirmation; default to dry-run/test paths when verifying.
- The 116117 record `id`/`praxis_id` is positional; the `contact_log` is keyed on the lower-cased email — never change those identity rules.
- Console entry point is `therapy` (`[project.scripts] therapy = "therapy.cli:cli"`); also runnable as `python -m therapy`.
- CLI output uses `click.echo`/`click.secho` (not bare `print`) in the new `cli/` layer.

---

## File Structure

**Renamed (git mv, content imports updated):**
- `outreach/` → `therapy/` — all of: `config.py models.py ingest.py store.py mailer.py template.py runner.py scrape.py migrate.py __init__.py`

**Created:**
- `therapy/__main__.py` — `python -m therapy` entry.
- `therapy/cli/__init__.py` — root `click.group()` `cli`, `--version`, loads `.env`, registers subcommands.
- `therapy/cli/scrape.py` — `scrape` command (ports `scrape_all.py`).
- `therapy/cli/ingest.py` — `ingest` command.
- `therapy/cli/send.py` — `send` command with the confirm/dry-run guard.
- `therapy/cli/inspect.py` — `status`, `log`, `providers` commands.
- `therapy/cli/migrate.py` — `migrate` command.
- `tests/cli/__init__.py`
- `tests/cli/test_scrape_cli.py tests/cli/test_ingest_cli.py tests/cli/test_send_cli.py tests/cli/test_inspect_cli.py tests/cli/test_migrate_cli.py tests/cli/test_root_cli.py`

**Modified:**
- `tests/*.py` — import paths `outreach.` → `therapy.`
- `therapy/__init__.py` — add `__version__`.
- `therapy/store.py` — add inspection queries (`count_providers`, `count_contacts`, `recent_contacts`, `search_providers`).
- `therapy/runner.py` — add optional `confirm` hook to the live path.
- `pyproject.toml` — add `click`, add `[project.scripts]`, drop notebook-era deps.
- `CLAUDE.md`, `.env.example` — document the new entry point and `SCRAPE_*` vars.

**Deleted:**
- `send_outreach.py`, `scrape_all.py`

---

### Task 1: Rename package `outreach` → `therapy`

Mechanical rename of the domain package and all import references. No behavior change; the existing suite is the test.

**Files:**
- Move: `outreach/*` → `therapy/*`
- Modify: every `therapy/*.py` and `tests/*.py` import referencing `outreach`

**Interfaces:**
- Produces: the importable package `therapy` exposing `therapy.config`, `therapy.models`, `therapy.ingest`, `therapy.store`, `therapy.mailer`, `therapy.template`, `therapy.runner`, `therapy.scrape`, `therapy.migrate` with identical signatures to today's `outreach.*`.

- [ ] **Step 1: Move the package with git**

```bash
git mv outreach therapy
```

- [ ] **Step 2: Rewrite imports in package and tests**

```bash
# macOS/BSD sed: rewrite both `from outreach` and `outreach.` references.
grep -rl 'outreach' therapy tests | while read -r f; do
  sed -i '' -e 's/from outreach/from therapy/g' \
            -e 's/import outreach/import therapy/g' \
            -e 's/outreach\./therapy./g' "$f"
done
```

- [ ] **Step 3: Verify no stale references remain**

Run: `grep -rn 'outreach' therapy tests`
Expected: no output (exit code 1). If anything prints, fix it by hand.

- [ ] **Step 4: Run the full suite to verify the rename is behavior-neutral**

Run: `uv run pytest -q`
Expected: PASS — same count as before the rename (89 passed), 0 failures.

- [ ] **Step 5: Commit**

```bash
git add -A
git commit -m "refactor: rename outreach package to therapy"
```

---

### Task 2: CLI scaffolding — root group, version, entry points, deps

Create the empty Click root group and wire packaging so `therapy --version`/`--help` work. Subcommands are added in later tasks.

**Files:**
- Create: `therapy/cli/__init__.py`, `therapy/__main__.py`, `tests/cli/__init__.py`, `tests/cli/test_root_cli.py`
- Modify: `therapy/__init__.py`, `pyproject.toml`

**Interfaces:**
- Produces: `therapy.cli.cli` — a `click.Group`. `therapy.__version__: str`. A module-level `register(group)` is NOT used; subcommands attach via `cli.add_command(...)` calls placed in `therapy/cli/__init__.py` (filled in by later tasks).

- [ ] **Step 1: Write the failing test**

```python
# tests/cli/test_root_cli.py
from __future__ import annotations

from click.testing import CliRunner

from therapy import __version__
from therapy.cli import cli


def test_version_flag_prints_version():
    result = CliRunner().invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_help_lists_no_crash():
    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Usage" in result.output
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_root_cli.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'therapy.cli'` (and `click` import error until added).

- [ ] **Step 3: Add `click`, entry point, and drop notebook deps in `pyproject.toml`**

Replace the `dependencies` list and add a `[project.scripts]` table:

```toml
dependencies = [
    "click>=8.1",
    "python-dotenv>=1.0",
]

[project.scripts]
therapy = "therapy.cli:cli"
```

(Remove `beautifulsoup4`, `lxml`, `pandas`, `jupyter`, `ipykernel`, `openpyxl` — verified unused across `research/` and the codebase.)

- [ ] **Step 4: Sync the environment**

Run: `uv sync`
Expected: resolves and installs `click`; removes the dropped deps. No error.

- [ ] **Step 5: Add `__version__`**

```python
# therapy/__init__.py
__version__ = "0.1.0"
```

- [ ] **Step 6: Create the root group**

```python
# therapy/cli/__init__.py
from __future__ import annotations

import click
from dotenv import load_dotenv

from therapy import __version__

CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}


@click.group(context_settings=CONTEXT_SETTINGS)
@click.version_option(__version__, "--version", prog_name="therapy")
def cli() -> None:
    """Find a psychotherapy placement: scrape 116117, ingest, and send outreach."""
    # Populate os.environ from .env so every subcommand's `envvar=` options resolve.
    load_dotenv()


# Subcommands are registered here by later tasks via cli.add_command(...).
```

- [ ] **Step 7: Create the module entry point**

```python
# therapy/__main__.py
from __future__ import annotations

from therapy.cli import cli

if __name__ == "__main__":
    cli()
```

- [ ] **Step 8: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_root_cli.py -q`
Expected: PASS (2 passed).

- [ ] **Step 9: Commit**

```bash
git add therapy pyproject.toml uv.lock tests/cli
git commit -m "feat: add therapy CLI root group and packaging entry point"
```

---

### Task 3: `therapy scrape` command

Port `scrape_all.py` into a Click command. Defaults are Leipzig but overridable by flag or `SCRAPE_*` env var.

**Files:**
- Create: `therapy/cli/scrape.py`, `tests/cli/test_scrape_cli.py`
- Modify: `therapy/cli/__init__.py` (register), then delete `scrape_all.py` in Task 9

**Interfaces:**
- Consumes: `therapy.scrape.SearchClient`, `therapy.scrape.CrawlStats`, `therapy.scrape.crawl_area`, `therapy.scrape.finalize`.
- Produces: `therapy.cli.scrape.scrape` — a `click.Command`. Module constants `DEFAULT_LAT=51.3397`, `DEFAULT_LON=12.3731`, `DEFAULT_RADIUS_KM=25.0`, `DEFAULT_OUT="data/search_results.json"`, and `_estimate_tiles(radius_km: float) -> int`.

- [ ] **Step 1: Write the failing test**

```python
# tests/cli/test_scrape_cli.py
from __future__ import annotations

from click.testing import CliRunner

from therapy.cli import cli


def test_scrape_dry_run_makes_no_requests(monkeypatch):
    called = {"crawl": 0}

    def fake_crawl(*a, **k):
        called["crawl"] += 1
        return []

    monkeypatch.setattr("therapy.cli.scrape.crawl_area", fake_crawl)
    result = CliRunner().invoke(cli, ["scrape", "--dry-run", "--radius", "10"])
    assert result.exit_code == 0
    assert called["crawl"] == 0
    assert "Dry run" in result.output


def test_scrape_writes_output(tmp_path, monkeypatch):
    out = tmp_path / "results.json"
    monkeypatch.setattr(
        "therapy.cli.scrape.crawl_area",
        lambda *a, **k: [{"id": "1", "name": "X", "lat": 51.3, "lon": 12.3, "email": "a@b.de"}],
    )
    # Avoid constructing a live HTTP client.
    monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: object())
    result = CliRunner().invoke(
        cli, ["scrape", "--lat", "51.3", "--lon", "12.3", "--radius", "5", "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert out.exists()
    assert "1 unique providers" in result.output
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_scrape_cli.py -q`
Expected: FAIL — no `scrape` command registered / `therapy.cli.scrape` missing.

- [ ] **Step 3: Write the command**

```python
# therapy/cli/scrape.py
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import click

from therapy.scrape import CrawlStats, SearchClient, crawl_area, finalize

DEFAULT_LAT = 51.3397
DEFAULT_LON = 12.3731
DEFAULT_RADIUS_KM = 25.0
DEFAULT_OUT = "data/search_results.json"


def _estimate_tiles(radius_km: float) -> int:
    """Rough upper bound on requests if every tile split to the floor (worst case)."""
    levels = max(0, math.ceil(math.log2(radius_km / 0.25)))
    return sum(4**i for i in range(levels + 1))


@click.command()
@click.option("--lat", type=float, default=DEFAULT_LAT, envvar="SCRAPE_LAT", show_default=True, help="Centre latitude.")
@click.option("--lon", type=float, default=DEFAULT_LON, envvar="SCRAPE_LON", show_default=True, help="Centre longitude.")
@click.option("--radius", type=float, default=DEFAULT_RADIUS_KM, envvar="SCRAPE_RADIUS_KM", show_default=True, help="Radius in km.")
@click.option("--out", default=DEFAULT_OUT, envvar="SEARCH_JSON", show_default=True, help="Output JSON path.")
@click.option("--delay", nargs=2, type=float, default=(2.0, 5.0), metavar="MIN MAX", help="Randomised delay (seconds) between requests.")
@click.option("--dry-run", is_flag=True, help="Print the plan and a worst-case estimate; make no requests.")
@click.option("--no-backup", is_flag=True, help="Do not back up an existing output file before overwriting.")
def scrape(lat: float, lon: float, radius: float, out: str, delay: tuple[float, float], dry_run: bool, no_backup: bool) -> None:
    """Crawl the full 116117 therapist search for an area, defeating the 120-result cap."""
    click.echo(
        f"Crawl plan: centre ({lat}, {lon}), radius {radius} km -> {out}\n"
        f"Worst-case requests (all tiles split to floor): ~{_estimate_tiles(radius)} "
        f"(dense areas split, sparse areas stay coarse, so the real count is far lower)."
    )
    if dry_run:
        click.echo("Dry run: no requests made.")
        return

    client = SearchClient(delay_range=tuple(delay))
    stats = CrawlStats()
    try:
        records = crawl_area(client.search, lat, lon, radius, stats=stats)
    except Exception as e:  # noqa: BLE001 — surface any network/parse failure plainly
        click.secho(f"Crawl failed after {stats.requests} requests: {e}", fg="red", err=True)
        sys.exit(1)

    payload = finalize(records, lat, lon)
    n = len(payload["arztPraxisDatas"])

    out_path = Path(out)
    if out_path.exists() and not no_backup:
        backup = out_path.with_suffix(out_path.suffix + ".backup")
        backup.write_bytes(out_path.read_bytes())
        click.echo(f"Backed up existing {out_path} -> {backup}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    emailable = sum(1 for r in payload["arztPraxisDatas"] if (r.get("email") or "").strip())
    click.echo(
        f"\nDone: {stats.requests} requests "
        f"({stats.leaves} leaf tiles, {stats.splits} splits) -> "
        f"{n} unique providers ({emailable} with email) written to {out_path}."
    )
```

- [ ] **Step 4: Register the command**

In `therapy/cli/__init__.py`, after the group definition add:

```python
from therapy.cli.scrape import scrape

cli.add_command(scrape)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_scrape_cli.py -q`
Expected: PASS (2 passed).

- [ ] **Step 6: Commit**

```bash
git add therapy/cli tests/cli/test_scrape_cli.py
git commit -m "feat: add therapy scrape command"
```

---

### Task 4: `therapy ingest` command

Merge JSON page(s) into the SQLite catalogue without sending. DB path via `--db` (Click `envvar=OUTREACH_DB`), no SMTP config required.

**Files:**
- Create: `therapy/cli/ingest.py`, `tests/cli/test_ingest_cli.py`
- Modify: `therapy/cli/__init__.py` (register)

**Interfaces:**
- Consumes: `therapy.ingest.load_providers`, `therapy.store.init_db`, `therapy.store.upsert_providers`.
- Produces: `therapy.cli.ingest.ingest` — a `click.Command` taking 1+ positional JSON paths and `--db` (default `data/outreach.db`).

- [ ] **Step 1: Write the failing test**

```python
# tests/cli/test_ingest_cli.py
from __future__ import annotations

import json

from click.testing import CliRunner

from therapy.cli import cli
from therapy.store import init_db


def _write_page(path, *records):
    path.write_text(json.dumps({"arztPraxisDatas": list(records), "moreResults": False}), encoding="utf-8")


def test_ingest_loads_into_db(tmp_path):
    page = tmp_path / "p.json"
    _write_page(page, {"id": "1", "anrede": "Frau", "name": "Behrens", "email": "a@b.de"})
    db = tmp_path / "out.db"
    result = CliRunner().invoke(cli, ["ingest", str(page), "--db", str(db)])
    assert result.exit_code == 0, result.output
    assert "1" in result.output
    conn = init_db(str(db))
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_ingest_cli.py -q`
Expected: FAIL — no `ingest` command registered.

- [ ] **Step 3: Write the command**

```python
# therapy/cli/ingest.py
from __future__ import annotations

import click

from therapy.ingest import load_providers
from therapy.store import init_db, upsert_providers


@click.command()
@click.argument("json_paths", nargs=-1, required=True, metavar="JSON...")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")
def ingest(json_paths: tuple[str, ...], db: str) -> None:
    """Merge one or more 116117 JSON page(s) into the provider catalogue (no sending)."""
    providers = load_providers(*json_paths)
    conn = init_db(db)
    try:
        upsert_providers(conn, providers)
    finally:
        conn.close()
    click.echo(f"Ingested {len(providers)} providers from {len(json_paths)} file(s) into {db}.")
```

- [ ] **Step 4: Register the command**

In `therapy/cli/__init__.py`:

```python
from therapy.cli.ingest import ingest

cli.add_command(ingest)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_ingest_cli.py -q`
Expected: PASS (1 passed).

- [ ] **Step 6: Commit**

```bash
git add therapy/cli tests/cli/test_ingest_cli.py
git commit -m "feat: add therapy ingest command"
```

---

### Task 5: Add `confirm` hook to the runner's live path

Let the live send pause for an external confirmation before the send loop, without moving send logic out of the runner. Default `confirm=None` preserves today's unprompted behavior (used by `--yes`).

**Files:**
- Modify: `therapy/runner.py`
- Test: `tests/test_runner.py`

**Interfaces:**
- Produces: `run(config, dry_run=False, test_email=None, limit=None, json_paths=None, confirm=None)` where `confirm: Callable[[list[Provider], int], bool] | None`. When provided on a live run, it is called as `confirm(pending_providers, already_contacted_count)` before any send; returning `False` aborts with nothing sent (`RunResult()` unchanged).

- [ ] **Step 1: Write the failing test**

```python
# append to tests/test_runner.py
def test_live_confirm_false_sends_nothing(tmp_path, monkeypatch, sample_config_factory):
    # sample_config_factory builds a Config pointing at temp paths + a JSON page with
    # one emailable provider (mirror the existing _run_live tests' setup in this file).
    config = sample_config_factory(tmp_path)

    sent = {"count": 0}
    monkeypatch.setattr("therapy.runner.connect", lambda c: (_ for _ in ()).throw(AssertionError("connected")))

    from therapy.runner import run

    result = run(config, confirm=lambda pending, already: False)
    assert result.sent == 0
    assert sent["count"] == 0
```

> Note for the implementer: reuse whatever fixture/helper the existing `_run_live`
> tests in `tests/test_runner.py` already use to build a `Config` and a JSON page
> with one emailable provider. If they inline it, inline it here too; the assertion
> that matters is **no SMTP connect happens and `result.sent == 0`** when `confirm`
> returns `False`.

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_runner.py -k confirm -q`
Expected: FAIL — `run()` has no `confirm` parameter (TypeError) or it connects anyway.

- [ ] **Step 3: Thread `confirm` through `run` and `_run_live`**

In `therapy/runner.py`, update the signatures and the live branch:

```python
def run(
    config: Config,
    dry_run: bool = False,
    test_email: str | None = None,
    limit: int | None = None,
    json_paths: list[str] | None = None,
    confirm: Callable[[list[Provider], int], bool] | None = None,
) -> RunResult:
    ...
    return _run_live(config, template, all_providers, limit, confirm)
```

Add `from collections.abc import Callable` to the imports. In `_run_live`, after
computing `providers` (and applying `limit`) and before `smtp = connect(config)`:

```python
def _run_live(
    config: Config,
    template: str,
    all_providers: list[Provider],
    limit: int | None,
    confirm: Callable[[list[Provider], int], bool] | None = None,
) -> RunResult:
    result = RunResult()
    conn = init_db(config.outreach_db)
    try:
        upsert_providers(conn, all_providers)
        providers = emailable_providers(conn)
        if limit is not None:
            providers = providers[:limit]
        total = len(providers)

        if not providers:
            print("No providers with an email address to contact.")
            return result

        if confirm is not None:
            pending = [p for p in providers if not is_sent(conn, p.email)[0]]
            already = total - len(pending)
            if not confirm(pending, already):
                print("Aborted — nothing sent.")
                return result

        smtp = connect(config)
        ...  # unchanged send loop below
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_runner.py -q`
Expected: PASS — new test passes and all prior runner tests still pass.

- [ ] **Step 5: Commit**

```bash
git add therapy/runner.py tests/test_runner.py
git commit -m "feat: add confirmation hook to live send path"
```

---

### Task 6: `therapy send` command (confirm + dry-run guard)

Wire the guarded send: bare `send` previews + prompts, `--yes` skips the prompt, `--dry-run`/`--test-email`/`--limit` behave as the existing runner modes.

**Files:**
- Create: `therapy/cli/send.py`, `tests/cli/test_send_cli.py`
- Modify: `therapy/cli/__init__.py` (register)

**Interfaces:**
- Consumes: `therapy.config.load_config`, `therapy.runner.run`, `therapy.models.Provider`.
- Produces: `therapy.cli.send.send` — a `click.Command` with `--dry-run`, `--test-email`, `--limit`, `--yes/-y`, `--json` (multiple). Builds a `confirm` callback that prints `N pending, M already contacted`, previews each pending salutation, and returns `click.confirm("Proceed?")`; passes `confirm=None` when `--yes`.

- [ ] **Step 1: Write the failing test**

```python
# tests/cli/test_send_cli.py
from __future__ import annotations

from click.testing import CliRunner

from therapy.cli import cli
from therapy.runner import RunResult


def test_send_dry_run_delegates(monkeypatch):
    captured = {}

    def fake_run(config, **kwargs):
        captured.update(kwargs)
        return RunResult(sent=2)

    monkeypatch.setattr("therapy.cli.send.run", fake_run)
    monkeypatch.setattr("therapy.cli.send.load_config", lambda: object())
    result = CliRunner().invoke(cli, ["send", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert captured["dry_run"] is True
    assert captured["confirm"] is None


def test_send_yes_skips_prompt(monkeypatch):
    captured = {}
    monkeypatch.setattr("therapy.cli.send.run", lambda config, **k: captured.update(k) or RunResult(sent=1))
    monkeypatch.setattr("therapy.cli.send.load_config", lambda: object())
    result = CliRunner().invoke(cli, ["send", "--yes"])
    assert result.exit_code == 0, result.output
    assert captured["confirm"] is None  # no prompt callback when --yes


def test_send_bare_passes_confirm_callback(monkeypatch):
    captured = {}
    monkeypatch.setattr("therapy.cli.send.run", lambda config, **k: captured.update(k) or RunResult())
    monkeypatch.setattr("therapy.cli.send.load_config", lambda: object())
    # Answer "n" to the eventual prompt; the callback is what we assert on.
    result = CliRunner().invoke(cli, ["send"], input="n\n")
    assert result.exit_code == 0, result.output
    assert callable(captured["confirm"])


def test_send_config_error_is_friendly(monkeypatch):
    def boom():
        raise ValueError("Missing required environment variable: SMTP_HOST")

    monkeypatch.setattr("therapy.cli.send.load_config", boom)
    result = CliRunner().invoke(cli, ["send", "--dry-run"])
    assert result.exit_code == 1
    assert "Configuration error" in result.output
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_send_cli.py -q`
Expected: FAIL — no `send` command registered.

- [ ] **Step 3: Write the command**

```python
# therapy/cli/send.py
from __future__ import annotations

import click

from therapy.config import load_config
from therapy.models import Provider
from therapy.runner import run


def _make_confirm():
    """Build a confirm callback: print a summary + preview, then ask y/N."""

    def confirm(pending: list[Provider], already: int) -> bool:
        click.echo(f"{len(pending)} providers pending, {already} already contacted.")
        for p in pending:
            try:
                anrede = p.salutation
            except ValueError:
                anrede = "(unaddressable — will be recorded as failed)"
            click.echo(f"  - {p.email} ({p.name}): {anrede}")
        return click.confirm(f"Send to {len(pending)} recipients now?", default=False)

    return confirm


@click.command()
@click.option("--dry-run", is_flag=True, help="Preview recipients and salutations; never send, never write the DB.")
@click.option("--test-email", metavar="ADDRESS", help="Send the first provider's email to this address only (no DB write).")
@click.option("--limit", type=int, metavar="N", help="Process only the first N providers (by praxis_id order).")
@click.option("--yes", "-y", "assume_yes", is_flag=True, help="Skip the confirmation prompt (for scripts/cron).")
@click.option("--json", "json_paths", multiple=True, metavar="PATH", help="Provider JSON page(s) to ingest, overriding SEARCH_JSON. Repeatable; later files win.")
def send(dry_run: bool, test_email: str | None, limit: int | None, assume_yes: bool, json_paths: tuple[str, ...]) -> None:
    """Send personalised outreach emails to therapist providers."""
    try:
        config = load_config()
    except ValueError as e:
        click.secho(f"Configuration error: {e}", fg="red", err=True)
        click.echo("Did you copy .env.example to .env and fill in your credentials?", err=True)
        raise SystemExit(1)

    # A live, unattended-or-attended send gets a confirm callback unless --yes.
    # Dry-run and test-email never prompt.
    confirm = None if (dry_run or test_email or assume_yes) else _make_confirm()

    result = run(
        config,
        dry_run=dry_run,
        test_email=test_email,
        limit=limit,
        json_paths=list(json_paths) or None,
        confirm=confirm,
    )

    mode = "DRY RUN — " if dry_run else ""
    click.echo(
        f"\n{mode}Run complete: "
        f"{result.sent} sent, {result.failed} failed, {result.skipped} skipped (already sent)"
    )
    if result.failed > 0:
        raise SystemExit(1)
```

- [ ] **Step 4: Register the command**

In `therapy/cli/__init__.py`:

```python
from therapy.cli.send import send

cli.add_command(send)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_send_cli.py -q`
Expected: PASS (4 passed).

- [ ] **Step 6: Commit**

```bash
git add therapy/cli tests/cli/test_send_cli.py
git commit -m "feat: add guarded therapy send command"
```

---

### Task 7: Inspection queries in the store

Add the read-only queries the inspection commands need. Pure additions; no existing query changes.

**Files:**
- Modify: `therapy/store.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Consumes: existing `Provider.from_json`, `emailable_providers`.
- Produces:
  - `count_providers(conn) -> int`
  - `count_contacts(conn, status: str) -> int`
  - `recent_contacts(conn, limit: int = 20, status: str | None = None) -> list[sqlite3.Row]` (newest first; rows have `email, name, status, error_msg, contacted_at`)
  - `search_providers(conn, search: str | None = None, emailable_only: bool = True, limit: int | None = None) -> list[Provider]` (substring match over name/vorname/ort, case-insensitive; `emailable_only` reuses `emailable_providers` dedup)

- [ ] **Step 1: Write the failing test**

```python
# append to tests/test_store.py
from therapy.store import (
    count_contacts,
    count_providers,
    record,
    recent_contacts,
    search_providers,
)


def test_inspection_queries(tmp_path):
    from therapy.store import init_db, upsert_providers
    from therapy.models import Provider

    conn = init_db(str(tmp_path / "i.db"))
    providers = [
        Provider.from_json({"id": "1", "anrede": "Frau", "name": "Behrens", "ort": "Leipzig", "email": "a@b.de"}),
        Provider.from_json({"id": "2", "anrede": "Herr", "name": "Müller", "ort": "Halle", "email": ""}),
    ]
    upsert_providers(conn, providers)

    assert count_providers(conn) == 2
    assert len(search_providers(conn, emailable_only=True)) == 1
    assert len(search_providers(conn, search="müll", emailable_only=False)) == 1
    assert search_providers(conn, search="zzz", emailable_only=False) == []

    record(conn, "a@b.de", "Behrens", 1, "sent")
    record(conn, "x@y.de", "Other", 9, "failed", "bounce")
    assert count_contacts(conn, "sent") == 1
    assert count_contacts(conn, "failed") == 1
    rows = recent_contacts(conn, limit=5)
    assert len(rows) == 2
    assert recent_contacts(conn, status="failed")[0]["email"] == "x@y.de"
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_store.py -k inspection -q`
Expected: FAIL — `ImportError` for the new names.

- [ ] **Step 3: Implement the queries**

```python
# append to therapy/store.py

def count_providers(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0]


def count_contacts(conn: sqlite3.Connection, status: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM contact_log WHERE status=?", (status,)
    ).fetchone()[0]


def recent_contacts(
    conn: sqlite3.Connection, limit: int = 20, status: str | None = None
) -> list[sqlite3.Row]:
    """Most recently contacted rows, newest first, optionally filtered by status."""
    sql = "SELECT email, name, status, error_msg, contacted_at FROM contact_log"
    params: list[object] = []
    if status is not None:
        sql += " WHERE status=?"
        params.append(status)
    sql += " ORDER BY contacted_at DESC, email LIMIT ?"
    params.append(limit)
    return conn.execute(sql, params).fetchall()


def search_providers(
    conn: sqlite3.Connection,
    search: str | None = None,
    emailable_only: bool = True,
    limit: int | None = None,
) -> list[Provider]:
    """Providers in the catalogue, optionally substring-filtered and email-deduped.

    ``search`` matches case-insensitively against name/vorname/ort. ``emailable_only``
    reuses the shared-inbox dedup so the result mirrors what ``send`` would target.
    """
    rows = conn.execute("SELECT raw_json FROM providers ORDER BY praxis_id").fetchall()
    providers = [Provider.from_json(json.loads(r["raw_json"])) for r in rows]
    if emailable_only:
        providers = select_emailable(providers)
    if search:
        needle = search.lower()
        providers = [
            p for p in providers
            if needle in p.name.lower() or needle in p.vorname.lower() or needle in p.ort.lower()
        ]
    if limit is not None:
        providers = providers[:limit]
    return providers
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest tests/test_store.py -q`
Expected: PASS — new test passes, all prior store tests still pass.

- [ ] **Step 5: Commit**

```bash
git add therapy/store.py tests/test_store.py
git commit -m "feat: add read-only inspection queries to store"
```

---

### Task 8: `therapy status`, `therapy log`, `therapy providers` commands

Three read-only commands sharing `therapy/cli/inspect.py`, all taking `--db` (Click `envvar=OUTREACH_DB`).

**Files:**
- Create: `therapy/cli/inspect.py`, `tests/cli/test_inspect_cli.py`
- Modify: `therapy/cli/__init__.py` (register all three)

**Interfaces:**
- Consumes: `therapy.store.init_db`, `count_providers`, `count_contacts`, `recent_contacts`, `search_providers`, `emailable_providers`, `is_sent`.
- Produces: `therapy.cli.inspect.status`, `therapy.cli.inspect.log`, `therapy.cli.inspect.providers` — three `click.Command`s.

- [ ] **Step 1: Write the failing test**

```python
# tests/cli/test_inspect_cli.py
from __future__ import annotations

from click.testing import CliRunner

from therapy.cli import cli
from therapy.models import Provider
from therapy.store import init_db, record, upsert_providers


def _seed(db):
    conn = init_db(str(db))
    upsert_providers(conn, [
        Provider.from_json({"id": "1", "anrede": "Frau", "name": "Behrens", "ort": "Leipzig", "email": "a@b.de"}),
        Provider.from_json({"id": "2", "anrede": "Herr", "name": "Müller", "ort": "Halle", "email": "c@d.de"}),
    ])
    record(conn, "a@b.de", "Behrens", 1, "sent")
    conn.close()


def test_status_counts(tmp_path):
    db = tmp_path / "s.db"
    _seed(db)
    result = CliRunner().invoke(cli, ["status", "--db", str(db)])
    assert result.exit_code == 0, result.output
    assert "Providers" in result.output
    assert "1" in result.output  # one sent


def test_log_filters_status(tmp_path):
    db = tmp_path / "s.db"
    _seed(db)
    result = CliRunner().invoke(cli, ["log", "--db", str(db), "--status", "sent"])
    assert result.exit_code == 0, result.output
    assert "a@b.de" in result.output


def test_providers_search(tmp_path):
    db = tmp_path / "s.db"
    _seed(db)
    result = CliRunner().invoke(cli, ["providers", "--db", str(db), "--search", "müll"])
    assert result.exit_code == 0, result.output
    assert "Müller" in result.output
    assert "Behrens" not in result.output
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_inspect_cli.py -q`
Expected: FAIL — commands not registered.

- [ ] **Step 3: Write the commands**

```python
# therapy/cli/inspect.py
from __future__ import annotations

import click

from therapy.store import (
    count_contacts,
    count_providers,
    emailable_providers,
    init_db,
    is_sent,
    recent_contacts,
    search_providers,
)

_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


@click.command()
@click.option("--db", **_DB)
def status(db: str) -> None:
    """Show pipeline counts: providers, emailable, sent, pending, failed."""
    conn = init_db(db)
    try:
        emailable = emailable_providers(conn)
        sent = count_contacts(conn, "sent")
        failed = count_contacts(conn, "failed")
        pending = sum(1 for p in emailable if not is_sent(conn, p.email)[0])
        click.echo(f"Providers : {count_providers(conn)}")
        click.echo(f"Emailable : {len(emailable)}")
        click.echo(f"Sent      : {sent}")
        click.echo(f"Pending   : {pending}")
        click.echo(f"Failed    : {failed}")
    finally:
        conn.close()


@click.command()
@click.option("--db", **_DB)
@click.option("--limit", type=int, default=20, show_default=True, help="Max rows to show.")
@click.option("--status", "status_filter", type=click.Choice(["sent", "failed"]), default=None, help="Filter by status.")
def log(db: str, limit: int, status_filter: str | None) -> None:
    """Show the most recent contact-log entries."""
    conn = init_db(db)
    try:
        rows = recent_contacts(conn, limit=limit, status=status_filter)
    finally:
        conn.close()
    if not rows:
        click.echo("No contact-log entries.")
        return
    for r in rows:
        line = f"{r['contacted_at']}  {r['status']:<6}  {r['email']}  ({r['name']})"
        if r["error_msg"]:
            line += f"  — {r['error_msg']}"
        click.echo(line)


@click.command()
@click.option("--db", **_DB)
@click.option("--search", default=None, help="Case-insensitive substring over name/vorname/ort.")
@click.option("--emailable/--all", default=True, show_default=True, help="Only providers with an email (deduped by inbox), or all.")
@click.option("--limit", type=int, default=None, help="Max providers to show.")
def providers(db: str, search: str | None, emailable: bool, limit: int | None) -> None:
    """List or search providers in the catalogue."""
    conn = init_db(db)
    try:
        results = search_providers(conn, search=search, emailable_only=emailable, limit=limit)
    finally:
        conn.close()
    if not results:
        click.echo("No matching providers.")
        return
    for p in results:
        loc = f"{p.plz} {p.ort}".strip()
        click.echo(f"[{p.praxis_id}] {p.full_last_name}, {p.vorname}  {p.email or '(no email)'}  {loc}")
```

- [ ] **Step 4: Register the commands**

In `therapy/cli/__init__.py`:

```python
from therapy.cli.inspect import log, providers, status

cli.add_command(status)
cli.add_command(log)
cli.add_command(providers)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_inspect_cli.py -q`
Expected: PASS (3 passed).

- [ ] **Step 6: Commit**

```bash
git add therapy/cli tests/cli/test_inspect_cli.py
git commit -m "feat: add status, log, and providers inspection commands"
```

---

### Task 9: `therapy migrate` command + remove old scripts

Wrap the one-shot legacy import and delete the now-replaced standalone scripts.

**Files:**
- Create: `therapy/cli/migrate.py`, `tests/cli/test_migrate_cli.py`
- Modify: `therapy/cli/__init__.py` (register)
- Delete: `send_outreach.py`, `scrape_all.py`

**Interfaces:**
- Consumes: `therapy.store.init_db`, `therapy.migrate.migrate_contact_log`.
- Produces: `therapy.cli.migrate.migrate` — a `click.Command` with positional `OLD_DB` and `--db` (target, `envvar=OUTREACH_DB`).

- [ ] **Step 1: Write the failing test**

```python
# tests/cli/test_migrate_cli.py
from __future__ import annotations

import sqlite3

from click.testing import CliRunner

from therapy.cli import cli


def _legacy_db(path):
    conn = sqlite3.connect(str(path))
    conn.execute(
        "CREATE TABLE contact_log (praxis_id INTEGER, name TEXT, email TEXT, "
        "status TEXT, error_msg TEXT, contacted_at DATETIME)"
    )
    conn.execute(
        "INSERT INTO contact_log VALUES (5, 'Behrens', 'A@B.de', 'sent', NULL, '2026-01-01')"
    )
    conn.commit()
    conn.close()


def test_migrate_imports_legacy_rows(tmp_path):
    old = tmp_path / "old.db"
    new = tmp_path / "new.db"
    _legacy_db(old)
    result = CliRunner().invoke(cli, ["migrate", str(old), "--db", str(new)])
    assert result.exit_code == 0, result.output
    assert "1" in result.output
    conn = sqlite3.connect(str(new))
    assert conn.execute("SELECT email FROM contact_log").fetchone()[0] == "a@b.de"
    conn.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_migrate_cli.py -q`
Expected: FAIL — no `migrate` command registered.

- [ ] **Step 3: Write the command**

```python
# therapy/cli/migrate.py
from __future__ import annotations

import click

from therapy.migrate import migrate_contact_log
from therapy.store import init_db


@click.command()
@click.argument("old_db", type=click.Path(exists=True, dir_okay=False))
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="Target SQLite database.")
def migrate(old_db: str, db: str) -> None:
    """One-shot, idempotent import of a legacy contact_log.db into the email-keyed log."""
    conn = init_db(db)
    try:
        inserted = migrate_contact_log(old_db, conn)
    finally:
        conn.close()
    click.echo(f"Migrated {inserted} contact-log row(s) from {old_db} into {db}.")
```

- [ ] **Step 4: Register and remove old scripts**

In `therapy/cli/__init__.py`:

```python
from therapy.cli.migrate import migrate

cli.add_command(migrate)
```

Then:

```bash
git rm send_outreach.py scrape_all.py
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `uv run pytest tests/cli/test_migrate_cli.py -q`
Expected: PASS (1 passed).

- [ ] **Step 6: Commit**

```bash
git add therapy/cli tests/cli/test_migrate_cli.py
git commit -m "feat: add therapy migrate command and remove legacy scripts"
```

---

### Task 10: Docs, env example, and full verification

Update user-facing docs to the new entry point and run the whole suite plus a smoke test of the installed console script.

**Files:**
- Modify: `CLAUDE.md`, `.env.example`

- [ ] **Step 1: Update `.env.example`**

Add, under the file-paths section, the new optional scrape defaults:

```bash
# Scrape area defaults (optional; overridden by --lat/--lon/--radius). Leipzig if unset.
SCRAPE_LAT=51.3397
SCRAPE_LON=12.3731
SCRAPE_RADIUS_KM=25
```

- [ ] **Step 2: Update the `## Commands` section of `CLAUDE.md`**

Replace the old `send_outreach.py`/`scrape_all.py` invocations with the unified CLI:

```bash
uv sync                                   # install/refresh deps
uv run pytest                             # full test suite
uv run therapy --help                     # list all commands

uv run therapy scrape --radius 10         # crawl 116117 -> data/search_results.json
uv run therapy ingest data/page1.json     # merge JSON page(s) into the DB
uv run therapy status                     # pipeline counts
uv run therapy log --status failed        # recent contact-log rows
uv run therapy providers --search müller  # search the catalogue
uv run therapy send --dry-run             # preview, no SMTP, no DB write
uv run therapy send --test-email you@x.de # one real send to your address
uv run therapy send                       # guarded live run (preview + y/N prompt)
uv run therapy send --yes                 # live run, no prompt (scripts/cron)
uv run therapy migrate old/contact_log.db # one-shot legacy import
```

Also update the `## Architecture` prose that names `send_outreach.py` and the
`outreach/` package to read `therapy/` and `therapy/cli/`.

- [ ] **Step 3: Run the entire suite**

Run: `uv run pytest -q`
Expected: PASS — all prior tests (now under `therapy.`) plus the new CLI tests, 0 failures.

- [ ] **Step 4: Smoke-test the console script end to end**

```bash
uv run therapy --version
uv run therapy --help
uv run therapy scrape --dry-run --radius 5
uv run therapy send --help
```

Expected: `--version` prints `therapy, version 0.1.0`; `--help` lists `scrape ingest send status log providers migrate`; `scrape --dry-run` prints the plan and "Dry run: no requests made."; `send --help` shows the guard flags. No tracebacks.

- [ ] **Step 5: Commit**

```bash
git add CLAUDE.md .env.example
git commit -m "docs: document the unified therapy CLI"
```

---

## Self-Review Notes

- **Spec coverage:** Approach A rename (Task 1); root group + packaging + dep cleanup (Task 2); `scrape` (3), `ingest` (4), `send` guard (5–6), inspection queries + `status`/`log`/`providers` (7–8), `migrate` + script removal (9), docs/`.env`/`SCRAPE_*` + verification (10). Lazy config: `scrape` imports no config; inspection/ingest/migrate use `--db` envvar only; only `send` calls `load_config()`. All spec sections map to a task.
- **Confirm-hook design:** `--yes` and dry-run/test pass `confirm=None` (today's behavior); bare live `send` passes the prompt callback. The guard lives in the runner so send logic is not duplicated in the CLI (DRY).
- **Type consistency:** `confirm: Callable[[list[Provider], int], bool] | None` defined in Task 5 and consumed identically in Task 6; store query names (`count_providers`, `count_contacts`, `recent_contacts`, `search_providers`) defined in Task 7 and used unchanged in Task 8.
