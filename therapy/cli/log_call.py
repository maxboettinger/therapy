from __future__ import annotations

import click

from therapy import ui
from therapy.models import Provider
from therapy.store import PHONE_OUTCOMES, callable_targets, init_db, log_call


@click.command(name="log-call")
@click.argument("search")
@click.option("--outcome", type=click.Choice(PHONE_OUTCOMES), required=True,
              help="Call outcome.")
@click.option("--note", default=None, help="Optional free-text note.")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True,
              help="SQLite database path.")
def log_call_cmd(search: str, outcome: str, note: str | None, db: str) -> None:
    """Log a phone call to a provider matched by name/phone."""
    conn = init_db(db)
    try:
        matches = callable_targets(conn, search)
        if not matches:
            ui.print_error(f"No provider matches {search!r}.")
            raise SystemExit(1)
        if len(matches) == 1:
            chosen = matches[0]
        else:
            chosen = _disambiguate(matches)
        log_call(conn, chosen.provider_uid, outcome, note)
        name = ", ".join(p for p in (chosen.full_last_name, chosen.vorname) if p)
        ui.success(f"Logged '{outcome}' for {name} ({chosen.tel or 'no phone'}).")
    finally:
        conn.close()


def _disambiguate(matches: list[Provider]) -> Provider:
    grid = ui.Table.grid(padding=(0, 2))
    grid.add_column(style="label", justify="right")
    grid.add_column()
    for i, p in enumerate(matches, start=1):
        label = ", ".join(x for x in (p.full_last_name, p.vorname) if x)
        loc = " ".join(x for x in (str(p.plz or "").strip(), p.ort or "") if x)
        grid.add_row(str(i), ui.Text(f"{label}  {p.tel or ''}  {loc}", style="value"))
    ui.console.print(ui.Panel(grid, title="multiple matches", border_style="info",
                              box=ui.box.ROUNDED, expand=False))
    idx = click.prompt("Which provider? (number)", type=click.IntRange(1, len(matches)))
    return matches[idx - 1]
