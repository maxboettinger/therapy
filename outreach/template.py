from __future__ import annotations

from pathlib import Path


def load_template(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def parse_salutation(full_name: str) -> str:
    """
    Parses a German provider name into a formal salutation.

    Expected format: [Frau|Herr] [Dr.] Firstname Lastname
    Returns e.g.: "Sehr geehrte Frau Dr. Neugebauer-Kokott,"
    """
    tokens = full_name.strip().split()

    if not tokens or tokens[0] not in ("Frau", "Herr"):
        raise ValueError(f"Cannot parse salutation from name: {full_name!r}")

    gender_token = tokens[0]
    adjective = "geehrte" if gender_token == "Frau" else "geehrter"

    has_title = len(tokens) > 1 and tokens[1] == "Dr."
    title = "Dr. " if has_title else ""

    last_name = tokens[-1]

    return f"Sehr {adjective} {gender_token} {title}{last_name},"


def render(template: str, full_name: str) -> str:
    salutation = parse_salutation(full_name)
    return template.replace("{anrede}", salutation)
