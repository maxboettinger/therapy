from __future__ import annotations

import click

from therapy import jsonout, ui
from therapy.store import init_db, search_responses

_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


@click.command()
@click.option("--db", **_DB)
@click.option("--outcome", default=None, help="Filter by analyzed outcome (e.g. declined, accepted).")
@click.option("--search", default=None, help="Case-insensitive substring over from_addr/subject/summary/outcome.")
@click.option("--unanalyzed", is_flag=True, help="Only responses not yet analyzed.")
@click.option("--detail", is_flag=True, help="Show the full analysis for each reply as panels instead of a table.")
@click.option("--limit", type=int, default=None, help="Max rows to show.")
@jsonout.json_option
def responses(
    db: str, outcome: str | None, search: str | None, unanalyzed: bool, detail: bool,
    limit: int | None, output_json: bool,
) -> None:
    """List or filter therapist replies found by `check` (and analyzed by `analyze`)."""
    conn = init_db(db)
    try:
        rows = search_responses(
            conn, outcome=outcome, search=search, unanalyzed=unanalyzed, limit=limit
        )
    finally:
        conn.close()
    if output_json:
        jsonout.emit(jsonout.rows_to_list(rows))
        return
    if not rows:
        ui.info("No matching responses.")
        return
    ui.render_responses(rows, detail=detail)
