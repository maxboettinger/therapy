from __future__ import annotations

import json
import sqlite3

from outreach.models import Provider

_CREATE_PROVIDERS = """
CREATE TABLE IF NOT EXISTS providers (
    praxis_id      INTEGER PRIMARY KEY,
    anrede         TEXT,
    titel          TEXT,
    vorname        TEXT,
    name           TEXT,
    namezusatz     TEXT,
    geschlecht     TEXT,
    email          TEXT,
    tel            TEXT,
    fax            TEXT,
    handy          TEXT,
    web            TEXT,
    strasse        TEXT,
    hausnummer     TEXT,
    plz            TEXT,
    ort            TEXT,
    lat            REAL,
    lon            REAL,
    distance_m     INTEGER,
    geoeffnet      TEXT,
    fachgebiete    TEXT,
    psy            TEXT,
    sprechzeiten   TEXT,
    raw_json       TEXT NOT NULL,
    first_seen_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_synced_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

# Keyed on the (lower-cased) email address — the only identifier stable across
# re-scrapes, since the 116117 `id`/praxis_id is positional and renumbers whenever the
# result set changes. This is what guarantees we never email an address twice. The
# praxis_id is kept only as informational context (it reflects the scrape at contact
# time and may later point at a different listing). Deliberately decoupled from
# `providers`: a 'sent' row survives even when that practice leaves the dataset.
_CREATE_CONTACT_LOG = """
CREATE TABLE IF NOT EXISTS contact_log (
    email        TEXT PRIMARY KEY,
    praxis_id    INTEGER,
    name         TEXT NOT NULL,
    status       TEXT NOT NULL,
    error_msg    TEXT,
    contacted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(_CREATE_PROVIDERS)
    conn.execute(_CREATE_CONTACT_LOG)
    conn.commit()
    return conn


def upsert_providers(conn: sqlite3.Connection, providers: list[Provider]) -> None:
    """Insert or refresh providers keyed by ``praxis_id``. Never deletes.

    On conflict the descriptive fields and ``last_seen_at``/``last_synced_at`` are
    refreshed while ``first_seen_at`` is preserved, so re-ingesting the same (or a newer)
    page updates rows in place and providers absent from a later sync simply remain.
    """
    conn.executemany(
        """
        INSERT INTO providers (
            praxis_id, anrede, titel, vorname, name, namezusatz, geschlecht,
            email, tel, fax, handy, web, strasse, hausnummer, plz, ort,
            lat, lon, distance_m, geoeffnet, fachgebiete, psy, sprechzeiten,
            raw_json, last_seen_at, last_synced_at
        ) VALUES (
            :praxis_id, :anrede, :titel, :vorname, :name, :namezusatz, :geschlecht,
            :email, :tel, :fax, :handy, :web, :strasse, :hausnummer, :plz, :ort,
            :lat, :lon, :distance_m, :geoeffnet, :fachgebiete, :psy, :sprechzeiten,
            :raw_json, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
        ON CONFLICT(praxis_id) DO UPDATE SET
            anrede=excluded.anrede, titel=excluded.titel, vorname=excluded.vorname,
            name=excluded.name, namezusatz=excluded.namezusatz,
            geschlecht=excluded.geschlecht, email=excluded.email, tel=excluded.tel,
            fax=excluded.fax, handy=excluded.handy, web=excluded.web,
            strasse=excluded.strasse, hausnummer=excluded.hausnummer, plz=excluded.plz,
            ort=excluded.ort, lat=excluded.lat, lon=excluded.lon,
            distance_m=excluded.distance_m, geoeffnet=excluded.geoeffnet,
            fachgebiete=excluded.fachgebiete, psy=excluded.psy,
            sprechzeiten=excluded.sprechzeiten, raw_json=excluded.raw_json,
            last_seen_at=CURRENT_TIMESTAMP, last_synced_at=CURRENT_TIMESTAMP
        """,
        [_provider_params(p) for p in providers],
    )
    conn.commit()


def _provider_params(p: Provider) -> dict:
    return {
        "praxis_id": p.praxis_id,
        "anrede": p.anrede,
        "titel": p.titel,
        "vorname": p.vorname,
        "name": p.name,
        "namezusatz": p.namezusatz,
        "geschlecht": p.geschlecht,
        "email": p.email,
        "tel": p.tel,
        "fax": p.fax,
        "handy": p.handy,
        "web": p.web,
        "strasse": p.strasse,
        "hausnummer": p.hausnummer,
        "plz": p.plz,
        "ort": p.ort,
        "lat": p.lat,
        "lon": p.lon,
        "distance_m": p.distance_m,
        "geoeffnet": p.geoeffnet,
        "fachgebiete": json.dumps(p.fachgebiete, ensure_ascii=False),
        "psy": json.dumps(p.psy, ensure_ascii=False),
        "sprechzeiten": json.dumps(p.sprechzeiten, ensure_ascii=False),
        "raw_json": json.dumps(p.raw, ensure_ascii=False),
    }


def select_emailable(providers: list[Provider]) -> list[Provider]:
    """Filter a provider list to those eligible for outreach: non-empty email, one per inbox.

    Several listings can share a single practice inbox (a Gemeinschaftspraxis / MVZ), so they
    are deduplicated case-insensitively by email, keeping the lowest ``praxis_id`` as the
    deterministic representative. Sorted by ``praxis_id`` ascending so the praxis_id-keyed
    contact log stays idempotent across resumed runs. Pure function — usable on freshly
    ingested providers (dry-run, no DB) and on rows read back from the database alike.
    """
    seen: set[str] = set()
    unique: list[Provider] = []
    for p in sorted(providers, key=lambda p: p.praxis_id):
        if not p.is_emailable:
            continue
        key = p.email.strip().lower()
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def emailable_providers(conn: sqlite3.Connection) -> list[Provider]:
    """``select_emailable`` applied to every provider stored in the database."""
    rows = conn.execute("SELECT raw_json FROM providers ORDER BY praxis_id").fetchall()
    return select_emailable([Provider.from_json(json.loads(r["raw_json"])) for r in rows])


def normalize_email(email: str) -> str:
    """Canonical contact-log key: trimmed and lower-cased, matching the inbox dedup."""
    return email.strip().lower()


def is_sent(conn: sqlite3.Connection, email: str) -> tuple[bool, str | None]:
    row = conn.execute(
        "SELECT contacted_at FROM contact_log WHERE email=? AND status='sent'",
        (normalize_email(email),),
    ).fetchone()
    if row:
        return True, row["contacted_at"]
    return False, None


def record(
    conn: sqlite3.Connection,
    email: str,
    name: str,
    praxis_id: int,
    status: str,
    error_msg: str | None = None,
) -> None:
    conn.execute(
        """INSERT OR REPLACE INTO contact_log
           (email, praxis_id, name, status, error_msg, contacted_at)
           VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)""",
        (normalize_email(email), praxis_id, name, status, error_msg),
    )
    conn.commit()
