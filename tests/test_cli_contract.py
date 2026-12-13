"""Pins the public CLI: command names, options, defaults and types."""

from __future__ import annotations

import json
from pathlib import Path

import click

from therapy.cli import cli

FIXTURE = Path(__file__).parent / "fixtures" / "cli_contract.json"


def _param(p: click.Parameter) -> dict:
    info = {
        "name": p.name,
        "opts": list(p.opts),
        "secondary_opts": list(p.secondary_opts),
        "param_type_name": p.param_type_name,
        "type": p.type.name,
        "required": p.required,
        "multiple": p.multiple,
        "nargs": p.nargs,
        "default": repr(p.default),
        "envvar": p.envvar,
    }
    if isinstance(p.type, click.Choice):
        info["choices"] = list(p.type.choices)
    if isinstance(p, click.Option):
        info["is_flag"] = p.is_flag
        info["flag_value"] = repr(p.flag_value)
    return info


def build_contract(cmd: click.Command) -> dict:
    node = {"params": [_param(p) for p in cmd.params]}
    if isinstance(cmd, click.Group):
        node["commands"] = {n: build_contract(c) for n, c in sorted(cmd.commands.items())}
    return node


def test_cli_contract_matches_snapshot():
    expected = json.loads(FIXTURE.read_text())
    assert build_contract(cli) == expected
