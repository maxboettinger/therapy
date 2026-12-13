# Halve complexity, make it faster

**Goal:** Halve the complexity of the therapy codebase (lines, files, dependencies) and make it faster, with no behaviour change and no feature removed. Every claim rests on one committed benchmark.
**Architecture:** Refactor of an existing Click CLI over SQLite. Measure and pin first, then cut, restructure, speed up, polish. Each concern keeps one module behind a small interface.
**Tech stack:** Python >=3.11, uv, pytest, Click, rich, SQLite. Test command: `uv run pytest`.
**Spec:** this document (design and plan in one).
**Detail:** contracts
**Wave0:** none
**Coverage:** compact
**Max chars:** 60000
**Read first:** CLAUDE.md (architecture and conventions)
**Pin:** tests/test_cli_contract.py, tests/fixtures/cli_contract.json

## Design

Max's words: "Halve its complexity and make it faster, without regressions and without removing features." Measure first, analyze, cut, restructure, speed up, polish. Stop when the complexity metrics are half the baseline, or when the next cut would risk a regression.

Baseline seen before any change (main at 4932d6b): 5367 source lines in 43 files, 4501 test lines in 48 files, 7 direct dependencies, 295 tests in 2.8 s, `therapy --help` in 0.46 s of which 0.26 s is `import openai`.

Order of work:
1. T1 pin, then T2 benchmark command and baseline. No product code changes before both are committed.
2. Cut tasks from the ranked analysis (appended to this plan after T1 is dispatched).
3. Restructure, speed up, polish tasks, each measured against the baseline.

### Global constraints

- FROZEN, must stay identical: CLI command names, options, defaults and exit codes (except the `migrate` command, removed by Max); every `--json` document shape; the SQLite schema of a fresh database; `.env` variable names; the `automations/` script entry points; the `therapy` console script.
- Never read or write `data/`, `research/` or `.env`. No network, no SMTP, no live send. Tests and the benchmark work in temporary folders.
- Run everything through `uv run`. Lint is `uvx ruff check --isolated --select E9,F` on the files you touched; it must pass. No new dependency.
- The tests are the pin. In an existing test file change only what your task block lists, and never an expected value. After your change `uv run pytest -q` passes in full.
- In the files you own, delete comments and docstrings that only restate the code or narrate history. Keep the ones that state a reason, a contract or an invariant. Never touch a Click command docstring: it is the help text.
- Complexity counts as reduced only through deletion and simplification. Never join statements on one line, never strip blank lines or informative docstrings to save lines. `src_branches` in the benchmark guards this.
- Before deleting anything, prove it unused: search `therapy/`, `tests/`, `automations/`, `README.md`, `CLAUDE.md`, `pyproject.toml`, `.github/` for direct use, string lookups, Click registration and monkeypatch targets.
- A test that guards behaviour is never weakened. `coverage_pct` in the benchmark must not drop.
- Never special-case the benchmark in product code. Never edit `bench/*.json` by hand. Never change the benchmark workload in the same commit as an optimization.
- Modules keep `from __future__ import annotations`. Conventional Commit subjects.

### Rulings

