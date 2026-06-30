from __future__ import annotations

import click

from therapy import ui
from therapy.ingest import apply_providers_to_db, load_providers


@click.command()
@click.argument("json_paths", nargs=-1, required=True, metavar="JSON...")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")
def ingest(json_paths: tuple[str, ...], db: str) -> None:
    """Merge hand-saved 116117 and/or KVS JSON file(s) into the provider catalogue.

    The `scrape` and `scrape-kvs` commands import automatically; use `ingest` only for
    JSON you captured manually.
    """
    providers = load_providers(*json_paths)
    stats = apply_providers_to_db(providers, db)
    ui.render_import_summary(stats, db_path=db)
