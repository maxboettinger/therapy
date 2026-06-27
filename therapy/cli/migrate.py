from __future__ import annotations

import click

from therapy import ui
from therapy.migrate import migrate_contact_log
from therapy.store import init_db


@click.command()
@click.argument("old_db", type=click.Path(exists=True, dir_okay=False))
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="Target SQLite database.")
def migrate(old_db: str, db: str) -> None:
    """One-shot, idempotent import of a legacy contact_log.db into the email-keyed log."""
    conn = init_db(db)
    try:
        inserted = migrate_contact_log(old_db, conn)
    finally:
        conn.close()
    ui.success(f"Migrated {inserted} contact-log row(s) from {old_db} into {db}.")