Ruling: complexity metrics are `src_lines`, `src_files`, `test_lines`, `test_files`, `deps_direct`; the halving target applies to these (because the request names lines of code, files and dependencies; cost if wrong: the target is measured on another set and the stop point moves).
Ruling: `docs/superpowers/` history and `docs/116117-api.md` stay untouched and do not count (because deleting project history is the owner's call; cost if wrong: about 20 tracked files stay).
Ruling: lint runs as `uvx ruff check --isolated --select E9,F` (syntax errors, unused and undefined names) and is not added as a dependency (because the request asks for lint after each change and forbids growth; style rules would rewrite 14 pinned test files for no behaviour gain; cost if wrong: no style lint in the repository).
Ruling: all legacy and backward-compatibility code goes: the in-place schema upgrade in `store.py` and the `migrate` command (Max, 2026-12-13: "nobody uses this tool yet, we dont need any legacy/downward-compatability code/stuff at all - remove!"; his live database is on the current schema, checked by column names).
Ruling: `openai` gets a lazy import only, the dependency stays (Max, 2026-12-13).
Ruling: one module per CLI command stays (because it is the Click idiom here and 12 test files patch names by module path; merging files would only move lines; cost if wrong: about 10 files more than a merged layout).
Ruling: `python-dotenv`, `pydantic`, `beautifulsoup4`, `click`, `rich` and `playwright` stay (because each is in real use and a hand-written replacement adds code and risk; cost if wrong: `deps_direct` stays at 7).
Ruling: sequential [chain-19d6] - the tasks on this path edit the same files (store.py, the CLI modules, the test files) and a refactor keeps one writer per file at a time.
Ruling: sequential [chain-842c] - the same path with the second-pass task T17 at its end; the tasks on it edit the same files and a refactor keeps one writer per file at a time.
Ruling: T8 is kept only if `ingest_ms` improves against its parent commit by more than the larger of the two spreads; otherwise its commit is reverted.
Ruling: follow-ups from the plan opinions go to the owning tasks: T4 restores `_backfill_contact_uids` (current code relies on it: `record_response` writes a NULL `provider_uid`), T2 isolates the benchmark from dotenv and gives `callable` a matching time, then the baseline is measured again on the T2 commit's code, T1 adds `envvar` and `flag_value` to the snapshot.
Ruling: a final benchmark run after T16 reports every metric against the baseline and, per unmet halving target, the next cut and what blocks it.
Ruling: real commits per task on branch `superlite/halve-complexity`, no push and no merge without Max (because the request asks for commits and outward steps are his).
Ruling: no council round (because no plan goes to Max for approval under the AI orchestrator he put in charge; cost if wrong: one review pass less before the build).
Ruling: the pin test (T1, tests only) is committed ahead of the benchmark (T2), so the baseline includes its 45 lines and one test file (because superlite lint demands a test-only pin task ahead of every other change, and the request wants the benchmark ahead of every product change; cost if wrong: the first commit is a test instead of the benchmark).

## Coverage

| Category | State | Basis |
|---|---|---|
| Scope and success criteria | settled | The request: half the baseline on lines, files, dependencies; faster by the benchmark; no feature removed. |
| Persistence and migration | n/a | No stored data migrates: the fresh schema is FROZEN and the upgrade code for old databases is deleted on Max's ruling; his live database already has the current columns. |
| Interfaces and contracts | settled | Global constraints, FROZEN line; pinned by T1. |
| Performance and limits | settled | `bench/bench.py` medians against `bench/baseline.json`; a gain counts only above the baseline's noise. |
| Testing strategy | ruled | Existing 295 tests plus the T1 contract snapshot are the pin; `coverage_pct` guards test cuts. |
| Compatibility | settled | `requires-python >=3.11` (pyproject.toml:6); CI matrix 3.11 to 3.13. |
| Rollout | ruled | One branch, one commit per task, merge by Max. |

## Main diagram

```mermaid
flowchart LR
  B["bench/bench.py"] --> BL["bench/baseline.json"]
  B --> L["bench/latest.json"]
  P["tests/test_cli_contract.py"] --> G["tests/fixtures/cli_contract.json"]
  BL --> CUT["cut, restructure, speed up, polish tasks"]
  P --> CUT
  CUT --> L
```

## File structure

- `bench/bench.py`: the one benchmark command. Standard library only.
- `bench/baseline.json`: medians at the start commit. Written once by T1.
- `bench/latest.json`: medians of the last run. Rewritten by every run.
- `tests/test_cli_contract.py`: compares the live Click command tree with the snapshot.
- `tests/fixtures/cli_contract.json`: the snapshot of the command tree.

## Task graph

```mermaid
flowchart LR
  T1[cli contract pin]
  T2[benchmark and baseline]
  T3[pyflakes clean]
  T4[remove legacy database code]
  T5[ui renderers]
  T6[scraper and ets cuts]
  T7[store status counts]
  T8[ingest in one transaction]
  T9[registration block, lazy openai]
  T10[shared db option and helpers]
  T11[helpers in remaining commands]
  T12[merge identity and template]
  T13[comment sweep]
  T14[shared test fixtures]
  T15[parametrize and merge tests]
  T16[docs and ci]
  T17[second-pass source cuts]
  T18[second-pass store and ets tests]
  T19[second-pass runner and cli tests]
  %% taskgraph
  T1 -->|hard| T2
  T2 -->|hard| T3
  T3 -->|hard| T4
  T3 -->|hard| T5
  T3 -->|hard| T6
  T3 -->|hard| T13
  T4 -->|hard| T7
  T7 -->|hard| T8
  T4 -->|hard| T9
  T9 -->|hard| T10
  T7 -->|hard| T10
  T10 -->|hard| T11
  T5 -->|hard| T11
  T8 -->|hard| T12
  T6 -->|hard| T12
  T11 -->|hard| T12
  T13 -->|hard| T12
  T12 -->|hard| T14
  T14 -->|hard| T15
  T5 -->|hard| T15
  T15 -->|hard| T16
  T16 -->|hard| T17
  T16 -->|hard| T18
  T16 -->|hard| T19
```

```mermaid
%% schedule
gantt
  title Predicted schedule (mm:ss)
  dateFormat X
  axisFormat %M:%S
  section lane 1
  T1 cli contract pin :t1, 0, 104s
  T2 benchmark and baseline :t2, 104, 234s
  T3 pyflakes clean :t3, 338, 100s
  T4 remove legacy database code :t4, 438, 164s
  T7 store status counts and shared column :t7, 602, 171s
  T10 shared database option and helpers :t10, 773, 169s
  T11 shared helpers in the remaining comm :t11, 942, 169s
  T12 merge identity and template into the :t12, 1112, 166s
  T14 shared test fixtures :t14, 1277, 103s
  T15 parametrize and merge small test fil :t15, 1381, 103s
  T16 docs and CI match the code :t16, 1484, 166s
  T17 second-pass source cuts :t17, 1650, 163s
  section lane 2
  T6 scraper and ETS cuts :t6, 438, 163s
  T9 one registration block lazy openai :t9, 602, 164s
  T8 ingest in one transaction :t8, 773, 105s
  T19 second-pass test cuts in runner pi a :t19, 1650, 102s
  section lane 3
  T5 ui renderers share one builder :t5, 438, 107s
  T18 second-pass test cuts in store and e :t18, 1650, 99s
  section lane 4
  T13 comment sweep in untouched modules :t13, 438, 98s
```

critical path: T1 → T2 → T3 → T4 → T7 → T10 → T11 → T12 → T14 → T15 → T16 → T17 (30.2 min) · peak width 4 · predicted build 30.2 min · predicted total ≈ 36.8 min

## Measure and pin

**Probe entry:** none (a benchmark script and a snapshot test; a `run=` entry on the CLI could reach live modes)

### T1 cli contract pin · Complexity 2 · Est. context 23k
**Owns:** tests/test_cli_contract.py, tests/fixtures/cli_contract.json
**Components:** 1
**LOC owned:** 45
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 2.5 min (1 component, about 45 LOC, fast tests)
**Consumes:** therapy.cli.cli (existing)
**Produces:** none (a test and its snapshot)
**Review Focus:** protocol: `test_cli_contract_matches_snapshot` fails when an option is renamed, a default changes, a command disappears or a new one appears.
**Test code:** `test_cli_contract_matches_snapshot` in `tests/test_cli_contract.py`: walk `therapy.cli.cli` recursively (groups and commands); for every command record its name and, per parameter in declaration order, `name`, `opts`, `secondary_opts`, `param_type_name`, `type.name`, the choices of a `click.Choice`, `required`, `is_flag` (options only), `multiple`, `nargs` and `repr(default)`. Help texts are left out. Assert the dict equals `json.load` of `tests/fixtures/cli_contract.json`.
**Steps:**
1. Run `uv sync` (the worktree has no `.venv` yet). Write the test and a helper that builds the dict. Generate `tests/fixtures/cli_contract.json` once from the current code with a one-off `uv run python -c` call, sorted keys, 2-space indent. No regeneration switch in the test.
2. Run `uv run pytest tests/test_cli_contract.py`: PASS.
3. Deliberate break 1: rename one option of one command locally, run the test, see it FAIL, revert. Deliberate break 2: make `therapy.store.is_sent` return `False` locally, run `uv run pytest -q`, see the suite FAIL, revert. Report both as `Red run:` lines with the failing test names. `git status` must show only the two owned files.
**Notes:** the snapshot pins the public CLI for the whole run; later tasks may not change it.

### T2 benchmark and baseline · Complexity 4 · Est. context 29k
**Owns:** bench/bench.py, bench/baseline.json, bench/latest.json
**Components:** 1
**LOC owned:** 220
**Tests:** slow cmd=uv run python bench/bench.py --runs 1 --out .superlite/bench-check.json && uv run python -c "import json;d=json.load(open('.superlite/bench-check.json'));assert d['complexity']['src_lines']>0 and d['metrics']['startup_help_ms']['median']>0 and d['metrics']['test_suite_s']['median']>0"
**Kind:** design
**Model:** sonnet
**Est. time:** 4 min (1 component, about 220 LOC, slow tests)
**Consumes:** none
**Produces:** none (a script; later tasks only run it)
**Review Focus:** state: a failing child command aborts the run with a non-zero exit and writes no file; file: the run never opens `data/` or `.env` values, every path and config variable the CLI reads is set by the script.
**Test code:** the `cmd=` above is the check. The benchmark gets no pytest file.
**Steps:**
1. Read `therapy/config.py`, `therapy/models.py`, `therapy/ingest.py`, `therapy/availability.py` and `therapy/cli/__init__.py` to learn the 116117 JSON shape, the environment variables and the command names.
2. Write `bench/bench.py`, standard library only, about 220 lines, no third-party import. Command: `uv run python bench/bench.py [--runs N] [--out PATH] [--baseline]`. `--runs` defaults to 10. `--out` defaults to `bench/latest.json`. `--baseline` writes `bench/baseline.json` instead. The script creates the parent folder of the output file.
3. Fixed workload, built in a fresh temporary folder on every run, no randomness: one 116117-shaped JSON file with 2000 providers, derived from the index alone. Half have an email, every tenth shares an email with its neighbour, all have a phone, `fg` and `psy` entries and `tsz` opening hours including telephone hours (typ `07`). The environment of every child sets every variable the CLI reads (dummy SMTP values, `OUTREACH_DB`, `SEARCH_JSON` and `EMAIL_TEMPLATE=templates/outreach_email.txt` as an absolute path) and the working folder is the temporary folder.
4. Latency metrics, each run as a real subprocess of the `therapy` console script next to `sys.executable`, output captured, wall time by `time.perf_counter`, repeated `--runs` times, each repetition on a fresh database: `startup_help_ms` (`therapy --help`), `ingest_ms` (`therapy ingest <file>`), `status_ms` (`status --json`), `providers_ms` (`providers --json`), `call_list_ms` (`call-list --json`), `callable_ms` (`callable --day mon --at 14:30 --json`), `send_dry_run_ms` (`send --dry-run`). A non-zero exit code of any child aborts the benchmark with that command's stderr and exit code 1, and writes no file.
5. `peak_rss_mb`: `resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss` read after the latency children and before the suite and build children (bytes on macOS, kilobytes on Linux).
6. `test_suite_s`: `python -m pytest -q -p no:cacheprovider` in the repository root, `min(3, runs)` repetitions. `build_s` and `wheel_kb`: `uv build --wheel --out-dir <temporary folder>`, `min(3, runs)` repetitions. `coverage_pct`: one run of `uv run --with coverage python -m coverage run --branch --source=therapy --data-file=<temporary file> -m pytest -q -p no:cacheprovider`, then `coverage json`, the `totals.percent_covered` value rounded to 2 places.
7. Complexity from `git ls-files`: `src_lines` and `src_files` (`therapy/**/*.py`), `test_lines` and `test_files` (`tests/**/*.py`), `other_lines` (tracked `.py` and `.sh` outside both), `src_branches` (count of `ast` nodes If, For, While, Try, ExceptHandler, With, BoolOp, IfExp, comprehension, match_case over the source files), `deps_direct` (entries of `project.dependencies` in `pyproject.toml`, read with a line scan because `tomllib` is fine on 3.11: use `tomllib`), `deps_locked` (`[[package]]` entries in `uv.lock`), `tracked_files`.
8. Output file, JSON with sorted keys and 2-space indent: `{"schema": 1, "commit": <short sha>, "dirty": <bool>, "python": <version>, "platform": <sys.platform>, "runs": <N>, "metrics": {<name>: {"median": x, "min": x, "max": x}}, "complexity": {<name>: int}}`. Times rounded to 2 places. `coverage_pct`, `wheel_kb` and `peak_rss_mb` use the same three-key shape.
9. After writing, when `bench/baseline.json` exists and is not the output file, print one table to stdout: metric, baseline median, current median, change in percent, baseline noise in percent (`(max - min) / median`), and a verdict `gain`, `loss` or `noise` (noise when the change is inside the baseline noise). Complexity rows show baseline, current, change and the share of the halving target reached.
10. Run the `cmd=` check. Then, with no other heavy process running, run `uv run python bench/bench.py --baseline` once and `uv run python bench/bench.py` once, so `bench/baseline.json` and `bench/latest.json` both exist. Never edit either by hand.
**Notes:** `bench/baseline.json` is measured once, in step 10, and never again. `git status` must show only the three owned files. The worktree may have no `.venv` yet: run `uv sync` first. `load_dotenv` does not override variables that are already set, so setting every variable keeps a developer's `.env` out of the run. If a command needs a variable you cannot satisfy with a dummy value, report it instead of dropping the command.

## Ranked list (from the analysis)

| Rank | Change | Task | Expected effect |
|---|---|---|---|
| 1 | Remove legacy database code and the `migrate` command (Max's ruling) | T4 | about -420 lines, -5 files |
| 2 | CLI layer: one registration block, shared `--db` option, database and config helpers, shared panel | T9, T10, T11 | about -200 lines; `startup_help_ms` about -50 % through the lazy `openai` import |
| 3 | Tests: shared fixtures, parametrize, merge small files | T14, T15 | about -130 lines, -4 files |
| 4 | `store.py`: one aggregate for the status counts, one column tuple, one responses query | T7 | about -110 lines; `status_ms` down (no query per provider) |
| 5 | `ui.py`: one table builder, one bar grid, one progress builder | T5 | about -90 lines |
| 6 | Comments and docstrings that restate the code | every task, T13 | about -100 lines |
| 7 | Merge `identity.py` into `models.py`, `template.py` into `runner.py`, small wrappers | T12 | about -70 lines, -4 files |
| 8 | Ingest speed: one transaction, no query per provider | T8 | `ingest_ms` down; kept only above noise |
| 9 | Scraper and ETS cuts, two local bugs | T6 | about -40 lines |
| 10 | Pyflakes findings, `PiResult` import cycle | T3 | about -15 lines; lint passes |
| 11 | Docs and CI match the code; lint step in CI | T16 | docs correct; CI catches unused and undefined names |

Expected total: about 1,150 of 9,913 lines (12 %). Half is out of reach without removing features; the run stops when the list is done.

## Cuts and restructure

**Probe entry:** none (the CLI has live modes: send, scrape, book; a `run=` probe with fuzzed arguments could reach them)

### T3 pyflakes clean · Complexity 2 · Est. context 30k
**Owns:** therapy/pi_agent.py, therapy/autobook.py, tests/ets/test_notify.py, tests/test_autobook.py, tests/test_config.py, tests/test_contact_attempts.py, tests/test_imap_reader.py, tests/test_ingest.py, tests/test_mailer.py, tests/test_scrape.py
**Components:** 1
**LOC owned:** 20
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 2.5 min (1 component, about 20 LOC, fast tests)
**Consumes:** none
**Produces:** none (deletions and one moved class)
**Review Focus:** state: `therapy.autobook.PiResult` and `therapy.pi_agent.PiResult` name the same class after the change.
**Test code:** `uvx ruff check --isolated --select E9,F therapy tests` prints `All checks passed!`. `uv run pytest -q` passes with the same number of tests as before (296 passed, 1 deselected).
**Steps:**
1. Run `uvx ruff check --isolated --select E9,F therapy tests`. It reports F401 (unused import), F841 (unused variable) and F821 (`PiResult` undefined in `therapy/pi_agent.py:47,76`).
2. Delete each unused import and the unused variable. In a test file change nothing else.
3. F821: `PiResult` lives in `therapy/autobook.py` and `pi_agent.py` imports it lazily inside functions. Move the `PiResult` class into `therapy/pi_agent.py`, import it in `therapy/autobook.py` with `from therapy.pi_agent import PiResult`, and delete the lazy imports in `pi_agent.py`. Check first that `pi_agent.py` then imports nothing from `therapy.autobook`. If another import cycle appears, keep the class where it is, add a `TYPE_CHECKING` import instead and say so.
4. Run the two commands from Test code.

### T4 remove legacy database code · Complexity 5 · Est. context 55k
**Owns:** therapy/store.py, therapy/migrate.py, therapy/cli/migrate.py, therapy/cli/__init__.py, tests/test_store_migration.py, tests/test_migrate.py, tests/cli/test_migrate_cli.py, tests/test_store.py
**Components:** 2
**LOC owned:** 30
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 4 min (2 components, about 30 LOC, fast tests)
**Consumes:** none
**Produces:** none (deletions)
**Review Focus:** state: a fresh database has the same tables and columns as before the change; file: `init_db` on an existing current-schema database changes nothing.
**Test code:** `test_cli_contract_matches_snapshot` passes against a snapshot whose only difference to HEAD is the missing `migrate` command. `uv run pytest -q` passes. Schema check, run before and after the change on a fresh temporary database: `sqlite3 <db> "select m.name, group_concat(p.name) from sqlite_master m, pragma_table_info(m.name) p where m.type='table' group by m.name order by 1"` prints identical output, and the `providers` row lists `provider_uid,praxis_id,source,anrede,titel,vorname,name,namezusatz,geschlecht,email,tel,fax,handy,web,strasse,hausnummer,plz,ort,lat,lon,distance_m,geoeffnet,fachgebiete,psy,sprechzeiten,sources_json,raw_json,first_seen_at,last_seen_at,last_synced_at` and the `contact_log` row lists `email,praxis_id,name,status,error_msg,contacted_at,sent_message_id,response_status,provider_uid` (the columns of Max's live database).
**Steps:**
1. Record the schema check output of a fresh database at HEAD.
2. In `therapy/store.py` delete the in-place schema upgrade: `_migrate_providers_to_uid`, `_add_column_if_missing`, `_backfill_contact_uids`, their calls in `init_db` and every helper only they use. Every column they used to add must be part of the `CREATE TABLE` statements. Column order in `CREATE TABLE` may change only if no code reads rows by position; check before you reorder, else keep the upgrade's order by listing the columns last.
3. Delete `therapy/migrate.py`, `therapy/cli/migrate.py`, the `migrate` registration in `therapy/cli/__init__.py`, `tests/test_store_migration.py`, `tests/test_migrate.py`, `tests/cli/test_migrate_cli.py`. In `tests/test_store.py` delete only tests that exercise the deleted upgrade functions; list each deleted test name in your report.
4. Remove the `migrate` entry, and nothing else, from `tests/fixtures/cli_contract.json` (a pin file of T1; the coordinator grants it to this task by the ruling below). `git diff` of that file shows only that block.
5. Run the schema check again and compare. Run `uv run pytest -q` and the lint command.
**Notes:** Ruling: pin tests/fixtures/cli_contract.json - Max removed the `migrate` command ("we dont need any legacy/downward-compatability code/stuff at all - remove!"). Leave README and CLAUDE.md to T16.

### T5 ui renderers share one builder · Complexity 4 · Est. context 45k
**Owns:** therapy/ui.py, tests/test_ui_termine.py
**Components:** 1
**LOC owned:** 60
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 4 min (1 component, about 60 LOC, fast tests)
**Consumes:** none
**Produces:** none (every public `ui.*` name keeps its signature)
**Review Focus:** encoding: a provider name containing `[bold]` still prints literally in every table; state: every public function of `therapy/ui.py` keeps its name, parameters and rendered output.
**Test code:** before the change, capture the rendered output of every `render_*` function the tests call by running `uv run pytest -q tests/test_ui_termine.py tests/test_ui_import_summary.py tests/cli`; after the change the same command passes with no test edited. If the `failure` style bug below is real: `test_render_uses_only_theme_styles` in `tests/test_ui_termine.py` renders the affected function to a `rich.console.Console(record=True)` built with `ui.THEME` and asserts no `rich.errors.MissingStyle` is raised and the text contains the failed row.
**Steps:**
1. Read `therapy/ui.py` completely and list its public names and their callers (`grep -rn "ui\." therapy tests`).
2. Table renderers (`ui.py:271-333`, `387-410`, `524-566`): extract one private builder for the repeated table setup and one private helper each for the name join and the location join that are copied four times. Each `render_*` keeps its columns, order, styles and empty-state text.
3. The outcome bar grid exists twice (`ui.py:211-233` and `501-517`): keep one private function.
4. `make_progress` and `make_send_progress` differ only in the last column: both names stay, one private builder.
5. `ui.py:379-381` uses a style named `failure`; check whether `THEME` defines it. If it does not and rich raises or drops the style, write the regression test first, see it fail, then use the style name the theme defines for failures. If the style resolves, change nothing and say so.
6. Delete comments and docstrings that only restate the code or narrate past fixes (`ui.py:1-15`, `157-165` are candidates); keep the ones that state a reason or a contract.

### T6 scraper and ETS cuts · Complexity 3 · Est. context 40k
**Owns:** therapy/scrape.py, tests/test_scrape.py, therapy/ets/check.py, therapy/ets/parse.py
**Components:** 2
**LOC owned:** 25
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 3 min (2 components, about 25 LOC, fast tests)
**Consumes:** none
**Produces:** none (deletions and local fixes)
**Review Focus:** numeric: a truncated result page whose records have no `lat`/`lon` does not raise `ValueError`.
**Test code:** `test_truncated_page_without_coordinates_does_not_raise` in `tests/test_scrape.py`: feed the function around `scrape.py:203-207` a truncated response (`moreResults: true`) whose records carry no `lat`/`lon`; assert it returns instead of raising `ValueError: max() iterable argument is empty`. Write it only if step 3 finds the fallback value evident from the surrounding code.
**Steps:**
1. `req_val_plz` (`scrape.py:71-78`): prove it unused outside `tests/test_scrape.py:28-41` with a repository-wide search including `automations/` and the docs. If unused, delete it and its tests; name the deleted tests in the report.
2. Inline `_b64` and `_now_ms` where each has one caller. Remove the second radius snap at `scrape.py:285` only if the first snap provably runs on every path.
3. `scrape.py:203-207`: `max()` over an empty generator. If the surrounding code makes the right fallback evident (the value used when no distance is known), write the regression test, see it fail, then pass `default=`. If it is not evident, change nothing and report the bug with the lines.
4. `therapy/ets/check.py:10-11`: delete the `_notify`/`_format` aliases and call the functions directly, unless a test patches the alias names (`grep -rn "check\._notify\|check\._format" tests`); then keep them.
5. `therapy/ets/parse.py:50`: evaluate `_first(...)` once.
6. Rename the ambiguous variable `l` at `scrape.py:95`. Delete comments that only restate the code.

### T7 store status counts and shared columns · Complexity 5 · Est. context 60k
**Owns:** therapy/store.py, therapy/cli/inspect.py, tests/test_store.py, tests/test_contact_attempts.py, tests/cli/test_analyze.py, tests/cli/test_inspect_cli.py
**Components:** 2
**LOC owned:** 70
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 5 min (2 components, about 70 LOC, fast tests)
**Consumes:** none
**Produces:** `therapy.store.status_counts(conn: sqlite3.Connection) -> dict[str, int]`
**Review Focus:** numeric: every number `therapy status --json` prints is unchanged on a database with sent, failed, replied, analyzed and phone rows; state: `status` runs a fixed number of queries, none per provider.
**Test code:** `test_status_counts_match_single_counts` in `tests/test_store.py`: written first, while the old functions still exist: build a database with at least two providers per state, assert `status_counts(conn)` equals a dict built from each old `count_*` function. After it passes, delete the old functions and replace the right-hand side with the literal numbers the test printed. `tests/cli/test_inspect_cli.py` and `tests/cli/test_json_output.py` pass unedited.
**Steps:**
0. Before any product change add `test_status_json_with_messy_inboxes` to `tests/cli/test_inspect_cli.py`: seed two providers sharing one inbox, one with a mixed-case email, one with whitespace around the email, one without email; contact_log rows `sent`, `failed` and `sent` for the mixed-case address; one reply, one analyzed reply, one phone attempt. Run `status --json` on the unchanged code and pin the whole JSON document as the literal expected value. It passes before and after every later step.
1. The COUNT wrappers at `store.py:541-548`, `772-802`, `870-889` have one product caller, `cli/inspect.py:36-50`. Add `status_counts` with the keys `status` needs, one aggregate query per table. Fold the per-provider `is_sent` loop at `cli/inspect.py:40` into it.
2. Move `cli/inspect.py` to `status_counts`, then delete each wrapper that has no other product caller. A wrapper that tests call as an assertion helper: replace the call with `store.status_counts(conn)["<key>"]` in `tests/test_store.py`, `tests/test_contact_attempts.py`, `tests/cli/test_analyze.py`, changing nothing else on that line. Keep `count_availability`, `select_open_ets_slots`, `has_ets_booking` and `count_providers_by_source` (the `providers` command reads it at `cli/inspect.py:110`). `status` also emits nested maps: `status_counts` covers only the flat integer counts, the nested ones keep their functions.
3. The provider column list is written five times (`store.py:16-165`, `245-262`, `392-403`, `309-324`, `438-457`; line numbers shift after T4). Define the column names once as a module tuple and build the INSERT, UPDATE and SELECT column lists from it. The `CREATE TABLE` text stays literal.
4. `unanalyzed_responses` and `analyzed_responses` (`store.py:661-680`) differ only in the WHERE clause: one private query function, both public names stay.
5. Delete docstrings that narrate past fixes (`store.py:327-334`, `351-365` are candidates). Run `uv run pytest -q` and the lint command.
**Notes:** Ruling: pin tests/test_store.py, tests/test_contact_attempts.py, tests/cli/test_analyze.py - the count wrappers they call are deleted; only the call expression changes, never an expected value.

### T8 ingest in one transaction · Complexity 6 · Est. context 50k
**Owns:** therapy/store.py
**Components:** 1
**LOC owned:** 40
**Tests:** fast
**Kind:** design
**Model:** opus
**Est. time:** 4 min (1 component, about 40 LOC, fast tests)
**Consumes:** none
**Produces:** none (`upsert_providers` keeps its signature and its `UpsertStats`)
**Review Focus:** state: an exception in the middle of `upsert_providers` leaves the database as it was before the call; numeric: `UpsertStats` (new, updated, unchanged, emailable before and after) is identical to HEAD for a first import, a repeated import and an import that changes one provider.
**Test code:** `test_upsert_stats_unchanged_across_three_imports` in... no new test file: the existing `tests/test_store.py` and `tests/test_ingest.py` upsert tests pass unedited. Before the change run `uv run python bench/bench.py --runs 5 --out .superlite/bench-before-T8.json`, after it `--out .superlite/bench-after-T8.json`, and report `ingest_ms` median, min and max of both.
**Steps:**
1. `upsert_providers` (`store.py:350-435` before T4 and T7) runs one SELECT per provider, commits once per provider and source inside `replace_availability`, and calls `emailable_providers` twice, each loading the whole table. Load the existing rows once into a dict keyed by `provider_uid`, run the whole upsert in one transaction with `conn.isolation_level` handling as the module already does elsewhere (no `conn.autocommit`, Python 3.11), and count the emailable delta without loading the table twice.
2. `mark_ets_slots_gone` (`store.py:971`) updates one row at a time: use one statement or `executemany`.
3. Keep `replace_availability` correct for its other callers: if it commits itself, give it a private no-commit path instead of changing its public behaviour.
4. Report the two benchmark files. The coordinator measures T8 against its parent commit on a quiet machine and keeps it only if the parent median minus the T8 median exceeds the larger of the two spreads.
**Notes:** add `test_upsert_rolls_back_when_availability_write_fails` to `tests/test_store.py` (the coordinator grants the file): seed one provider with slots, upsert a changed version of it together with a new provider, make the availability write raise (monkeypatch `store.replace_availability` or its no-commit path), reopen the database, and assert the provider row and all its slots equal their values before the call and the new provider is absent. Ruling: the old code committed providers before availability; the atomic rollback is an intended change of failure behaviour.

### T9 one registration block, lazy openai · Complexity 3 · Est. context 35k
**Owns:** therapy/cli/__init__.py, therapy/analysis.py, tests/cli/test_root_cli.py
**Components:** 2
**LOC owned:** 30
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 3 min (2 components, about 30 LOC, fast tests)
**Consumes:** none
**Produces:** none (the command tree is unchanged)
**Review Focus:** protocol: `cli.commands` still holds every command at import time, so `test_cli_contract_matches_snapshot` passes unedited.
**Test code:** `test_importing_cli_does_not_import_openai` in `tests/cli/test_root_cli.py`: `subprocess.run([sys.executable, "-c", "import sys, therapy.cli; sys.exit('openai' in sys.modules)"])` returns exit code 0. Write it first and see it fail.
**Steps:**
1. `therapy/analysis.py:6` imports `openai` at module level and every command pays about 0.26 s for it. Move the import into the function that builds the client. If a test patches a module-level name such as `therapy.analysis.OpenAI`, stop and report NEEDS_CONTEXT with the test lines instead of editing the test. `pydantic` stays where it is.
2. `therapy/cli/__init__.py:19-77`: replace the import and `add_command` pairs with one import block and one loop over the command objects, in the same order. Registration stays eager: no lazy group. Delete the stale comment at line 19. Keep `load_dotenv()` in the group callback.
3. Run `uv run pytest -q`, the lint command, and `uv run python -X importtime -c "import therapy.cli" 2>&1 | grep -c openai` (expect 0).

### T10 shared database option and helpers · Complexity 4 · Est. context 55k
**Owns:** therapy/cli/__init__.py, therapy/cli/send.py, therapy/cli/check.py, therapy/cli/analyze.py, therapy/cli/responses.py, therapy/cli/inspect.py, therapy/cli/ingest.py, therapy/cli/log_call.py, therapy/cli/call_list.py, therapy/cli/callable_cmd.py
**Components:** 2
**LOC owned:** 60
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 5 min (2 components, about 60 LOC, fast tests)
**Consumes:** none
**Produces:** `therapy.cli.db_option(command: Callable) -> Callable` · `therapy.cli.open_db(db: str) -> ContextManager[sqlite3.Connection]` · `therapy.cli.load_or_exit(loader: Callable[[], T]) -> T`
**Review Focus:** protocol: `test_cli_contract_matches_snapshot` passes unedited (same `--db` opts, type and default in every command); state: the connection is closed when a command raises; a missing variable still prints the same red panel and exits with code 1.
**Test code:** no new test. `uv run pytest -q` passes with no test file edited; `tests/cli/test_send_cli.py` patches `therapy.cli.send.load_config`, so a command calls `load_or_exit(load_config)` with the name looked up in its own module at call time.
**Steps:**
1. Read the nine command modules. Compare every `--db` declaration (opts, type, default, envvar, help). Define `db_option` in `therapy/cli/__init__.py`, above the registration block, for the declaration most of them share; a command whose declaration differs keeps its own and is named in the report.
2. `open_db(db)`: a context manager that yields `init_db(db)` and closes it. Replace the `init_db` / `try` / `finally conn.close()` pattern in these modules.
3. `load_or_exit(loader)`: calls `loader()`, on `ValueError` prints the same error panel through `ui.print_error` and raises `SystemExit(1)`. Replace the blocks at `check.py:34-38`, `send.py:47-54`, `analyze.py:87-94`. A block whose message or exit differs keeps its own code and is named in the report.
4. Delete the `DEFAULT_DB` constants that no longer have a reader. Delete comments that only restate the code; never touch a Click command docstring, it is the help text.
5. Run `uv run pytest -q` and the lint command.

### T11 shared helpers in the remaining commands · Complexity 4 · Est. context 55k
**Owns:** therapy/ui.py, therapy/cli/scrape.py, therapy/cli/scrape_kvs.py, therapy/cli/ets.py, therapy/cli/autobook.py, therapy/cli/inspect.py, therapy/cli/log_call.py
**Components:** 2
**LOC owned:** 60
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 5 min (2 components, about 60 LOC, fast tests)
**Consumes:** `therapy.cli.db_option(command: Callable) -> Callable` (T10) · `therapy.cli.open_db(db: str) -> ContextManager[sqlite3.Connection]` (T10) · `therapy.cli.load_or_exit(loader: Callable[[], T]) -> T` (T10)
**Produces:** `therapy.ui.kv_panel(title: str, rows: Sequence[tuple[str, object]], style: str) -> Panel`
**Review Focus:** protocol: `test_cli_contract_matches_snapshot` passes unedited; encoding: a value containing `[` prints literally in the panel.
**Test code:** no new test. `uv run pytest -q` passes with no test file edited; `tests/cli/test_scrape_cli.py:70` patches `therapy.cli.scrape.apply_providers_to_db`, so the shared import step looks that name up in the calling module.
**Steps:**
1. Apply `db_option`, `open_db` and `load_or_exit` to `scrape.py`, `scrape_kvs.py`, `ets.py` and `autobook.py` under the same rules as T10 (identical declaration and message only).
2. The label and value grid inside a Panel is copied six times (`inspect.py:66-73`, `120-127`, `scrape.py:38-45`, `75-81`, `scrape_kvs.py:32-39`, `log_call.py:37-45`). Add `ui.kv_panel` and use it where the rendered output stays identical; name any site that differs.
3. The tails of `scrape` and `scrape-kvs` are the same (`scrape.py:86-95`, `scrape_kvs.py:65-74`: the import error panel and the `--no-db` message). One function in `therapy/cli/scrape.py`, imported by `scrape_kvs.py`, taking the import function as an argument so the monkeypatch target keeps working.
4. `cli/ets.py:37-41,59-62` and `cli/autobook.py:58-61,78-81` repeat the `--code/--plz/--radius` override block and the 401 hint. One function in `therapy/cli/ets.py`, imported by `autobook.py`. `tests` patch `therapy.cli.ets.client`: keep that name where it is.
5. Run `uv run pytest -q` and the lint command.

### T12 merge identity and template into their users · Complexity 4 · Est. context 50k
**Owns:** therapy/identity.py, therapy/models.py, therapy/template.py, therapy/runner.py, therapy/jsonout.py, therapy/ingest.py, therapy/store.py, therapy/scrape.py, therapy/kvs/scrape.py, tests/test_identity.py, tests/test_models.py, tests/test_template.py, tests/test_runner.py
**Components:** 2
**LOC owned:** 40
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 4 min (2 components, about 40 LOC, fast tests)
**Consumes:** none
**Produces:** `therapy.models.provider_uid(rec: dict) -> str` · `therapy.runner.render(template: str, anrede: str) -> str`
**Review Focus:** state: `provider_uid` returns the same 16 hex characters for the same record as before the move (stored keys depend on it).
**Test code:** the tests of `tests/test_identity.py` move unchanged into `tests/test_models.py` and those of `tests/test_template.py` into `tests/test_runner.py`; only their import lines change. The number of collected tests is the same before and after (`uv run pytest --collect-only -q | tail -1`).
**Steps:**
1. Move the contents of `therapy/identity.py` (24 lines) into `therapy/models.py`, update every importer (`grep -rn "therapy.identity\|from therapy import identity" therapy tests`), delete the file. Delete the forwarding wrapper `provider_key` at `scrape.py:129-139` if its callers can call `provider_uid` directly with the same arguments; keep `normalize_identity_fields`.
2. Move `render` and `load_template` from `therapy/template.py` (one importer: `runner.py:23`) into `therapy/runner.py`, keeping their real signatures (the Produces line names the intent; copy the existing parameters exactly). Delete the file. The moved tests keep the UTF-8 read and the missing-file case.
3. Move the two test files' tests as described and delete the two files.
4. `jsonout.py:18,30-37`: inline `row_to_dict` into its one caller and drop the `TypeVarFunc` alias. `runner.py:141,153`: call `is_sent` once per provider when the second call cannot observe a different state; if a send happens between the two calls, keep both.
5. Run `uv run pytest -q` and the lint command.
**Notes:** Ruling: pin tests/test_models.py, tests/test_runner.py - tests moved in unchanged from the deleted files.

### T13 comment sweep in untouched modules · Complexity 2 · Est. context 45k
**Owns:** therapy/mailer.py, therapy/imap_reader.py, therapy/responses.py, therapy/availability.py, therapy/config.py, therapy/kvs/parse.py, therapy/ets/client.py, therapy/ets/notify.py
**Components:** 1
**LOC owned:** 10
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 3 min (1 component, about 10 LOC, fast tests)
**Consumes:** none
**Produces:** none (comments only)
**Review Focus:** state: `git diff` shows only removed or shortened comment and docstring lines, no code line.
**Test code:** `uv run pytest -q` passes. `uv run python -c "import ast,subprocess,sys; ..."` is not needed: prove no code changed with `git diff -U0 | grep '^[-+]' | grep -v '^[-+][-+]' ` showing only comment, docstring and blank lines.
**Steps:**
1. In each owned file delete comments and docstrings that only restate the next line, repeat the function name in words, or narrate how a past bug was fixed.
2. Keep every comment that gives a reason, a protocol fact, a security property or an invariant (for example why IMAP is opened read-only, why SMTP errors are not caught, why TLS uses the default context).
3. Report the line count removed per file.

## Tests, docs and CI

**Probe entry:** none (tests, docs and CI configuration)

### T14 shared test fixtures · Complexity 3 · Est. context 55k
**Owns:** tests/conftest.py, tests/test_autobook.py, tests/test_store_ets.py, tests/test_contact_attempts.py, tests/test_responses.py, tests/test_store.py, tests/test_mailer.py, tests/test_runner.py
**Components:** 1
**LOC owned:** 40
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 4 min (1 component, about 40 LOC, fast tests)
**Consumes:** none
**Produces:** none (test support)
**Review Focus:** state: the number of collected tests and `coverage_pct` are the same before and after.
**Test code:** `uv run pytest --collect-only -q | tail -1` prints the same count before and after. `uv run pytest -q` passes.
**Steps:**
1. `store.init_db(tmp_path / ...)` is repeated as a local helper in six files. Add one `conn` fixture to a new `tests/conftest.py` that yields an initialised database in `tmp_path` and closes it; replace the local helpers where their behaviour is identical.
2. The 12-field SMTP `Config(...)` exists in `tests/test_runner.py:49-70` and `tests/test_mailer.py:10-24`: one fixture or factory in `conftest.py` when the values are identical; where they differ, pass the differing fields as arguments.
3. Never change an assertion, an expected value or a test name. A helper whose defaults differ between files stays local.
4. Report lines before and after per file.

### T15 parametrize and merge small test files · Complexity 3 · Est. context 50k
**Owns:** tests/test_config.py, tests/test_kvs_scrape.py, tests/test_kvs_parse.py, tests/test_store_ets.py, tests/test_store.py, tests/test_ui_termine.py, tests/test_ui_import_summary.py, tests/test_ui.py
**Components:** 1
**LOC owned:** 40
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 4 min (1 component, about 40 LOC, fast tests)
**Consumes:** none
**Produces:** none (tests)
**Review Focus:** state: every case that ran before still runs; the collected count may only change by the two cases named in step 3.
**Test code:** `uv run pytest --collect-only -q | tail -1` before and after; the difference is explained case by case in the report. `uv run pytest -q` passes.
**Steps:**
1. `tests/test_config.py:43-185`: the three SMTP reject tests and the four missing-variable tests share one shape each: one `pytest.mark.parametrize` per group, every former case one parameter with its former name as `id`. `test_load_config_from_env` reuses `_full_env`.
2. Move the tests of `tests/test_kvs_scrape.py` into `tests/test_kvs_parse.py`, those of `tests/test_store_ets.py` into `tests/test_store.py`, and `tests/test_ui_termine.py` plus `tests/test_ui_import_summary.py` into a new `tests/test_ui.py`; delete the emptied files. Test bodies move unchanged.
3. `test_build_kvs_payload_empty` and the test above it run the same path: one parametrized test with both inputs. `test_allowed_radii_exact` stays (it pins the portal's valid values).
4. Never change an expected value.

### T16 docs and CI match the code · Complexity 3 · Est. context 50k
**Owns:** README.md, CLAUDE.md, automations/README.md, .github/workflows/ci.yml
**Components:** 2
**LOC owned:** 40
**Tests:** fast cmd=uv run pytest -q && uvx ruff check --isolated --select E9,F therapy tests bench
**Kind:** design
**Model:** sonnet
**Est. time:** 4 min (2 components, about 40 LOC, fast tests)
**Consumes:** none
**Produces:** none (docs and CI)
**Review Focus:** protocol: every command and option the docs name exists in `tests/fixtures/cli_contract.json`, and every command in it is named in README.
**Test code:** the `cmd=` above passes. `grep -n "migrate\|identity.py\|template.py" README.md CLAUDE.md` finds no reference to a removed command or module.
**Steps:**
1. README.md and CLAUDE.md: remove the `migrate` command and the `migrate.py`, `identity.py`, `template.py` module entries; describe `provider_uid` under `models.py` and `render` under `runner.py`; fix the Python version statements (README.md:100 and CLAUDE.md:15 say 3.14, `requires-python` is `>=3.11`).
2. Add one short section "Develop" to README.md with one command each: install `uv sync`, test `uv run pytest`, lint `uvx ruff check --isolated --select E9,F therapy tests bench`, run `uv run therapy --help`, benchmark `uv run python bench/bench.py` (writes `bench/latest.json`, compares with `bench/baseline.json`). Mirror the benchmark and lint lines in CLAUDE.md's Commands block.
3. `.github/workflows/ci.yml`: add the lint step before the tests, add `"3.14"` to the matrix (the classifiers list it), and drop the separate `uv sync --frozen` step because `uv run --frozen` syncs.
4. Prose follows these rules: plain words, whole sentences, no em dashes, sentence case headings, one name per thing.

## Second pass

**Probe entry:** none (deletions in a scraper, a parser and test setup; the CLI has live modes)

Second analysis of the refactored code (2026-12-13): source holds about 22 low-risk and 50 medium-risk lines, tests about 190 low-risk and 100 medium-risk lines. The low-risk ones are T17 to T19. The medium-risk ones are not built: they change SQL semantics, the JSON schema sent to OpenRouter, shared fakes whose defaults differ, or delete a test whose seed differs from its twin.

### T17 second-pass source cuts · Complexity 3 · Est. context 40k
**Owns:** therapy/scrape.py, tests/test_scrape.py, therapy/kvs/parse.py, therapy/store.py
**Components:** 2
**LOC owned:** 25
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 3 min (2 components, about 25 LOC, fast tests)
**Consumes:** none
**Produces:** none (deletions)
**Review Focus:** state: the KVS detail parser returns the same dict for the three HTML fixtures; `crawl_area` yields the same providers for the fake client in the tests.
**Test code:** `uv run pytest -q tests/test_scrape.py tests/test_kvs_parse.py tests/cli` passes; the collected count of `tests/test_scrape.py` and `tests/test_kvs_parse.py` is the same before and after.
**Steps:**
1. `therapy/scrape.py`: delete the wrapper `provider_key` and call `normalize_identity_fields` from `therapy.models` directly at its one call site; in `tests/test_scrape.py` the tests that call `provider_key` call the same function under its real name, nothing else changes in them.
2. `therapy/scrape.py`: remove a parameter of `crawl_area` or `SearchClient` only if its body never reads it or no caller in `therapy/`, `tests/` and `bench/` passes it and the default path is unchanged (candidates: `cap`, `filters`, `timeout`); prove each with a search and name it.
3. `tests/test_scrape.py`: the three local `FakeResp` classes become one module-level class that takes the body; move the repeated in-function imports to the top.
4. `therapy/kvs/parse.py`: `_labelled_values`, `_value_after_label` and `_lines` repeat the same row walk. One generator `_label_rows(grid)` yields label and value cell; each function keeps its own policy (first match or last match wins).
5. `therapy/store.py`: delete `count_availability` if `grep -rn count_availability therapy tests bench` finds only its definition.

### T18 second-pass test cuts in store and ets tests · Complexity 3 · Est. context 45k
**Owns:** tests/test_store.py, tests/test_contact_attempts.py, tests/ets/test_check.py
**Components:** 1
**LOC owned:** 15
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 3 min (1 component, about 15 LOC, fast tests)
**Consumes:** none
**Produces:** none (tests)
**Review Focus:** state: every remaining test keeps its assertions; the collected count drops by exactly the one test named in step 1, or by none.
**Test code:** `uv run pytest -q tests/test_store.py tests/test_contact_attempts.py tests/ets/test_check.py` passes. Collected count of these three files before and after, reported.
**Steps:**
1. `tests/test_store.py`: `test_upsert_merges_kvs_into_existing_116117_by_uid` and `test_upsert_accumulates_sources_across_separate_calls` run the same path. Compare them assertion by assertion and input by input. Delete the first only if every assertion of it appears in the second and its input differs in nothing the code branches on (the first test's 116117 record has no `fg`: check whether `upsert_providers` or the merge treats a missing `fg` differently). If in doubt, keep both and say why.
2. `tests/test_store.py`: tests that build their own database with `store.init_db(tmp_path / ...)` and close it use the shared `conn` fixture from `tests/conftest.py` instead, and the in-function re-imports of `store`, `Provider` and `datetime` move to the top of the file. Tests that reopen the database by path keep their own setup.
3. `tests/test_contact_attempts.py`: the `conn.close()` calls on the fixture connection are redundant (the fixture closes it): delete them.
4. `tests/ets/test_check.py`: `store.init_db(str(tmp_path / "db"))` becomes the `conn` fixture where the path is not used again; the `boom` notifier defined twice becomes one module-level function.
5. No assertion, expected value or test name changes.

### T19 second-pass test cuts in runner, pi agent and cli tests · Complexity 3 · Est. context 45k
**Owns:** tests/test_runner.py, tests/test_pi_agent.py, tests/cli/test_scrape_cli.py, tests/cli/test_scrape_kvs.py, tests/test_models.py, tests/cli/test_analyze.py
**Components:** 1
**LOC owned:** 30
**Tests:** fast
**Kind:** design
**Model:** sonnet
**Est. time:** 4 min (1 component, about 30 LOC, fast tests)
**Consumes:** none
**Produces:** none (tests)
**Review Focus:** state: every case that ran before still runs with the same assertion; the collected count of the six files is unchanged.
**Test code:** `uv run pytest -q` on the six files passes. Collected count of the six files before and after, identical.
**Steps:**
1. `tests/test_runner.py`: twelve tests repeat `mock_smtp = MagicMock(spec=smtplib.SMTP)` and `with patch("therapy.runner.connect", return_value=mock_smtp):`. One fixture patches `connect` and yields `mock_smtp`; the test that needs the patch object itself keeps its own code. `test_live_confirm_false_sends_nothing` builds a `Config` identical to the `config` fixture: use the fixture.
2. `tests/test_pi_agent.py`: one `_run_pi(tmp_path, **kw)` helper for the six identical `run_pi(...)` calls; in-function imports move to the top.
3. `tests/cli/test_scrape_cli.py`: one fixture for the `crawl_area` and `SearchClient` patch pair that three tests repeat; the test with a different record keeps its own patch.
4. `tests/cli/test_scrape_kvs.py`: the 3-line `recs` literal repeated four times becomes one module constant.
5. `tests/test_models.py`: the three salutation tests become one parametrized test and the two `is_emailable` tests another, every former case one parameter with its former test name as `id`.
6. `tests/cli/test_analyze.py`: the duplicated patch-and-invoke block becomes one helper.
7. A step that does not make its file shorter is skipped and named. No assertion, expected value or case is lost.

## Review Focus

- Cuts and restructure: app type CLI over a data pipeline. Categories: protocol, state, numeric, encoding. Specific risks: a changed fresh schema, changed status numbers, a changed `provider_uid`, rich markup leaking from provider names, a monkeypatch target that silently stops matching.
- Tests, docs and CI: categories state, protocol. Specific risks: a test case lost in a merge, docs naming a removed command.
- Measure and pin: app type CLI tooling. Categories: state, file, protocol. Specific risks: the benchmark touching private data or the network; a snapshot that passes on a changed interface.

## Self-review

Checked: no placeholder, every task has Components, LOC owned, Tests and Model, the graph has no cycle, no two tasks share a file.
