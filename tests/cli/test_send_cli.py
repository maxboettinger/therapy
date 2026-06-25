from __future__ import annotations

from click.testing import CliRunner

from therapy.cli import cli
from therapy.runner import RunResult


def test_send_dry_run_delegates(monkeypatch):
    captured = {}

    def fake_run(config, **kwargs):
        captured.update(kwargs)
        return RunResult(sent=2)

    monkeypatch.setattr("therapy.cli.send.run", fake_run)
    monkeypatch.setattr("therapy.cli.send.load_config", lambda: object())
    result = CliRunner().invoke(cli, ["send", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert captured["dry_run"] is True
    assert captured["confirm"] is None


def test_send_yes_skips_prompt(monkeypatch):
    captured = {}
    monkeypatch.setattr("therapy.cli.send.run", lambda config, **k: captured.update(k) or RunResult(sent=1))
    monkeypatch.setattr("therapy.cli.send.load_config", lambda: object())
    result = CliRunner().invoke(cli, ["send", "--yes"])
    assert result.exit_code == 0, result.output
    assert captured["confirm"] is None  # no prompt callback when --yes


def test_send_bare_passes_confirm_callback(monkeypatch):
    captured = {}
    monkeypatch.setattr("therapy.cli.send.run", lambda config, **k: captured.update(k) or RunResult())
    monkeypatch.setattr("therapy.cli.send.load_config", lambda: object())
    # Answer "n" to the eventual prompt; the callback is what we assert on.
    result = CliRunner().invoke(cli, ["send"], input="n\n")
    assert result.exit_code == 0, result.output
    assert callable(captured["confirm"])


def test_send_config_error_is_friendly(monkeypatch):
    def boom():
        raise ValueError("Missing required environment variable: SMTP_HOST")

    monkeypatch.setattr("therapy.cli.send.load_config", boom)
    result = CliRunner().invoke(cli, ["send", "--dry-run"])
    assert result.exit_code == 1
    assert "Configuration error" in result.output
