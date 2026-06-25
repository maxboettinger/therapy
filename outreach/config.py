from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    from_name: str
    from_email: str
    email_subject: str
    delay_min_seconds: float
    delay_max_seconds: float
    providers_csv: str
    contact_log_db: str
    email_template: str


def _require(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise ValueError(f"Missing required environment variable: {key}")
    return value


def load_config() -> Config:
    return Config(
        smtp_host=_require("SMTP_HOST"),
        smtp_port=int(_require("SMTP_PORT")),
        smtp_user=_require("SMTP_USER"),
        smtp_password=_require("SMTP_PASSWORD"),
        from_name=_require("FROM_NAME"),
        from_email=_require("FROM_EMAIL"),
        email_subject=_require("EMAIL_SUBJECT"),
        delay_min_seconds=float(_require("DELAY_MIN_SECONDS")),
        delay_max_seconds=float(_require("DELAY_MAX_SECONDS")),
        providers_csv=_require("PROVIDERS_CSV"),
        contact_log_db=_require("CONTACT_LOG_DB"),
        email_template=_require("EMAIL_TEMPLATE"),
    )
