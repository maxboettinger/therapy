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


# Subcommands are registered here by later tasks via cli.add_command(...).
import therapy.cli.scrape as _scrape_module

cli.add_command(_scrape_module.scrape)

import therapy.cli.ingest as _ingest_module

cli.add_command(_ingest_module.ingest)

import therapy.cli.send as _send_module

cli.add_command(_send_module.send)

import therapy.cli.inspect as _inspect_module

cli.add_command(_inspect_module.status)
cli.add_command(_inspect_module.log)
cli.add_command(_inspect_module.providers)

import therapy.cli.migrate as _migrate_module

cli.add_command(_migrate_module.migrate)

import therapy.cli.check as _check_module

cli.add_command(_check_module.check)

import therapy.cli.analyze as _analyze_module

cli.add_command(_analyze_module.analyze)

import therapy.cli.responses as _responses_module

cli.add_command(_responses_module.responses)

import therapy.cli.scrape_kvs as _scrape_kvs_module

cli.add_command(_scrape_kvs_module.scrape_kvs_cmd)

import therapy.cli.callable_cmd as _callable_module

cli.add_command(_callable_module.callable_cmd)

import therapy.cli.log_call as _log_call_module

cli.add_command(_log_call_module.log_call_cmd)

import therapy.cli.call_list as _call_list_module

cli.add_command(_call_list_module.call_list_cmd)
cli.add_command(_call_list_module.calls_cmd)

import therapy.cli.ets as _ets_module

cli.add_command(_ets_module.termine)

import therapy.cli.autobook as _autobook_module

cli.add_command(_autobook_module.autobook)
