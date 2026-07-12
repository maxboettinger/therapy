# Publish-ready hardening — design

Date: 2026-07-12
Status: approved

## Goal

Make the `therapy` project safe and polished to publish publicly on GitHub: fix
security/correctness bugs, add machine-readable output, complete packaging/metadata,
add CI, clean tracked artifacts, refresh docs, and purge private data from git history.

## Decisions (locked with the owner)

- **Git history:** rewrite in place with `git-filter-repo` (destructive; done last).
- **Python floor:** `>=3.11` (widest reasonable audience; only `conn.autocommit` needs a change).
- **116117 scraper:** keep, add a prominent personal/educational disclaimer.
- **License / author:** MIT, `Max Boettinger <perplexity@bttngr.de>`.
- **Scope:** everything (security, `--json`, packaging, CI, cleanup, docs).

## Workstreams

### 1. Security & correctness

- `mailer.py`: `smtplib.SMTP(host, port, timeout=30)`; `starttls(context=ssl.create_default_context())`.
- `imap_reader.py`: `IMAP4_SSL(host, port, ssl_context=ssl.create_default_context(), timeout=30)`;
  replace locale-dependent `strftime("%d-%b-%Y")` with an explicit English-month formatter
  (RFC 3501 dates are always English).
- `store.py`: replace `conn.autocommit` (3.12+) with `conn.isolation_level = None` around the
  provider-uid migration — identical manual-transaction behavior, valid on 3.11–3.14.

Tests: assert an SSL context is passed (SMTP + IMAP), assert IMAP date formats to English
regardless of locale, keep all migration tests green.

### 2. `--json` output layer

- New `therapy/jsonout.py`: `emit(obj)` prints `json.dumps(obj, ensure_ascii=False, default=str)`;
  `json_option` reusable Click decorator (`--json`, stored as `output_json`).
- Add `--json` to: `status`, `providers`, `log`, `responses`, `callable`, `call-list`,
  `calls`, `termine`, `autobook`. Each builds a plain dict/list and branches
  json→`emit` / else→`ui.render_*`. Renderers unchanged.

Tests: each command with `--json` emits parseable JSON with the expected top-level shape.

### 3. Packaging & metadata

- `pyproject.toml`: `requires-python = ">=3.11"`; add `license`, `authors`, `readme`,
  `keywords`, `classifiers`, `[project.urls]`; `openai>=2,<3`.
- `.python-version` unchanged for local dev (3.14 is compatible); CI covers 3.11–3.13.
- Add MIT `LICENSE`.

### 4. CI

- `.github/workflows/ci.yml`: matrix 3.11/3.12/3.13, `astral-sh/setup-uv`, `uv sync`,
  `uv run pytest`, on push + PR.

### 5. Cleanup & docs

- `git rm -r --cached` the tracked-but-ignored artifacts: `build/`, `therapy.egg-info/`,
  `docs.md`, `therapy/docs.md`, `.recall/`, `.superpowers/`, `.claude/`, and any tracked
  `data/` files. Confirm `.gitignore` covers them.
- README: add 116117 disclaimer, `--json` docs, LICENSE line; fix the test-count line.
- Run nori-docs pass so README/CLAUDE.md stay accurate.

### 6. Git history rewrite (LAST)

- Backup: `git bundle create ../therapy-backup.bundle --all` + a `pre-filter-backup` tag.
- `uvx git-filter-repo --invert-paths --path data/ --path .recall/ --path build/
  --path .superpowers/ --path .claude/ --path docs.md --path therapy/docs.md` (+ HAR path).
- Re-verify: no `JSESSIONID`, no `.db` backup, no PII files anywhere in history.
- Do **not** force-push; hand the owner the clean repo + push command.

## Order

1 → 2 → 3 → 4 → 5, committing each as a logical unit on the `publish-ready` branch;
run the full suite green; then 6.
