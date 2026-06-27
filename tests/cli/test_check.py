from unittest.mock import patch, MagicMock

from click.testing import CliRunner

from therapy.cli.check import check


def test_check_invokes_reader_and_orchestrator(tmp_path):
    db = str(tmp_path / "outreach.db")
    runner = CliRunner()
    with patch("therapy.cli.check.load_imap_config") as cfg, \
         patch("therapy.cli.check.ImapReader") as reader_cls, \
         patch("therapy.cli.check.run_check") as run_check:
        cfg.return_value = MagicMock()
        reader_cls.return_value.__enter__.return_value = MagicMock()
        run_check.return_value = MagicMock(scanned=3, matched=1, new=1, skipped_before_send=0)
        result = runner.invoke(check, ["--db", db, "--dry-run"])
    assert result.exit_code == 0
    assert "matched" in result.output.lower()
    assert run_check.call_args.kwargs["dry_run"] is True


def test_check_config_error_is_friendly(tmp_path):
    runner = CliRunner()
    with patch("therapy.cli.check.load_imap_config", side_effect=ValueError("IMAP_HOST")):
        result = runner.invoke(check, ["--db", str(tmp_path / "x.db")])
    assert result.exit_code == 1
    assert "IMAP_HOST" in result.output
