from __future__ import annotations

import datetime as dt
import json
import sqlite3

from therapy.models import Provider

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
    email           TEXT PRIMARY KEY,
    praxis_id       INTEGER,
    name            TEXT NOT NULL,
    status          TEXT NOT NULL,
    error_msg       TEXT,
    sent_message_id TEXT,
    response_status TEXT NOT NULL DEFAULT 'unchecked',
    contacted_at    DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

_CREATE_RESPONSES = """
CREATE TABLE IF NOT EXISTS responses (
    id               INTEGER PRIMARY KEY,
    contact_email    TEXT NOT NULL,
    reply_message_id TEXT UNIQUE,
    folder           TEXT NOT NULL,
    from_addr        TEXT NOT NULL,
    subject          TEXT,
    received_at      TEXT NOT NULL,
    body_text        TEXT NOT NULL,
    matched_via      TEXT NOT NULL,
    checked_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    analyzed_at      DATETIME,
    model            TEXT,
    analysis_json    TEXT,
    outcome          TEXT,
    accepting_new_patients INTEGER,
    appointment_offered    INTEGER,
    contact_method   TEXT,
    phone_number     TEXT,
    phone_call_times TEXT,
    waitlist         INTEGER,
    waitlist_estimate TEXT,
    decline_reason   TEXT,
    requires_action  INTEGER,
    next_step        TEXT,
    language         TEXT,
    summary          TEXT,
    relevant_excerpt TEXT,
    confidence       TEXT
);
"""


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(_CREATE_PROVIDERS)
    conn.execute(_CREATE_CONTACT_LOG)
    conn.execute(_CREATE_RESPONSES)
    _add_column_if_missing(conn, "contact_log", "sent_message_id", "sent_message_id TEXT")
    _add_column_if_missing(
        conn, "contact_log", "response_status",
        "response_status TEXT NOT NULL DEFAULT 'unchecked'",
    )
    conn.commit()
    return conn


def _add_column_if_missing(conn: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
    existing = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {ddl}")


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
    sent_message_id: str | None = None,
) -> None:
    conn.execute(
        """INSERT INTO contact_log
           (email, praxis_id, name, status, error_msg, sent_message_id, contacted_at)
           VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
           ON CONFLICT(email) DO UPDATE SET
             praxis_id=excluded.praxis_id, name=excluded.name, status=excluded.status,
             error_msg=excluded.error_msg,
             sent_message_id=COALESCE(excluded.sent_message_id, contact_log.sent_message_id),
             contacted_at=CURRENT_TIMESTAMP""",
        (normalize_email(email), praxis_id, name, status, error_msg, sent_message_id),
    )
    conn.commit()


def count_providers(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0]


def count_contacts(conn: sqlite3.Connection, status: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM contact_log WHERE status=?", (status,)
    ).fetchone()[0]


def recent_contacts(
    conn: sqlite3.Connection, limit: int = 20, status: str | None = None
) -> list[sqlite3.Row]:
    """Most recently contacted rows, newest first, optionally filtered by status."""
    sql = "SELECT email, name, status, error_msg, contacted_at FROM contact_log"
    params: list[object] = []
    if status is not None:
        sql += " WHERE status=?"
        params.append(status)
    sql += " ORDER BY contacted_at DESC, email LIMIT ?"
    params.append(limit)
    return conn.execute(sql, params).fetchall()


def search_providers(
    conn: sqlite3.Connection,
    search: str | None = None,
    emailable_only: bool = True,
    limit: int | None = None,
) -> list[Provider]:
    """Providers in the catalogue, optionally substring-filtered and email-deduped.

    ``search`` matches case-insensitively against name/vorname/ort. ``emailable_only``
    reuses the shared-inbox dedup so the result mirrors what ``send`` would target.
    """
    rows = conn.execute("SELECT raw_json FROM providers ORDER BY praxis_id").fetchall()
    providers = [Provider.from_json(json.loads(r["raw_json"])) for r in rows]
    if emailable_only:
        providers = select_emailable(providers)
    if search:
        needle = search.lower()
        providers = [
            p for p in providers
            if needle in p.name.lower() or needle in p.vorname.lower() or needle in p.ort.lower()
        ]
    if limit is not None:
        providers = providers[:limit]
    return providers


def _parse_sqlite_utc(value: str) -> dt.datetime:
    """Parse a SQLite CURRENT_TIMESTAMP ('YYYY-MM-DD HH:MM:SS', UTC) as aware UTC."""
    return dt.datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc)


