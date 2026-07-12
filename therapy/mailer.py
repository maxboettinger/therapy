from __future__ import annotations

import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from therapy.config import Config

# Seconds to wait on connect and each SMTP command before giving up, so a dead or
# unresponsive server can never hang the send loop indefinitely.
SMTP_TIMEOUT = 30.0


def connect(config: Config) -> smtplib.SMTP:
    """Open an authenticated STARTTLS SMTP connection.

    STARTTLS is upgraded with a verifying ``ssl.create_default_context()`` (certificate
    chain + hostname checked): ``smtplib``'s default context does *not* verify, which would
    expose the login credentials to a man-in-the-middle. The connect/command timeout keeps
    an unresponsive server from stalling the run forever.
    """
    smtp = smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=SMTP_TIMEOUT)
    smtp.ehlo()
    smtp.starttls(context=ssl.create_default_context())
    smtp.ehlo()
    smtp.login(config.smtp_user, config.smtp_password)
    return smtp


def build_message(config: Config, to_email: str, body: str) -> EmailMessage:
    domain = config.from_email.split("@")[1]
    msg = EmailMessage()
    msg["From"] = f"{config.from_name} <{config.from_email}>"
    msg["Reply-To"] = f"{config.from_name} <{config.from_email}>"
    msg["To"] = to_email
    msg["Subject"] = config.email_subject
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=domain)
    msg.set_content(body, charset="utf-8")
    return msg


def send_with_retry(
    smtp: smtplib.SMTP, config: Config, to_email: str, body: str
) -> tuple[smtplib.SMTP, str]:
    """Send email, reconnecting once on a dropped connection.

    Returns ``(active_smtp_connection, message_id)`` — the message's ``Message-ID`` is
    captured so callers can persist it for later reply matching.

    Long delays between sends mean the server may silently close an idle connection. That
    surfaces either as ``SMTPServerDisconnected`` or as a raw socket error
    (``ConnectionError`` — broken pipe / reset — or ``TimeoutError``), so all three trigger a
    single reconnect-and-retry. Note ``smtplib.SMTPException`` subclasses ``OSError``, so we
    deliberately do *not* catch bare ``OSError``: application-level failures such as
    ``SMTPRecipientsRefused`` must propagate to the caller to be recorded as ``failed``
    rather than silently retried.
    """
    msg = build_message(config, to_email, body)
    message_id = msg["Message-ID"]
    try:
        smtp.send_message(msg)
    except (smtplib.SMTPServerDisconnected, ConnectionError, TimeoutError):
        smtp = connect(config)
        smtp.send_message(msg)
    return smtp, message_id
