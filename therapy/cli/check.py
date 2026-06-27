from __future__ import annotations

import click
from rich.text import Text

from therapy import ui
from therapy.config import load_imap_config
from therapy.imap_reader import ImapReader
from therapy.responses import CheckResult, check as run_check
from therapy.store import init_db

_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


def _echo(message: str) -> None:
    """Render a check progress line, colouring matches green and warnings yellow."""
    text = Text(message)
    stripped = message.lstrip()
    if stripped.startswith("MATCH"):
        text.stylize("success")
    elif stripped.startswith("WARN"):
        text.stylize("warning")
    else:
        text.stylize("muted")
    ui.console.print(text)


@click.command()
@click.option("--db", **_DB)
@click.option("--dry-run", is_flag=True, help="Print matched replies without writing the DB.")
@click.option("--limit", type=int, metavar="N", help="Process at most N messages (spot check).")
def check(db: str, dry_run: bool, limit: int | None) -> None:
    """Search the reply mailbox (read-only IMAP) for therapist responses."""
    try:
        imap_config = load_imap_config()
    except ValueError as e:
        ui.print_error(f"Configuration error: {e}", "Did you set IMAP_* in your .env?")
        raise SystemExit(1)

    conn = init_db(db)
    try:
        with ImapReader(imap_config) as reader, ui.console.status(
            "[label]Scanning mailbox (read-only)…", spinner="dots"
        ):
            result: CheckResult = run_check(
                conn, reader, limit=limit, dry_run=dry_run, echo=_echo
            )
    finally:
        conn.close()

    mode = "DRY RUN · " if dry_run else ""
    style = "success" if result.matched else "muted"
    ui.console.print(Text(
        f"{mode}Check complete: {result.scanned} scanned, {result.matched} matched, "
        f"{result.new} new, {result.skipped_before_send} skipped (before send)",
        style=style,
    ))