def sent_message_index(conn: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    rows = conn.execute(
        "SELECT * FROM contact_log WHERE sent_message_id IS NOT NULL"
    ).fetchall()
    return {r["sent_message_id"].strip().lower(): r for r in rows}


def contacted_index(conn: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    rows = conn.execute("SELECT * FROM contact_log").fetchall()
    return {r["email"]: r for r in rows}


def earliest_contacted_at(conn: sqlite3.Connection) -> dt.datetime | None:
    row = conn.execute("SELECT MIN(contacted_at) AS m FROM contact_log").fetchone()
    if row is None or row["m"] is None:
        return None
    return _parse_sqlite_utc(row["m"])


def record_response(
    conn: sqlite3.Connection,
    *,
    contact_email: str,
    reply_message_id: str | None,
    folder: str,
    from_addr: str,
    subject: str | None,
    received_at: dt.datetime,
    body_text: str,
    matched_via: str,
) -> bool:
    cur = conn.execute(
        """INSERT OR IGNORE INTO responses
           (contact_email, reply_message_id, folder, from_addr, subject,
            received_at, body_text, matched_via)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            normalize_email(contact_email), reply_message_id, folder, from_addr,
            subject, received_at.isoformat(), body_text, matched_via,
        ),
    )
    conn.commit()
    return cur.rowcount > 0


def recompute_response_statuses(conn: sqlite3.Connection) -> None:
    conn.execute(
        """UPDATE contact_log SET response_status = CASE
             WHEN EXISTS (SELECT 1 FROM responses r WHERE r.contact_email = contact_log.email)
             THEN 'response_found' ELSE 'none_found' END"""
    )
    conn.commit()


def mark_response_found(conn: sqlite3.Connection, email: str) -> None:
    conn.execute(
        "UPDATE contact_log SET response_status='response_found' WHERE email=?",
        (normalize_email(email),),
    )
    conn.commit()


def unanalyzed_responses(
    conn: sqlite3.Connection, limit: int | None = None
) -> list[sqlite3.Row]:
    sql = "SELECT * FROM responses WHERE analyzed_at IS NULL ORDER BY received_at ASC, id ASC"
    params: list[object] = []
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    return conn.execute(sql, params).fetchall()


def store_analysis(
    conn: sqlite3.Connection,
    response_id: int,
    *,
    model: str,
    analysis_json: str,
    outcome: str,
    accepting_new_patients: bool | None,
    appointment_offered: bool,
    contact_method: str | None,
    phone_number: str | None,
    phone_call_times: str | None,
    waitlist: bool,
    waitlist_estimate: str | None,
    decline_reason: str | None,
    requires_action: bool,
    next_step: str | None,
    language: str,
    summary: str,
    relevant_excerpt: str,
    confidence: str,
) -> None:
    conn.execute(
        """UPDATE responses SET
             analyzed_at=CURRENT_TIMESTAMP, model=?, analysis_json=?, outcome=?,
             accepting_new_patients=?, appointment_offered=?, contact_method=?,
             phone_number=?, phone_call_times=?, waitlist=?, waitlist_estimate=?,
             decline_reason=?, requires_action=?, next_step=?, language=?,
             summary=?, relevant_excerpt=?, confidence=?
           WHERE id=?""",
        (
            model, analysis_json, outcome,
            _as_int(accepting_new_patients), int(appointment_offered), contact_method,
            phone_number, phone_call_times, int(waitlist), waitlist_estimate,
            decline_reason, int(requires_action), next_step, language,
            summary, relevant_excerpt, confidence, response_id,
        ),
    )
    conn.commit()


def _as_int(value: bool | None) -> int | None:
    return None if value is None else int(value)


def search_responses(
    conn: sqlite3.Connection,
    *,
    outcome: str | None = None,
    search: str | None = None,
    unanalyzed: bool = False,
    limit: int | None = None,
) -> list[sqlite3.Row]:
    """Stored replies, newest first. ``search`` matches from_addr/subject/summary/outcome."""
    sql = "SELECT * FROM responses"
    clauses: list[str] = []
    params: list[object] = []
    if outcome is not None:
        clauses.append("outcome = ?")
        params.append(outcome)
    if unanalyzed:
        clauses.append("analyzed_at IS NULL")
    if search:
        needle = f"%{search.lower()}%"
        clauses.append(
            "(LOWER(from_addr) LIKE ? OR LOWER(IFNULL(subject,'')) LIKE ? "
            "OR LOWER(IFNULL(summary,'')) LIKE ? OR LOWER(IFNULL(outcome,'')) LIKE ?)"
        )
        params.extend([needle, needle, needle, needle])
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY received_at DESC, id DESC"
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    return conn.execute(sql, params).fetchall()


def count_response_status(conn: sqlite3.Connection, status: str) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM contact_log WHERE response_status=?", (status,)
    ).fetchone()[0]


def count_unanalyzed(conn: sqlite3.Connection) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM responses WHERE analyzed_at IS NULL"
    ).fetchone()[0]


def count_analyzed(conn: sqlite3.Connection) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM responses WHERE analyzed_at IS NOT NULL"
    ).fetchone()[0]


def count_outcomes(conn: sqlite3.Connection) -> dict[str, int]:
    """Map each analyzed ``outcome`` to its reply count (rows with a non-null outcome)."""
    rows = conn.execute(
        "SELECT outcome, COUNT(*) FROM responses "
        "WHERE outcome IS NOT NULL AND outcome <> '' GROUP BY outcome"
    ).fetchall()
    return {row[0]: row[1] for row in rows}
