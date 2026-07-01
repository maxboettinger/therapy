import os
import pytest
from therapy.config import (
    Config,
    load_config,
    ImapConfig,
    AnalysisConfig,
    load_imap_config,
    load_analysis_config,
)


def test_load_config_from_env(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "mail.test.de")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USER", "user@test.de")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.setenv("FROM_NAME", "Test User")
    monkeypatch.setenv("FROM_EMAIL", "user@test.de")
    monkeypatch.setenv("EMAIL_SUBJECT", "Anfrage")
    monkeypatch.setenv("DELAY_MIN_SECONDS", "5")
    monkeypatch.setenv("DELAY_MAX_SECONDS", "10")
    monkeypatch.setenv("SEARCH_JSON", "data/search_results.json")
    monkeypatch.setenv("OUTREACH_DB", "data/outreach.db")
    monkeypatch.setenv("EMAIL_TEMPLATE", "templates/outreach_email.txt")

    cfg = load_config()

    assert cfg.smtp_host == "mail.test.de"
    assert cfg.smtp_port == 587
    assert cfg.smtp_user == "user@test.de"
    assert cfg.smtp_password == "secret"
    assert cfg.from_name == "Test User"
    assert cfg.from_email == "user@test.de"
    assert cfg.email_subject == "Anfrage"
    assert cfg.delay_min_seconds == 5.0
    assert cfg.delay_max_seconds == 10.0
    assert cfg.search_json == "data/search_results.json"
    assert cfg.outreach_db == "data/outreach.db"
    assert cfg.email_template == "templates/outreach_email.txt"


def test_load_config_missing_required_var(monkeypatch):
    # Unset all env vars to simulate missing config
    for key in ["SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD",
                "FROM_NAME", "FROM_EMAIL", "EMAIL_SUBJECT",
                "DELAY_MIN_SECONDS", "DELAY_MAX_SECONDS",
                "SEARCH_JSON", "OUTREACH_DB", "EMAIL_TEMPLATE"]:
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(ValueError, match="SMTP_HOST"):
        load_config()


def _full_env(monkeypatch, **overrides):
    env = {
        "SMTP_HOST": "mail.test.de", "SMTP_PORT": "587",
        "SMTP_USER": "user@test.de", "SMTP_PASSWORD": "secret",
        "FROM_NAME": "Test User", "FROM_EMAIL": "user@test.de",
        "EMAIL_SUBJECT": "Anfrage", "DELAY_MIN_SECONDS": "5",
        "DELAY_MAX_SECONDS": "10", "SEARCH_JSON": "data/search_results.json",
        "OUTREACH_DB": "data/outreach.db",
        "EMAIL_TEMPLATE": "templates/outreach_email.txt",
    }
    env.update(overrides)
    for key, value in env.items():
        monkeypatch.setenv(key, value)


def test_load_config_rejects_non_numeric_port(monkeypatch):
    _full_env(monkeypatch, SMTP_PORT="not-a-number")
    with pytest.raises(ValueError, match="SMTP_PORT must be an integer"):
        load_config()


def test_load_config_rejects_min_greater_than_max(monkeypatch):
    _full_env(monkeypatch, DELAY_MIN_SECONDS="60", DELAY_MAX_SECONDS="30")
    with pytest.raises(ValueError, match="must not exceed"):
        load_config()


def test_load_config_rejects_negative_delay(monkeypatch):
    _full_env(monkeypatch, DELAY_MIN_SECONDS="-1", DELAY_MAX_SECONDS="10")
    with pytest.raises(ValueError, match="non-negative"):
        load_config()


def test_load_imap_config_from_env(monkeypatch):
    monkeypatch.setenv("IMAP_HOST", "imap.test.de")
    monkeypatch.setenv("IMAP_PORT", "993")
    monkeypatch.setenv("IMAP_USER", "user@test.de")
    monkeypatch.setenv("IMAP_PASSWORD", "secret")
    cfg = load_imap_config()
    assert cfg == ImapConfig(
        imap_host="imap.test.de",
        imap_port=993,
        imap_user="user@test.de",
        imap_password="secret",
    )


