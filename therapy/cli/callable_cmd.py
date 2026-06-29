from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

import click

from therapy import ui
from therapy.store import callable_providers, init_db

_DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
_BERLIN = ZoneInfo("Europe/Berlin")


@click.command(name="callable")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True,
              help="SQLite database path.")
@click.option("--day", type=click.Choice(list(_DAYS)), help="Weekday (default: today).")
@click.option("--at", "at_time", metavar="HH:MM", help="Time of day (default: now).")
def callable_cmd(db: str, day: str | None, at_time: str | None) -> None:
    """Show providers reachable by phone now (or on a given day/time), Europe/Berlin."""
    now = dt.datetime.now(_BERLIN)
    weekday = _DAYS[day] if day else now.weekday()
    time_hhmm = at_time if at_time else now.strftime("%H:%M")
    label = f"{day or now.strftime('%a').lower()} {time_hhmm}"

    conn = init_db(db)
    try:
        hits = callable_providers(conn, weekday=weekday, time_hhmm=time_hhmm)
    finally:
        conn.close()

    if not hits:
        ui.info(f"No providers reachable by phone at {label}.")
        return
    ui.render_callable(hits, when=f"at {label}")
