import csv
import smtplib
import pytest
from unittest.mock import MagicMock, patch, call
from outreach.config import Config
from outreach.runner import RunResult, load_providers, run


@pytest.fixture
def config(tmp_path):
    db_path = str(tmp_path / "test.db")
    csv_path = str(tmp_path / "providers.csv")
    template_path = str(tmp_path / "email.txt")

    with open(template_path, "w", encoding="utf-8") as f:
        f.write("{anrede}\n\nTestnachricht.")

    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["praxis_id", "name", "email", "specialty"])
        writer.writeheader()
        writer.writerow({"praxis_id": "1", "name": "Frau Müller", "email": "mueller@test.de", "specialty": "Psychotherapie"})
        writer.writerow({"praxis_id": "2", "name": "Herr Meier", "email": "meier@test.de", "specialty": "Psychotherapie"})
        writer.writerow({"praxis_id": "3", "name": "Frau Koch", "email": "", "specialty": "Psychotherapie"})  # no email

    return Config(
        smtp_host="mail.test.de",
        smtp_port=587,
        smtp_user="user@test.de",
        smtp_password="secret",
        from_name="Test User",
        from_email="user@test.de",
        email_subject="Anfrage",
        delay_min_seconds=0,
        delay_max_seconds=0,
        providers_csv=csv_path,
        contact_log_db=db_path,
        email_template=template_path,
    )


def test_load_providers_filters_empty_email(config):
    providers = load_providers(config.providers_csv)
    assert len(providers) == 2
    assert all(p["email"] for p in providers)


def test_load_providers_sorted_by_praxis_id(config):
    providers = load_providers(config.providers_csv)
    ids = [int(p["praxis_id"]) for p in providers]
    assert ids == sorted(ids)


def test_load_providers_deduplicates_shared_email_keeping_lowest_praxis_id(config):
    # Several 116117 listings can share one practice inbox (Gemeinschaftspraxis).
    # Only the first listing (lowest praxis_id) is kept so the inbox is mailed once.
    _write_csv(config.providers_csv, [
        {"praxis_id": "23", "name": "Frau Sophie Lohmann", "email": "praxis@fischer.de", "specialty": "x"},
        {"praxis_id": "22", "name": "Frau Kathrin Fischer", "email": "praxis@fischer.de", "specialty": "x"},
        {"praxis_id": "5", "name": "Herr Meier", "email": "meier@test.de", "specialty": "x"},
    ])
    providers = load_providers(config.providers_csv)
    emails = [p["email"] for p in providers]
    assert emails == ["meier@test.de", "praxis@fischer.de"]
    fischer = next(p for p in providers if p["email"] == "praxis@fischer.de")
    assert fischer["praxis_id"] == "22"  # lowest id wins, not the row order in the file


def test_load_providers_dedup_is_case_insensitive(config):
    _write_csv(config.providers_csv, [
        {"praxis_id": "1", "name": "Frau Fischer", "email": "Praxis@Fischer.de", "specialty": "x"},
        {"praxis_id": "2", "name": "Frau Lohmann", "email": "praxis@fischer.de", "specialty": "x"},
    ])
    providers = load_providers(config.providers_csv)
    assert len(providers) == 1


def test_run_mails_shared_inbox_only_once(config):
    _write_csv(config.providers_csv, [
        {"praxis_id": "22", "name": "Frau Kathrin Fischer", "email": "praxis@fischer.de", "specialty": "x"},
        {"praxis_id": "23", "name": "Frau Sophie Lohmann", "email": "praxis@fischer.de", "specialty": "x"},
    ])
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config)
    assert result.sent == 1
    assert mock_smtp.send_message.call_count == 1


def test_run_dry_run_returns_correct_counts(config):
    result = run(config, dry_run=True)
    assert result.sent == 2
    assert result.failed == 0
    assert result.skipped == 0


def test_run_dry_run_writes_nothing_to_db(config):
    run(config, dry_run=True)
    import os
    assert not os.path.exists(config.contact_log_db)


def test_run_sends_to_all_providers_with_email(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config)
    assert result.sent == 2
    assert result.failed == 0
    assert result.skipped == 0
    assert mock_smtp.send_message.call_count == 2


def test_run_skips_already_sent(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        run(config)           # first run: sends 2
        result = run(config)  # second run: skips 2

    assert result.sent == 0
    assert result.skipped == 2


def test_run_limit_restricts_to_n_providers(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config, limit=1)
    assert result.sent == 1
    assert mock_smtp.send_message.call_count == 1


def test_run_records_failed_on_smtp_error(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    mock_smtp.send_message.side_effect = smtplib.SMTPRecipientsRefused({"x": (550, b"err")})
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config, limit=1)
    assert result.failed == 1
    assert result.sent == 0


def test_run_failed_provider_is_retried_on_rerun(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    mock_smtp.send_message.side_effect = [
        smtplib.SMTPRecipientsRefused({"x": (550, b"err")}),  # first run: fails
        None,  # second run: succeeds
        None,  # second run: second provider also succeeds
    ]
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result1 = run(config, limit=1)
        result2 = run(config, limit=1)
    assert result1.failed == 1
    assert result2.sent == 1


def test_run_test_email_sends_to_override_address(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config, test_email="override@test.de")

    assert mock_smtp.send_message.call_count == 1
    sent_msg = mock_smtp.send_message.call_args[0][0]
    assert sent_msg["To"] == "override@test.de"
    assert result.sent == 1


def test_run_test_email_does_not_write_to_db(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        run(config, test_email="override@test.de")
        result = run(config, limit=1)

    # Provider 1 should NOT be marked sent — test run didn't record it
    assert result.sent == 1


def _write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["praxis_id", "name", "email", "specialty"])
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def test_run_unparseable_name_is_recorded_failed_and_loop_continues(config):
    # An unparseable name must not abort the batch: it is recorded as a failure
    # and the following provider is still contacted.
    _write_csv(config.providers_csv, [
        {"praxis_id": "1", "name": "Psychotherapeutische Praxis am Park", "email": "praxis@test.de", "specialty": "x"},
        {"praxis_id": "2", "name": "Frau Müller", "email": "mueller@test.de", "specialty": "x"},
    ])
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp):
        result = run(config)

    assert result.failed == 1
    assert result.sent == 1
    assert mock_smtp.send_message.call_count == 1  # only the parseable provider was sent


def test_run_dry_run_counts_unparseable_name_as_failed(config):
    _write_csv(config.providers_csv, [
        {"praxis_id": "1", "name": "Praxis ohne Anrede", "email": "praxis@test.de", "specialty": "x"},
        {"praxis_id": "2", "name": "Frau Müller", "email": "mueller@test.de", "specialty": "x"},
    ])
    result = run(config, dry_run=True)
    assert result.sent == 1
    assert result.failed == 1


def test_run_no_providers_with_email_returns_zero_without_smtp(config):
    _write_csv(config.providers_csv, [
        {"praxis_id": "1", "name": "Frau Müller", "email": "", "specialty": "x"},
    ])
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("outreach.runner.connect", return_value=mock_smtp) as mock_connect:
        result = run(config)
    assert result == RunResult(sent=0, failed=0, skipped=0)
    mock_connect.assert_not_called()


def test_run_test_email_with_no_providers_does_not_crash(config):
    _write_csv(config.providers_csv, [
        {"praxis_id": "1", "name": "Frau Müller", "email": "", "specialty": "x"},
    ])
    result = run(config, test_email="override@test.de")
    assert result.sent == 0
    assert result.failed == 0
