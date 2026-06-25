import os
import pytest
from outreach.config import Config, load_config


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
    monkeypatch.setenv("PROVIDERS_CSV", "data/providers.csv")
    monkeypatch.setenv("CONTACT_LOG_DB", "data/contact_log.db")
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
    assert cfg.providers_csv == "data/providers.csv"
    assert cfg.contact_log_db == "data/contact_log.db"
    assert cfg.email_template == "templates/outreach_email.txt"


def test_load_config_missing_required_var(monkeypatch):
    # Unset all env vars to simulate missing config
    for key in ["SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD",
                "FROM_NAME", "FROM_EMAIL", "EMAIL_SUBJECT",
                "DELAY_MIN_SECONDS", "DELAY_MAX_SECONDS",
                "PROVIDERS_CSV", "CONTACT_LOG_DB", "EMAIL_TEMPLATE"]:
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(ValueError, match="SMTP_HOST"):
        load_config()


def _full_env(monkeypatch, **overrides):
    env = {
        "SMTP_HOST": "mail.test.de", "SMTP_PORT": "587",
        "SMTP_USER": "user@test.de", "SMTP_PASSWORD": "secret",
        "FROM_NAME": "Test User", "FROM_EMAIL": "user@test.de",
        "EMAIL_SUBJECT": "Anfrage", "DELAY_MIN_SECONDS": "5",
        "DELAY_MAX_SECONDS": "10", "PROVIDERS_CSV": "data/providers.csv",
        "CONTACT_LOG_DB": "data/contact_log.db",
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
