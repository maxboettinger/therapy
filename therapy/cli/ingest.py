from __future__ import annotations

import click

from therapy import ui
from therapy.ingest import load_providers
from therapy.store import init_db, upsert_providers


@click.command()
@click.argument("json_paths", nargs=-1, required=True, metavar="JSON...")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")
def ingest(json_paths: tuple[str, ...], db: str) -> None:
    """Merge one or more 116117 JSON page(s) into the provider catalogue (no sending)."""
    providers = load_providers(*json_paths)
    conn = init_db(db)
    try:
        upsert_providers(conn, providers)
    finally:
        conn.close()
    ui.success(f"Ingested {len(providers)} providers from {len(json_paths)} file(s) into {db}.")
