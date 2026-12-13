import json
import os
import smtplib
from pathlib import Path

import pytest
from unittest.mock import MagicMock, patch

from therapy import store
from therapy.config import Config
from therapy.runner import RunResult, load_template, render, run


def _rec(praxis_id, email, anrede="Frau", titel="Dr.", name=None):
    return {
        "id": str(praxis_id),
        "anrede": anrede,
        "titel": titel,
        "vorname": "A",
        "name": name or f"Name{praxis_id}",
        "namezusatz": "",
        "geschlecht": "F",
        "email": email,
        "tel": "",
        "fax": "",
        "handy": "",
        "web": "",
        "strasse": "",
        "hausnummer": "",
        "plz": "",
        "ort": "",
        "lat": None,
        "lon": None,
        "distance": int(praxis_id),
        "geoeffnet": "OPEN",
        "fg": [],
        "psy": [],
        "tsz": [],
    }


def _write_json(path, records, more_results=False):
    payload = {"arztPraxisDatas": records, "suggestions": [], "moreResults": more_results}
    Path(path).write_text(json.dumps(payload), encoding="utf-8")
    return str(path)


@pytest.fixture
def config(tmp_path):
    json_path = _write_json(tmp_path / "search.json", [
        _rec(1, "mueller@test.de", name="Müller"),
        _rec(2, "meier@test.de", anrede="Herr", titel="", name="Meier"),
        _rec(3, ""),  # no email
    ])
    template_path = tmp_path / "email.txt"
    template_path.write_text("{anrede}\n\nTestnachricht.", encoding="utf-8")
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
        search_json=json_path,
        outreach_db=str(tmp_path / "outreach.db"),
        email_template=str(template_path),
    )


def _set_json(config, records):
    _write_json(config.search_json, records)


# --- dry run ---

def test_dry_run_counts_emailable_providers(config):
    result = run(config, dry_run=True)
    assert result.sent == 2
    assert result.failed == 0
    assert result.skipped == 0


def test_dry_run_writes_nothing_to_db(config):
    run(config, dry_run=True)
    assert not os.path.exists(config.outreach_db)


def test_dry_run_counts_unaddressable_as_failed(config):
    _set_json(config, [
        _rec(1, "praxis@test.de", anrede=""),  # no salutation possible
        _rec(2, "mueller@test.de", name="Müller"),
    ])
    result = run(config, dry_run=True)
    assert result.sent == 1
    assert result.failed == 1


# --- live run ---

