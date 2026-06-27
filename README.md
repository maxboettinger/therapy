# therapy

Personal CLI for finding a psychotherapy placement in the German healthcare system via
data mining and outreach automation. One pipeline: a saved 116117 search response is
ingested into SQLite, an outreach sender emails providers, and a read-only IMAP scanner
detects + LLM-analyzes their replies.

> The data in `data/` and `research/` is private to the repo owner. This README covers
> setup and the tooling only.

## Requirements

- **Python 3.14** (see `requires-python` in `pyproject.toml`)
- **[uv](https://docs.astral.sh/uv/)** — manages the venv and dependencies

Always run commands through `uv run` so the project venv resolves correctly.

```bash
uv sync          # install/refresh all dependencies into the project venv
uv run pytest    # run the test suite (138 tests)
uv run therapy --help
```

## Libraries

You do **not** need to install anything by hand — `uv sync` pulls everything from
`pyproject.toml`. For the record:

| Concern | Library | Install |
| --- | --- | --- |
| **IMAP reply checking** | `imaplib` | **Standard library — ships with Python 3.14, nothing to install.** |
| Email parsing | `email` | Standard library. |
| SMTP outreach | `smtplib` | Standard library. |
| CLI | `click` | via `uv sync` |
| `.env` loading | `python-dotenv` | via `uv sync` |
| LLM reply analysis | `openai` (OpenRouter-compatible) + `pydantic` | via `uv sync` |

**On the IMAP library specifically:** mailbox access uses Python's built-in `imaplib`,
not a third-party package. This is deliberate — it is dependency-free and lets us hold the
read-only / no-data-loss guarantee directly: folders are opened with
`select(folder, readonly=True)` (which sends `EXAMINE`, never a writable `SELECT`) and
messages are fetched with `BODY.PEEK[]`, so no mail is ever marked read, moved, flagged, or
deleted. Note `imaplib` has **no `examine()` method** — read-only access is
`select(..., readonly=True)`. If you ever swap in a higher-level client (e.g. `IMAPClient`),
preserve that read-only contract.

## Configuration

Copy the required variables into a `.env` file (gitignored, never committed). `therapy send`
prints a friendly message naming any missing variable. Path vars: `SEARCH_JSON`,
`OUTREACH_DB`, `EMAIL_TEMPLATE`. IMAP vars: `IMAP_HOST`, `IMAP_PORT`, `IMAP_USER`,
`IMAP_PASSWORD`. Analysis vars: `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`.

## Commands

```bash
uv run therapy scrape --radius 10          # crawl 116117 -> data/search_results.json
uv run therapy ingest data/page1.json      # merge JSON page(s) into the DB
uv run therapy status                      # pipeline counts
uv run therapy providers --search müller   # search the catalogue

uv run therapy send --dry-run              # preview, no SMTP, no DB write
uv run therapy send --test-email you@x.de  # one real send to your address
uv run therapy send                        # guarded live run (preview + y/N prompt)

uv run therapy check --dry-run             # read-only IMAP scan, print matched replies
uv run therapy check                       # store matched replies, update response_status
uv run therapy analyze --dry-run           # LLM-analyze pending replies, print only
uv run therapy analyze                     # write structured analysis to the DB
uv run therapy responses --outcome declined # view/filter analyzed replies
```

This is real outreach to real people: default to `--dry-run` / `--test-email` when
verifying changes, and only do a live send when you mean it. The `check`/`analyze` reads
are always read-only.
