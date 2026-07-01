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
    search_json: str
    outreach_db: str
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
        search_json=_require("SEARCH_JSON"),
        outreach_db=_require("OUTREACH_DB"),
        email_template=_require("EMAIL_TEMPLATE"),
    )

    if config.delay_min_seconds < 0 or config.delay_max_seconds < 0:
        raise ValueError("DELAY_MIN_SECONDS and DELAY_MAX_SECONDS must be non-negative")
    if config.delay_min_seconds > config.delay_max_seconds:
        raise ValueError("DELAY_MIN_SECONDS must not exceed DELAY_MAX_SECONDS")

    return config


@dataclass(frozen=True)
class ImapConfig:
    imap_host: str
    imap_port: int
    imap_user: str
    imap_password: str


def load_imap_config() -> ImapConfig:
    return ImapConfig(
        imap_host=_require("IMAP_HOST"),
        imap_port=_require_int("IMAP_PORT"),
        imap_user=_require("IMAP_USER"),
        imap_password=_require("IMAP_PASSWORD"),
    )


@dataclass(frozen=True)
class AnalysisConfig:
    openrouter_api_key: str
    openrouter_model: str


def load_analysis_config() -> AnalysisConfig:
    return AnalysisConfig(
        openrouter_api_key=_require("OPENROUTER_API_KEY"),
        openrouter_model=_require("OPENROUTER_MODEL"),
    )


@dataclass(frozen=True)
class EtsConfig:
    code: str
    plz: str
    leistungen: str  # comma-separated Leistungsmerkmale, e.g. "G601,G381"
    radius: int


def load_ets_config() -> EtsConfig:
    raw_radius = os.getenv("ETS_RADIUS")
    radius = 5 if not raw_radius else int(raw_radius)
    return EtsConfig(
        code=_require("ETS_CODE"),
        plz=_require("ETS_PLZ"),
        leistungen=_require("ETS_LEISTUNGEN"),
        radius=radius,
    )


@dataclass(frozen=True)
class TelegramConfig:
    bot_token: str
    chat_id: str


def load_telegram_config() -> TelegramConfig:
    return TelegramConfig(
        bot_token=_require("TELEGRAM_BOT_TOKEN"),
        chat_id=_require("TELEGRAM_CHAT_ID"),
    )


@dataclass(frozen=True)
class PatientConfig:
    first_name: str
    last_name: str
    birthdate: str          # DD.MM.YYYY
    insurance: str          # Krankenkasse
    insurance_number: str   # Versichertennummer / KVNR
    phone: str
    email: str
    street: str
    plz: str
    city: str


def load_patient_config() -> PatientConfig:
    return PatientConfig(
        first_name=_require("PATIENT_FIRST_NAME"),
        last_name=_require("PATIENT_LAST_NAME"),
        birthdate=_require("PATIENT_BIRTHDATE"),
        insurance=_require("PATIENT_INSURANCE"),
        insurance_number=_require("PATIENT_INSURANCE_NUMBER"),
        phone=_require("PATIENT_PHONE"),
        email=_require("PATIENT_EMAIL"),
        street=_require("PATIENT_STREET"),
        plz=_require("PATIENT_PLZ"),
        city=_require("PATIENT_CITY"),
    )
