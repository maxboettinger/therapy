from __future__ import annotations

import click

from therapy import jsonout, ui
from therapy.store import (
    count_analyzed,
    count_contacts,
    count_outcomes,
    count_providers,
    count_providers_by_source,
    count_providers_with_phone,
    count_response_status,
    count_unanalyzed,
    count_uncontacted_phone,
    emailable_providers,
    init_db,
    is_sent,
    phone_outcome_counts,
    recent_contacts,
    search_providers,
)

_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


@click.command()
@click.option("--db", **_DB)
@jsonout.json_option
def status(db: str, output_json: bool) -> None:
    """Show the outreach pipeline as a funnel plus the breakdown of analyzed replies."""
    conn = init_db(db)
    try:
        emailable = emailable_providers(conn)
        counts = {
            "providers": count_providers(conn),
            "emailable": len(emailable),
            "sent": count_contacts(conn, "sent"),
            "failed": count_contacts(conn, "failed"),
            "pending": sum(1 for p in emailable if not is_sent(conn, p.email)[0]),
            "responded": count_response_status(conn, "response_found"),
            "unchecked": count_response_status(conn, "unchecked"),
            "analyzed": count_analyzed(conn),
            "unanalyzed": count_unanalyzed(conn),
        }
        outcomes = count_outcomes(conn)
        by_source = count_providers_by_source(conn)
        with_phone = count_providers_with_phone(conn)
        uncontacted_phone = count_uncontacted_phone(conn)
        phone_outcomes = phone_outcome_counts(conn)
    finally:
        conn.close()
    if output_json:
        jsonout.emit({
            "counts": counts,
            "outcomes": outcomes,
            "by_source": by_source,
            "phone": {
                "with_phone": with_phone,
                "uncontacted": uncontacted_phone,
                "outcomes": phone_outcomes,
            },
        })
        return
    ui.render_status(counts, outcomes)
    if by_source:
        grid = ui.Table.grid(padding=(0, 2))
        grid.add_column(style="label", justify="right")
        grid.add_column()
        for src, n in sorted(by_source.items()):
            grid.add_row(src, str(n))
        ui.console.print(ui.Panel(grid, title="providers by source", border_style="info",
                                  box=ui.box.ROUNDED, expand=False))
    if with_phone:
        ui.render_phone_status(with_phone, uncontacted_phone, phone_outcomes)


@click.command()
@click.option("--db", **_DB)
@click.option("--limit", type=int, default=20, show_default=True, help="Max rows to show.")
@click.option("--status", "status_filter", type=click.Choice(["sent", "failed"]), default=None, help="Filter by status.")
@jsonout.json_option
def log(db: str, limit: int, status_filter: str | None, output_json: bool) -> None:
    """Show the most recent contact-log entries."""
    conn = init_db(db)
    try:
        rows = recent_contacts(conn, limit=limit, status=status_filter)
    finally:
        conn.close()
    if output_json:
        jsonout.emit(jsonout.rows_to_list(rows))
        return
    if not rows:
        ui.info("No contact-log entries.")
        return
    ui.render_contact_log(rows)


@click.command()
@click.option("--db", **_DB)
@click.option("--search", default=None, help="Case-insensitive substring over name/vorname/ort.")
@click.option("--emailable/--all", default=True, show_default=True, help="Only providers with an email (deduped by inbox), or all.")
@click.option("--limit", type=int, default=None, help="Max providers to show.")
@jsonout.json_option
def providers(db: str, search: str | None, emailable: bool, limit: int | None, output_json: bool) -> None:
    """List or search providers in the catalogue."""
    conn = init_db(db)
    try:
        results = search_providers(conn, search=search, emailable_only=emailable, limit=limit)
        by_source = count_providers_by_source(conn)
    finally:
        conn.close()
    if output_json:
        jsonout.emit([jsonout.provider_to_dict(p) for p in results])
        return
    if not results:
        ui.info("No matching providers.")
        return
    ui.render_providers(results)
    if by_source:
        grid = ui.Table.grid(padding=(0, 2))
        grid.add_column(style="label", justify="right")
        grid.add_column()
        for src, n in sorted(by_source.items()):
            grid.add_row(src, str(n))
        ui.console.print(ui.Panel(grid, title="providers by source", border_style="info",
                                  box=ui.box.ROUNDED, expand=False))
