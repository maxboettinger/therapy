from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import click

from therapy import ui
from therapy.store import (
    PHONE_OUTCOMES,
    call_list_rows,
    callable_providers,
    init_db,
    recent_attempts,
)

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
@click.option("--outcome", default=None, type=click.Choice(PHONE_OUTCOMES), help="Filter by outcome.")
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