def test_run_sends_to_all_emailable(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        result = run(config)
    assert result.sent == 2
    assert result.failed == 0
    assert mock_smtp.send_message.call_count == 2


def test_live_run_persists_sent_message_id(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        run(config, limit=1)
    conn = store.init_db(config.outreach_db)
    try:
        row = conn.execute("SELECT sent_message_id FROM contact_log WHERE status='sent'").fetchone()
        assert row["sent_message_id"] is not None
    finally:
        conn.close()


def test_run_populates_providers_table(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        run(config)
    conn = store.init_db(config.outreach_db)
    try:
        count = conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0]
    finally:
        conn.close()
    assert count == 3  # full catalog, including the provider without email


def test_run_skips_already_sent(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        run(config)
        result = run(config)
    assert result.sent == 0
    assert result.skipped == 2


def test_run_respects_preexisting_send_history(config):
    # A provider already marked sent (e.g. migrated from the old DB) is never re-contacted.
    conn = store.init_db(config.outreach_db)
    store.record(conn, "mueller@test.de", "Müller", 1, "sent")
    conn.close()
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        result = run(config)
    assert result.sent == 1
    assert result.skipped == 1
    assert mock_smtp.send_message.call_count == 1


def test_run_limit_restricts(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        result = run(config, limit=1)
    assert result.sent == 1
    assert mock_smtp.send_message.call_count == 1


def test_run_records_failed_on_smtp_error(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    mock_smtp.send_message.side_effect = smtplib.SMTPRecipientsRefused({"x": (550, b"err")})
    with patch("therapy.runner.connect", return_value=mock_smtp):
        result = run(config, limit=1)
    assert result.failed == 1
    assert result.sent == 0


def test_run_failed_provider_retried_on_rerun(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    mock_smtp.send_message.side_effect = [
        smtplib.SMTPRecipientsRefused({"x": (550, b"err")}),
        None,
    ]
    with patch("therapy.runner.connect", return_value=mock_smtp):
        r1 = run(config, limit=1)
        r2 = run(config, limit=1)
    assert r1.failed == 1
    assert r2.sent == 1


def test_run_shared_inbox_mailed_once(config):
    _set_json(config, [
        _rec(22, "praxis@fischer.de", name="Fischer"),
        _rec(23, "praxis@fischer.de", name="Lohmann"),
    ])
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        result = run(config)
    assert result.sent == 1
    assert mock_smtp.send_message.call_count == 1


def test_run_unaddressable_name_recorded_failed_and_loop_continues(config):
    _set_json(config, [
        _rec(1, "praxis@test.de", anrede=""),  # cannot build salutation
        _rec(2, "mueller@test.de", name="Müller"),
    ])
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        result = run(config)
    assert result.failed == 1
    assert result.sent == 1
    assert mock_smtp.send_message.call_count == 1


def test_run_no_emailable_returns_zero_without_smtp(config):
    _set_json(config, [_rec(1, "")])
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp) as mock_connect:
        result = run(config)
    assert result == RunResult(sent=0, failed=0, skipped=0)
    mock_connect.assert_not_called()


# --- test-email mode ---

def test_test_email_sends_to_override_address(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        result = run(config, test_email="override@test.de")
    assert mock_smtp.send_message.call_count == 1
    sent_msg = mock_smtp.send_message.call_args[0][0]
    assert sent_msg["To"] == "override@test.de"
    assert result.sent == 1


def test_test_email_does_not_write_to_db(config):
    mock_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.runner.connect", return_value=mock_smtp):
        run(config, test_email="override@test.de")
    assert not os.path.exists(config.outreach_db)


def test_test_email_with_no_providers_does_not_crash(config):
    _set_json(config, [_rec(1, "")])
    result = run(config, test_email="override@test.de")
    assert result.sent == 0
    assert result.failed == 0


# --- confirm hook ---

def test_live_confirm_false_sends_nothing(tmp_path, monkeypatch):
    json_path = _write_json(tmp_path / "search.json", [
        _rec(1, "mueller@test.de", name="Müller"),
    ])
    template_path = tmp_path / "email.txt"
    template_path.write_text("{anrede}\n\nTestnachricht.", encoding="utf-8")
    cfg = Config(
        smtp_host="mail.test.de",
        smtp_port=587,
        smtp_user="user@test.de",
        smtp_password="secret",
        from_name="Test User",
        from_email="user@test.de",
        email_subject="Anfrage",
        delay_min_seconds=0,
        delay_max_seconds=0,
        search_json=json_path,
        outreach_db=str(tmp_path / "outreach.db"),
        email_template=str(template_path),
    )

    monkeypatch.setattr(
        "therapy.runner.connect",
        lambda c: (_ for _ in ()).throw(AssertionError("connected")),
    )

    result = run(cfg, confirm=lambda pending, already: False)
    assert result.sent == 0
    assert result.failed == 0
    assert result.skipped == 0



# --- render ---

def test_render_replaces_anrede_with_salutation():
    template = "{anrede}\n\nIch suche einen Therapieplatz."
    result = render(template, "Sehr geehrte Frau Dr. Neugebauer-Kokott,")
    assert result.startswith("Sehr geehrte Frau Dr. Neugebauer-Kokott,")
    assert "Ich suche einen Therapieplatz." in result


def test_render_leaves_rest_of_template_unchanged():
    template = "{anrede}\n\nFester Text hier."
    result = render(template, "Sehr geehrter Herr Heller,")
    assert "Fester Text hier." in result


def test_render_replaces_every_occurrence():
    template = "{anrede} ... {anrede}"
    result = render(template, "Hallo,")
    assert result == "Hallo, ... Hallo,"


# --- load_template ---

def test_load_template_reads_file(tmp_path):
    template_file = tmp_path / "email.txt"
    template_file.write_text("{anrede}\n\nTestinhalt.", encoding="utf-8")
    content = load_template(str(template_file))
    assert "{anrede}" in content
    assert "Testinhalt." in content


def test_load_template_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_template(str(tmp_path / "nonexistent.txt"))
