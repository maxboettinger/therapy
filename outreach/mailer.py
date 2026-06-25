from __future__ import annotations

import smtplib
import uuid
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from outreach.config import Config


def connect(config: Config) -> smtplib.SMTP:
    smtp = smtplib.SMTP(config.smtp_host, config.smtp_port)
    smtp.ehlo()
    smtp.starttls()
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
    msg["MIME-Version"] = "1.0"
    msg.set_content(body, charset="utf-8")
    return msg


def send_with_retry(
    smtp: smtplib.SMTP, config: Config, to_email: str, body: str
) -> smtplib.SMTP:
    """Send email, reconnecting once on disconnect. Returns active SMTP connection."""
    msg = build_message(config, to_email, body)
    try:
        smtp.send_message(msg)
    except smtplib.SMTPServerDisconnected:
        smtp = connect(config)
        smtp.send_message(msg)
    return smtp
