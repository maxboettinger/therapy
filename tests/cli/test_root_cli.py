from __future__ import annotations

from click.testing import CliRunner

from therapy import __version__
from therapy.cli import cli


def test_version_flag_prints_version():
    result = CliRunner().invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_help_lists_commands():
    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Usage" in result.output
    for command in ("scrape", "ingest", "send", "status", "log", "providers", "migrate", "check", "analyze", "responses"):
        assert command in result.output, f"Expected '{command}' in --help output"
