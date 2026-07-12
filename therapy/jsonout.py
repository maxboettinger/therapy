"""Machine-readable JSON output for the CLI.

Read/inspect commands accept ``--json`` and emit a single structured JSON document to
stdout instead of the rich terminal rendering, so the tool composes into scripts and
pipelines (``therapy status --json | jq ...``). The rich renderers in ``therapy/ui.py``
are left untouched; a command simply builds a plain dict/list and branches on the flag.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from typing import Any

import click

TypeVarFunc = Callable[..., Any]


def emit(obj: Any) -> None:
    """Print ``obj`` as a single-line JSON document to stdout.

    ``ensure_ascii=False`` keeps German characters readable; ``default=str`` makes stray
    non-serializable values (dates, Decimals) degrade gracefully instead of raising.
    """
    click.echo(json.dumps(obj, ensure_ascii=False, default=str))


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a ``sqlite3.Row`` to a plain dict (rows aren't JSON-serializable)."""
    return {key: row[key] for key in row.keys()}


def rows_to_list(rows: Any) -> list[dict[str, Any]]:
    """Convert an iterable of ``sqlite3.Row`` to a list of plain dicts."""
    return [row_to_dict(r) for r in rows]


_PROVIDER_FIELDS = (
    "provider_uid", "praxis_id", "source", "anrede", "titel", "vorname", "name",
    "namezusatz", "email", "tel", "fax", "handy", "web", "strasse", "hausnummer",
    "plz", "ort", "lat", "lon", "distance_m",
)


def provider_to_dict(provider: Any) -> dict[str, Any]:
    """A provider's public scalar fields for JSON output.

    Excludes the bulky ``raw``/``sources`` blobs and the nested Fachgebiete/Sprechzeiten
    arrays — callers wanting those can read the DB directly.
    """
    return {field: getattr(provider, field) for field in _PROVIDER_FIELDS}


def json_option(func: TypeVarFunc) -> TypeVarFunc:
    """Add a ``--json`` flag (stored as the ``output_json`` parameter) to a command."""
    return click.option(
        "--json",
        "output_json",
        is_flag=True,
        help="Emit machine-readable JSON instead of the formatted table.",
    )(func)
