from __future__ import annotations

import click

from therapy.store import (
    count_analyzed,
    count_contacts,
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
    """Show pipeline counts: providers, emailable, sent, pending, failed."""
    conn = init_db(db)
    try:
        emailable = emailable_providers(conn)
        sent = count_contacts(conn, "sent")
        failed = count_contacts(conn, "failed")
        pending = sum(1 for p in emailable if not is_sent(conn, p.email)[0])
        click.echo(f"Providers : {count_providers(conn)}")
        click.echo(f"Emailable : {len(emailable)}")
        click.echo(f"Sent      : {sent}")
        click.echo(f"Pending   : {pending}")
        click.echo(f"Failed    : {failed}")
        responded = count_response_status(conn, "response_found")
        unchecked = count_response_status(conn, "unchecked")
        click.echo(f"Responses : {responded} found, {unchecked} unchecked")
        click.echo(f"Analyzed  : {count_analyzed(conn)} ({count_unanalyzed(conn)} pending)")
    finally:
        conn.close()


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
        click.echo("No contact-log entries.")
        return
    for r in rows:
        line = f"{r['contacted_at']}  {r['status']:<6}  {r['email']}  ({r['name']})"
        if r["error_msg"]:
            line += f"  — {r['error_msg']}"
        click.echo(line)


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
        click.echo("No matching providers.")
        return
    for p in results:
        loc = f"{p.plz} {p.ort}".strip()
        click.echo(f"[{p.praxis_id}] {p.full_last_name}, {p.vorname}  {p.email or '(no email)'}  {loc}")
