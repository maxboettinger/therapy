from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Populate os.environ from a .env file once at import. Existing environment
# variables take precedence (load_dotenv does not override), so explicit env
# vars and test monkeypatching still win.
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


def _require_int(key: str) -> int:
    raw = _require(key)
    try:
        return int(raw)
    except ValueError:
        raise ValueError(f"Environment variable {key} must be an integer, got {raw!r}") from None


def _require_float(key: str) -> float:
    raw = _require(key)
    try:
        return float(raw)
    except ValueError:
        raise ValueError(f"Environment variable {key} must be a number, got {raw!r}") from None


def load_config() -> Config:
    # _require calls evaluate in field order, so a missing SMTP_HOST is reported
    # before anything else. Range validation happens after construction.
    config = Config(
        smtp_host=_require("SMTP_HOST"),
        smtp_port=_require_int("SMTP_PORT"),
        smtp_user=_require("SMTP_USER"),
        smtp_password=_require("SMTP_PASSWORD"),
        from_name=_require("FROM_NAME"),
        from_email=_require("FROM_EMAIL"),
        email_subject=_require("EMAIL_SUBJECT"),
        delay_min_seconds=_require_float("DELAY_MIN_SECONDS"),
        delay_max_seconds=_require_float("DELAY_MAX_SECONDS"),
        providers_csv=_require("PROVIDERS_CSV"),
        contact_log_db=_require("CONTACT_LOG_DB"),
        email_template=_require("EMAIL_TEMPLATE"),
    )

    if config.delay_min_seconds < 0 or config.delay_max_seconds < 0:
        raise ValueError("DELAY_MIN_SECONDS and DELAY_MAX_SECONDS must be non-negative")
    if config.delay_min_seconds > config.delay_max_seconds:
        raise ValueError("DELAY_MIN_SECONDS must not exceed DELAY_MAX_SECONDS")

    return config