def test_load_imap_config_missing_var(monkeypatch):
    for key in ["IMAP_HOST", "IMAP_PORT", "IMAP_USER", "IMAP_PASSWORD"]:
        monkeypatch.delenv(key, raising=False)
    with pytest.raises(ValueError, match="IMAP_HOST"):
        load_imap_config()


def test_load_analysis_config_from_env(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-xxx")
    monkeypatch.setenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    cfg = load_analysis_config()
    assert cfg == AnalysisConfig(
        openrouter_api_key="sk-or-xxx",
        openrouter_model="openai/gpt-4o-mini",
    )


def test_load_analysis_config_missing_var(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        load_analysis_config()


def test_load_ets_config_reads_env(monkeypatch):
    from therapy import config
    monkeypatch.setenv("ETS_CODE", "ZS75-CLYJ-M75F")
    monkeypatch.setenv("ETS_PLZ", "04103")
    monkeypatch.setenv("ETS_LEISTUNGEN", "G601,G381")
    monkeypatch.setenv("ETS_RADIUS", "10")
    cfg = config.load_ets_config()
    assert cfg.code == "ZS75-CLYJ-M75F"
    assert cfg.plz == "04103"
    assert cfg.leistungen == "G601,G381"
    assert cfg.radius == 10


def test_load_ets_config_defaults_radius_to_5(monkeypatch):
    from therapy import config
    monkeypatch.setenv("ETS_CODE", "X")
    monkeypatch.setenv("ETS_PLZ", "04103")
    monkeypatch.setenv("ETS_LEISTUNGEN", "G601")
    monkeypatch.delenv("ETS_RADIUS", raising=False)
    assert config.load_ets_config().radius == 5


def test_load_ets_config_missing_code_raises(monkeypatch):
    from therapy import config
    monkeypatch.delenv("ETS_CODE", raising=False)
    monkeypatch.setenv("ETS_PLZ", "04103")
    monkeypatch.setenv("ETS_LEISTUNGEN", "G601")
    import pytest
    with pytest.raises(ValueError, match="ETS_CODE"):
        config.load_ets_config()


def test_load_telegram_config_reads_env(monkeypatch):
    from therapy import config
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "999")
    cfg = config.load_telegram_config()
    assert cfg.bot_token == "123:abc"
    assert cfg.chat_id == "999"


def test_load_patient_config_reads_all_fields(monkeypatch):
    from therapy.config import load_patient_config
    for k, v in {
        "PATIENT_FIRST_NAME": "Max", "PATIENT_LAST_NAME": "Muster",
        "PATIENT_BIRTHDATE": "01.01.1990", "PATIENT_INSURANCE": "TK",
        "PATIENT_INSURANCE_NUMBER": "A123456789", "PATIENT_PHONE": "0341 123",
        "PATIENT_EMAIL": "max@example.de", "PATIENT_STREET": "Hauptstr. 1",
        "PATIENT_PLZ": "04103", "PATIENT_CITY": "Leipzig",
    }.items():
        monkeypatch.setenv(k, v)
    cfg = load_patient_config()
    assert cfg.first_name == "Max"
    assert cfg.insurance_number == "A123456789"
    assert cfg.city == "Leipzig"


def test_load_patient_config_missing_var_raises(monkeypatch):
    from therapy.config import load_patient_config
    for k in ("PATIENT_FIRST_NAME", "PATIENT_LAST_NAME", "PATIENT_BIRTHDATE",
              "PATIENT_INSURANCE", "PATIENT_INSURANCE_NUMBER", "PATIENT_PHONE",
              "PATIENT_EMAIL", "PATIENT_STREET", "PATIENT_PLZ", "PATIENT_CITY"):
        monkeypatch.delenv(k, raising=False)
    import pytest
    with pytest.raises(ValueError, match="PATIENT_FIRST_NAME"):
        load_patient_config()
