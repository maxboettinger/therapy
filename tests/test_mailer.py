import smtplib
import ssl
from unittest.mock import MagicMock, patch, call
import pytest
from therapy.config import Config
from therapy.mailer import build_message, connect, send_with_retry


@pytest.fixture
def config():
    return Config(
        smtp_host="mail.test.de",
        smtp_port=587,
        smtp_user="user@test.de",
        smtp_password="secret",
        from_name="Test User",
        from_email="user@test.de",
        email_subject="Anfrage Therapieplatz",
        delay_min_seconds=0,
        delay_max_seconds=0,
        search_json="data/search_results.json",
        outreach_db="data/outreach.db",
        email_template="templates/outreach_email.txt",
    )


def test_connect_uses_verifying_tls_context_and_timeout(config):
    """STARTTLS must be upgraded with a verifying context, or the login credentials are
    exposed to a MITM. A connect timeout must also be set."""
    fake_smtp = MagicMock(spec=smtplib.SMTP)
    with patch("therapy.mailer.smtplib.SMTP", return_value=fake_smtp) as smtp_cls:
        connect(config)

    # A timeout was passed to the SMTP constructor.
    assert smtp_cls.call_args.kwargs.get("timeout") is not None
    # starttls was called with a real, verifying SSLContext.
    context = fake_smtp.starttls.call_args.kwargs.get("context")
    assert isinstance(context, ssl.SSLContext)
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True
    fake_smtp.login.assert_called_once_with(config.smtp_user, config.smtp_password)


def test_build_message_sets_required_headers(config):
    msg = build_message(config, "recipient@example.de", "Hello body")
    assert msg["To"] == "recipient@example.de"
    assert "Test User" in msg["From"]
    assert "user@test.de" in msg["From"]
    assert msg["Subject"] == "Anfrage Therapieplatz"
    assert msg["Message-ID"] is not None
    assert msg["Date"] is not None
    assert msg["Reply-To"] is not None


def test_build_message_body_is_plain_text(config):
    msg = build_message(config, "recipient@example.de", "Plain text body here")
    payload = msg.get_payload(decode=True).decode("utf-8")
    assert "Plain text body here" in payload
    assert msg.get_content_type() == "text/plain"


def test_build_message_unique_message_ids(config):
    msg1 = build_message(config, "a@test.de", "body")
    msg2 = build_message(config, "b@test.de", "body")
    assert msg1["Message-ID"] != msg2["Message-ID"]


def test_send_with_retry_sends_message(config):
    smtp = MagicMock(spec=smtplib.SMTP)
    result, _message_id = send_with_retry(smtp, config, "recipient@test.de", "Hello")
    smtp.send_message.assert_called_once()
    assert result is smtp


def test_send_with_retry_reconnects_on_disconnect(config):
    smtp = MagicMock(spec=smtplib.SMTP)
    smtp.send_message.side_effect = [smtplib.SMTPServerDisconnected(), None]

    new_smtp = MagicMock(spec=smtplib.SMTP)

    with patch("therapy.mailer.connect", return_value=new_smtp) as mock_connect:
        result, _message_id = send_with_retry(smtp, config, "recipient@test.de", "Hello")

    mock_connect.assert_called_once_with(config)
    assert new_smtp.send_message.call_count == 1
    assert result is new_smtp


def test_send_with_retry_propagates_smtp_recipients_refused(config):
    smtp = MagicMock(spec=smtplib.SMTP)
    smtp.send_message.side_effect = smtplib.SMTPRecipientsRefused({"bad@email": (550, b"User unknown")})

    with pytest.raises(smtplib.SMTPRecipientsRefused):
        send_with_retry(smtp, config, "bad@email", "body")


def test_send_with_retry_returns_message_id(config):
    smtp = MagicMock()
    returned, message_id = send_with_retry(smtp, config, "to@test.de", "body")
    assert returned is smtp
    assert message_id.startswith("<") and "@" in message_id
    sent_msg = smtp.send_message.call_args[0][0]
    assert sent_msg["Message-ID"] == message_id


@pytest.mark.parametrize("dropped", [BrokenPipeError(), ConnectionResetError(), TimeoutError()])
def test_send_with_retry_reconnects_on_dropped_socket(config, dropped):
    # A silently-closed idle connection surfaces as a raw socket error, not just
    # SMTPServerDisconnected. These must also trigger a reconnect-and-retry.
    smtp = MagicMock(spec=smtplib.SMTP)
    smtp.send_message.side_effect = [dropped, None]
    new_smtp = MagicMock(spec=smtplib.SMTP)

    with patch("therapy.mailer.connect", return_value=new_smtp) as mock_connect:
        result, _message_id = send_with_retry(smtp, config, "recipient@test.de", "Hello")

    mock_connect.assert_called_once_with(config)
    assert new_smtp.send_message.call_count == 1
    assert result is new_smtp
