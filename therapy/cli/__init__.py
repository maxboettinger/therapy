from __future__ import annotations

import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from typing import TypeVar

import click
from dotenv import load_dotenv

from therapy import __version__, ui
from therapy.store import init_db

T = TypeVar("T")

CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}

db_option = click.option(
    "--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path."
)


@contextmanager
def open_db(db: str) -> Iterator[sqlite3.Connection]:
    with closing(init_db(db)) as conn:
        yield conn


def load_or_exit(loader: Callable[[], T], hint: str | None = None) -> T:
    """Load a config; on a missing variable print the error panel and exit 1."""
    try:
        return loader()
    except ValueError as e:
        ui.print_error(f"Configuration error: {e}", hint)
        raise SystemExit(1)


@click.group(context_settings=CONTEXT_SETTINGS)
@click.version_option(__version__, "--version", prog_name="therapy")
def cli() -> None:
    """Find a psychotherapy placement: scrape 116117, ingest, and send outreach."""
    # Populate os.environ from .env so every subcommand's `envvar=` options resolve.
    load_dotenv()


from therapy.cli import (
    scrape,
    ingest,
    send,
    inspect,
    check,
    analyze,
    responses,
    scrape_kvs,
    callable_cmd,
    log_call,
    call_list,
    ets,
    autobook,
)

for _command in (
    scrape.scrape,
    ingest.ingest,
    send.send,
    inspect.status,
    inspect.log,
    inspect.providers,
    check.check,
    analyze.analyze,
    responses.responses,
    scrape_kvs.scrape_kvs_cmd,
    callable_cmd.callable_cmd,
    log_call.log_call_cmd,
    call_list.call_list_cmd,
    call_list.calls_cmd,
    ets.termine,
    autobook.autobook,
):
    cli.add_command(_command)
