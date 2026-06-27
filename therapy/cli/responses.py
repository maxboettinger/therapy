from __future__ import annotations

import click

from therapy.store import init_db, search_responses

_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


@click.command()
@click.option("--db", **_DB)
@click.option("--outcome", default=None, help="Filter by analyzed outcome (e.g. declined, accepted).")
@click.option("--search", default=None, help="Case-insensitive substring over from_addr/subject/summary/outcome.")
@click.option("--unanalyzed", is_flag=True, help="Only responses not yet analyzed.")
@click.option("--limit", type=int, default=None, help="Max rows to show.")
def responses(db: str, outcome: str | None, search: str | None, unanalyzed: bool, limit: int | None) -> None:
    """List or filter therapist replies found by `check` (and analyzed by `analyze`)."""
    conn = init_db(db)
    try:
        rows = search_responses(
            conn, outcome=outcome, search=search, unanalyzed=unanalyzed, limit=limit
        )
    finally:
        conn.close()
    if not rows:
        click.echo("No matching responses.")
        return
    for r in rows:
        tag = r["outcome"] or "unanalyzed"
        line = f"{r['received_at']}  [{tag}]  {r['from_addr']}  ({r['folder']})  {r['subject'] or ''}"
        if r["summary"]:
            line += f"\n        {r['summary']}"
        click.echo(line)
