from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import click

from therapy import jsonout, ui
from therapy.cli import db_option, open_db
from therapy.store import (
    PHONE_OUTCOMES,
    call_list_rows,
    callable_providers,
    recent_attempts,
)

_BERLIN = ZoneInfo("Europe/Berlin")


@click.command(name="call-list")
@db_option
@click.option("--uncontacted", is_flag=True, help="Only providers never called.")
@click.option("--reachable-now", is_flag=True, help="Only those whose phone window is open now.")
@jsonout.json_option
def call_list_cmd(db: str, uncontacted: bool, reachable_now: bool, output_json: bool) -> None:
    """Phone worklist: providers with a phone, uncontacted first."""
    with open_db(db) as conn:
        rows = call_list_rows(conn, uncontacted_only=uncontacted)
        if reachable_now:
            now = dt.datetime.now(_BERLIN)
            reachable = {
                h["provider_uid"]
                for h in callable_providers(conn, weekday=now.weekday(),
                                            time_hhmm=now.strftime("%H:%M"))
            }
            rows = [r for r in rows if r["provider_uid"] in reachable]
    if output_json:
        jsonout.emit(jsonout.rows_to_list(rows))
        return
    if not rows:
        ui.info("No providers with a phone to call.")
        return
    ui.render_call_list(rows)


@click.command(name="calls")
@db_option
@click.option("--outcome", default=None, type=click.Choice(PHONE_OUTCOMES), help="Filter by outcome.")
@click.option("--limit", type=int, default=20, show_default=True, help="Max rows.")
@jsonout.json_option
def calls_cmd(db: str, outcome: str | None, limit: int, output_json: bool) -> None:
    """Recent logged phone call attempts."""
    with open_db(db) as conn:
        rows = recent_attempts(conn, limit=limit, outcome=outcome)
    if output_json:
        jsonout.emit(jsonout.rows_to_list(rows))
        return
    if not rows:
        ui.info("No calls logged yet.")
        return
    ui.render_calls(rows)
