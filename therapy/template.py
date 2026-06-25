from __future__ import annotations

from pathlib import Path


def load_template(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def render(template: str, salutation: str) -> str:
    """Substitute the ``{anrede}`` placeholder with a ready-made salutation.

    The salutation is produced upstream from structured provider fields
    (``Provider.salutation``), so this stays a pure string substitution with no parsing.
    """
    return template.replace("{anrede}", salutation)
