from __future__ import annotations

import click
from dotenv import load_dotenv

from therapy import __version__

CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}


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
