from __future__ import annotations

import click

from therapy import ui
from therapy.cli import db_option
from therapy.ingest import apply_providers_to_db, load_providers


@click.command()
@click.argument("json_paths", nargs=-1, required=True, metavar="JSON...")
@db_option
def ingest(json_paths: tuple[str, ...], db: str) -> None:
    """Merge hand-saved 116117 and/or KVS JSON file(s) into the provider catalogue.

    The `scrape` and `scrape-kvs` commands import automatically; use `ingest` only for
    JSON you captured manually.
    """
    providers = load_providers(*json_paths)
    stats = apply_providers_to_db(providers, db)
    ui.render_import_summary(stats, db_path=db)
