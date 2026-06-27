from __future__ import annotations

import click

from therapy import ui
from therapy.store import (
    count_analyzed,
    count_contacts,
    count_outcomes,
    count_providers,
    count_response_status,
    count_unanalyzed,
    emailable_providers,
    init_db,
    is_sent,
    recent_contacts,
    search_providers,
)

_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


@click.command()
@click.option("--db", **_DB)
def status(db: str) -> None:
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
    finally:
        conn.close()
    ui.render_status(counts, outcomes)


@click.command()
@click.option("--db", **_DB)
@click.option("--limit", type=int, default=20, show_default=True, help="Max rows to show.")
@click.option("--status", "status_filter", type=click.Choice(["sent", "failed"]), default=None, help="Filter by status.")
def log(db: str, limit: int, status_filter: str | None) -> None:
    """Show the most recent contact-log entries."""
    conn = init_db(db)
    try:
        rows = recent_contacts(conn, limit=limit, status=status_filter)
    finally:
        conn.close()
    if not rows:
        ui.info("No contact-log entries.")
        return
    ui.render_contact_log(rows)


@click.command()
@click.option("--db", **_DB)
@click.option("--search", default=None, help="Case-insensitive substring over name/vorname/ort.")
@click.option("--emailable/--all", default=True, show_default=True, help="Only providers with an email (deduped by inbox), or all.")
@click.option("--limit", type=int, default=None, help="Max providers to show.")
def providers(db: str, search: str | None, emailable: bool, limit: int | None) -> None:
    """List or search providers in the catalogue."""
    conn = init_db(db)
    try:
        results = search_providers(conn, search=search, emailable_only=emailable, limit=limit)
    finally:
        conn.close()
    if not results:
        ui.info("No matching providers.")
        return
    ui.render_providers(results)
