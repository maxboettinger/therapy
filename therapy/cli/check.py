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
