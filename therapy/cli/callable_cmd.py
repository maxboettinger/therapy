from __future__ import annotations

import datetime as dt
import re
from zoneinfo import ZoneInfo

import click

from therapy import jsonout, ui
from therapy.store import callable_providers, init_db

_DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}
# Fixed English abbreviations indexed by weekday() (0=Monday), locale-independent.
_WD_LABELS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
_BERLIN = ZoneInfo("Europe/Berlin")
_AT_RE = re.compile(r"^(\d{1,2}):(\d{2})$")


def _validate_at(ctx: click.Context, param: click.Parameter, value: str | None) -> str | None:
    """Validate --at as HH:MM with hour 0-23 and minute 0-59."""
    if value is None:
        return value
    m = _AT_RE.match(value)
    if not m:
        raise click.BadParameter(f"{value!r} is not a valid HH:MM time (e.g. '09:30')", param=param)
    h, mi = int(m.group(1)), int(m.group(2))
    if not (0 <= h <= 23 and 0 <= mi <= 59):
        raise click.BadParameter(
            f"{value!r}: hour must be 0-23, minute 0-59", param=param
        )
    return value


@click.command(name="callable")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True,
              help="SQLite database path.")
@click.option("--day", type=click.Choice(list(_DAYS)), help="Weekday (default: today).")
@click.option("--at", "at_time", metavar="HH:MM", help="Time of day (default: now).",
              callback=_validate_at)
@jsonout.json_option
def callable_cmd(db: str, day: str | None, at_time: str | None, output_json: bool) -> None:
    """Show providers reachable by phone now (or on a given day/time), Europe/Berlin."""
    now = dt.datetime.now(_BERLIN)
    weekday = _DAYS[day] if day else now.weekday()
    time_hhmm = at_time if at_time else now.strftime("%H:%M")
    # Use fixed English abbreviation (locale-independent) when no --day was given,
    # so the label always matches the --day choices regardless of system locale.
    label = f"{day or _WD_LABELS[now.weekday()]} {time_hhmm}"

    conn = init_db(db)
    try:
        hits = callable_providers(conn, weekday=weekday, time_hhmm=time_hhmm)
    finally:
        conn.close()

    if output_json:
        jsonout.emit({
            "weekday": weekday,
            "time": time_hhmm,
            "providers": jsonout.rows_to_list(hits),
        })
        return
    if not hits:
        ui.info(f"No providers reachable by phone at {label}.")
        return
    ui.render_callable(hits, when=f"at {label}")
