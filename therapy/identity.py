from __future__ import annotations

import hashlib
from collections.abc import Mapping
from typing import Any

# Identity fields, in order. Name + address is the only signal stable across
# sources (116117 ids and KVS row indices are both positional/unstable).
# `titel` is deliberately EXCLUDED: it is a credential, not identity, and is
# formatted inconsistently across sources (116117 "Dr." vs KVS "Dr. rer. med."),
# which would otherwise leave the same therapist unmerged across sources. An
# identical name + exact street/number/plz/city already pins a single person.
_FIELDS = ("name", "vorname", "plz", "strasse", "hausnummer", "ort")


def normalize_identity_fields(rec: Mapping[str, Any]) -> tuple[str, ...]:
    """Normalized identity tuple: each field lower-cased and stripped."""
    return tuple(str(rec.get(f, "") or "").strip().lower() for f in _FIELDS)


def provider_uid(rec: Mapping[str, Any]) -> str:
    """Stable 16-hex-char identity for a provider, from normalized name+address."""
    joined = "\x1f".join(normalize_identity_fields(rec))
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]
