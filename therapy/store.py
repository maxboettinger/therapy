from __future__ import annotations

import datetime as dt
import json
import logging
import sqlite3
from collections import Counter
from dataclasses import dataclass

from therapy.availability import Slot, slots_from_provider
from therapy.identity import provider_uid as _provider_uid
from therapy.models import Provider

logger = logging.getLogger(__name__)

_CREATE_PROVIDERS = """
CREATE TABLE IF NOT EXISTS providers (
    provider_uid   TEXT PRIMARY KEY,
    praxis_id      INTEGER,
    source         TEXT NOT NULL DEFAULT '116117',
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
    sources_json   TEXT NOT NULL DEFAULT '{}',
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

_CREATE_AVAILABILITY = """
CREATE TABLE IF NOT EXISTS availability (
    id           INTEGER PRIMARY KEY,
    provider_uid TEXT NOT NULL,
    kind         TEXT NOT NULL,
    weekday      INTEGER,
    start        TEXT,
    end          TEXT,
    source       TEXT NOT NULL,
    note         TEXT,
    UNIQUE(provider_uid, kind, weekday, start, end, source)
);
"""
_CREATE_AVAILABILITY_INDEX = (
    "CREATE INDEX IF NOT EXISTS idx_availability_lookup ON availability(kind, weekday)"
)

PHONE_OUTCOMES: tuple[str, ...] = (
    "no_answer", "voicemail_left", "reached_appointment", "reached_waitlist",
    "reached_full", "reached_declined", "reached_callback",
)

_CREATE_CONTACT_ATTEMPTS = """
CREATE TABLE IF NOT EXISTS contact_attempts (
    id           INTEGER PRIMARY KEY,
    provider_uid TEXT NOT NULL,
    channel      TEXT NOT NULL DEFAULT 'phone',
    outcome      TEXT NOT NULL,
    note         TEXT,
    attempted_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
_CREATE_CONTACT_ATTEMPTS_INDEX = (
    "CREATE INDEX IF NOT EXISTS idx_contact_attempts_provider "
    "ON contact_attempts(provider_uid)"
)

_CREATE_ETS_SLOTS = """
CREATE TABLE IF NOT EXISTS ets_slots (
    slot_uid      TEXT PRIMARY KEY,
    praxis_name   TEXT,
    bsnr          TEXT,
    slot_datetime TEXT,
    termin_typ    TEXT,
    raw_json      TEXT NOT NULL,
    first_seen_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    gone_at       DATETIME,
    notified_at   DATETIME
);
"""

_CREATE_ETS_BOOKINGS = """
CREATE TABLE IF NOT EXISTS ets_bookings (
    slot_uid        TEXT PRIMARY KEY,
    praxis_name     TEXT,
    slot_datetime   TEXT,
    detail          TEXT,
    screenshot_path TEXT,
    raw_json        TEXT,
    booked_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""


@dataclass(frozen=True)
class UpsertStats:
    """Outcome of an ``upsert_providers`` call, for a human-readable import summary."""
    total: int                 # providers processed (new + updated + unchanged)
    new: int                   # provider_uid not previously in the DB
    updated: int               # existed, but merged content differs from stored
    unchanged: int             # existed, merged content identical to stored
    by_source: dict[str, int]  # incoming composition, e.g. {"116117": 218}
    emailable_before: int      # distinct emailable inboxes in the DB before the upsert
    emailable_after: int       # distinct emailable inboxes in the DB after the upsert


def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    _migrate_providers_to_uid(conn)
    conn.execute(_CREATE_PROVIDERS)
    conn.execute(_CREATE_CONTACT_LOG)
    conn.execute(_CREATE_RESPONSES)
    had_availability = "availability" in {
        r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    conn.execute(_CREATE_AVAILABILITY)
    conn.execute(_CREATE_AVAILABILITY_INDEX)
    _add_column_if_missing(conn, "contact_log", "sent_message_id", "sent_message_id TEXT")
    _add_column_if_missing(
        conn, "contact_log", "response_status",
        "response_status TEXT NOT NULL DEFAULT 'unchecked'",
    )
    _add_column_if_missing(conn, "contact_log", "provider_uid", "provider_uid TEXT")
    _add_column_if_missing(conn, "responses", "provider_uid", "provider_uid TEXT")
    _backfill_contact_uids(conn)
    conn.execute(_CREATE_CONTACT_ATTEMPTS)
    conn.execute(_CREATE_CONTACT_ATTEMPTS_INDEX)
    conn.execute(_CREATE_ETS_SLOTS)
    conn.execute(_CREATE_ETS_BOOKINGS)
    conn.commit()
    if not had_availability and conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] > 0:
        _backfill_availability(conn)
    return conn


def _migrate_providers_to_uid(conn: sqlite3.Connection) -> None:
    """Rebuild a legacy praxis_id-keyed providers table into the provider_uid schema.

    No-op when the table is absent (fresh DB) or already migrated (provider_uid present).
    Each old row keeps its data; its uid is computed from name+address and its source is
    '116117' (the only legacy source). Table-rebuild pattern (SQLite can't alter a PK).
    """
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "providers" not in tables:
        return
    cols = {r[1] for r in conn.execute("PRAGMA table_info(providers)")}
    if "provider_uid" in cols:
        return

    old = conn.execute("SELECT * FROM providers").fetchall()

    # Take sole control of the transaction so the whole rename+create+copy+drop is atomic.
    # With the default ``isolation_level=""`` sqlite3 issues an implicit COMMIT before each
    # DDL statement, which would break atomicity. Setting ``isolation_level = None`` disables
    # that implicit management so our explicit BEGIN/COMMIT/ROLLBACK is authoritative. (This
    # is the 3.11-compatible equivalent of ``conn.autocommit``, which only exists on 3.12+.)
    old_isolation = conn.isolation_level
    conn.isolation_level = None
    try:
        conn.execute("BEGIN")
        conn.execute("ALTER TABLE providers RENAME TO providers_legacy")
        conn.execute(_CREATE_PROVIDERS)
        for r in old:
            rec = {
                "name": r["name"], "vorname": r["vorname"], "titel": r["titel"],
                "plz": r["plz"], "strasse": r["strasse"], "hausnummer": r["hausnummer"],
                "ort": r["ort"],
            }
            uid = _provider_uid(rec)
            raw = r["raw_json"]
            conn.execute(
                """INSERT OR IGNORE INTO providers (
                    provider_uid, praxis_id, source, anrede, titel, vorname, name, namezusatz,
                    geschlecht, email, tel, fax, handy, web, strasse, hausnummer, plz, ort,
                    lat, lon, distance_m, geoeffnet, fachgebiete, psy, sprechzeiten,
                    sources_json, raw_json, first_seen_at, last_seen_at, last_synced_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    uid, r["praxis_id"], "116117", r["anrede"], r["titel"], r["vorname"],
                    r["name"], r["namezusatz"], r["geschlecht"], r["email"], r["tel"],
                    r["fax"], r["handy"], r["web"], r["strasse"], r["hausnummer"], r["plz"],
                    r["ort"], r["lat"], r["lon"], r["distance_m"], r["geoeffnet"],
                    r["fachgebiete"], r["psy"], r["sprechzeiten"],
                    json.dumps({"116117": json.loads(raw)}, ensure_ascii=False), raw,
                    r["first_seen_at"], r["last_seen_at"], r["last_synced_at"],
                ),
            )
        new_count = conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0]
        if new_count < len(old):
            logger.warning(
                "provider_uid migration: %d legacy rows collapsed to %d unique uids "
                "(%d duplicate(s) silently dropped by INSERT OR IGNORE).",
                len(old), new_count, len(old) - new_count,
            )
        conn.execute("DROP TABLE providers_legacy")
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.isolation_level = old_isolation


def _backfill_contact_uids(conn: sqlite3.Connection) -> None:
    """Link existing contact_log/responses rows to providers by email (best-effort)."""
    conn.execute(
        """UPDATE contact_log SET provider_uid = (
               SELECT p.provider_uid FROM providers p
               WHERE LOWER(p.email) = contact_log.email)
           WHERE provider_uid IS NULL"""
    )
    conn.execute(
        """UPDATE responses SET provider_uid = (
               SELECT p.provider_uid FROM providers p
               WHERE LOWER(p.email) = responses.contact_email)
           WHERE provider_uid IS NULL"""
    )


def _backfill_availability(conn: sqlite3.Connection) -> None:
    """Populate availability for providers already stored before this table existed."""
    rows = conn.execute("SELECT * FROM providers").fetchall()
    for row in rows:
        p = provider_from_row(row)
        for source, slots in slots_from_provider(p).items():
            replace_availability(conn, p.provider_uid, source, slots)


def _add_column_if_missing(conn: sqlite3.Connection, table: str, column: str, ddl: str) -> None:
    existing = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    if column not in existing:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {ddl}")


def _provider_params(p: Provider) -> dict:
    return {
        "provider_uid": p.provider_uid,
        "praxis_id": p.praxis_id,
        "source": p.source,
        "anrede": p.anrede, "titel": p.titel, "vorname": p.vorname, "name": p.name,
        "namezusatz": p.namezusatz, "geschlecht": p.geschlecht, "email": p.email,
        "tel": p.tel, "fax": p.fax, "handy": p.handy, "web": p.web,
        "strasse": p.strasse, "hausnummer": p.hausnummer, "plz": p.plz, "ort": p.ort,
        "lat": p.lat, "lon": p.lon, "distance_m": p.distance_m, "geoeffnet": p.geoeffnet,
        "fachgebiete": json.dumps(p.fachgebiete, ensure_ascii=False),
        "psy": json.dumps(p.psy, ensure_ascii=False),
        "sprechzeiten": json.dumps(p.sprechzeiten, ensure_ascii=False),
        "sources_json": json.dumps(p.sources, ensure_ascii=False),
        "raw_json": json.dumps(p.raw, ensure_ascii=False),
    }


def _classification_key(p: Provider) -> str:
    """Canonical, order-insensitive string for unchanged-vs-updated classification.

    Re-serializes every JSON-string field from ``_provider_params`` with
    ``sort_keys=True`` so that two Providers whose dict-valued fields have the same
    content but different key insertion order are correctly identified as unchanged.
    This is the only comparison-side change from Fix C; ``_provider_params`` itself
    and the INSERT…ON CONFLICT statement are left byte-identical.
    """
    params = _provider_params(p)
    canonical: dict = {}
    for k, v in params.items():
        if isinstance(v, str):
            try:
                parsed = json.loads(v)
                canonical[k] = json.dumps(parsed, sort_keys=True, ensure_ascii=False)
            except (json.JSONDecodeError, TypeError):
                canonical[k] = v
        else:
            canonical[k] = v
    return json.dumps(canonical, sort_keys=True, ensure_ascii=False)


def upsert_providers(conn: sqlite3.Connection, providers: list[Provider]) -> UpsertStats:
    """Insert or refresh providers keyed by ``provider_uid``. Never deletes.

    For each incoming provider, any existing DB row is fetched, reconstructed as a
    ``Provider``, and merged with the incoming record using the same ``merge_providers``
    logic used during in-memory ingest.  The result is written back, so sources accumulate
    whether files are ingested together or in separate ``ingest`` invocations.
    ``first_seen_at`` is always preserved; ``last_seen_at``/``last_synced_at`` refresh.

    After committing, availability slots are derived from each merged provider and written
    via ``replace_availability`` so the ``availability`` table always reflects stored data.

    Implementation note: ``merge_providers`` is imported locally to prevent a potential
    import cycle (``ingest`` currently only imports ``models``, so no cycle exists today,
    but keeping the import function-level makes the boundary explicit).
    """
    from therapy.ingest import merge_providers  # local import — avoids future cycle risk

    emailable_before = len(emailable_providers(conn))
    new = updated = unchanged = 0
    merged_list: list[Provider] = []
    for incoming in providers:
        existing_row = conn.execute(
            "SELECT * FROM providers WHERE provider_uid=?", (incoming.provider_uid,)
        ).fetchone()
        if existing_row is not None:
            existing = provider_from_row(existing_row)
            # incoming first: for same-source re-scrapes the fresher incoming data wins (and
            # _merge_pair still picks 116117 as base by source name for cross-source merges).
            # This ordering also drives the unchanged-vs-updated classification just below.
            merged = merge_providers([incoming, existing])[0]
            if _classification_key(merged) == _classification_key(existing):
                unchanged += 1
            else:
                updated += 1
        else:
            merged = incoming
            new += 1

        params = _provider_params(merged)
        conn.execute(
            """
            INSERT INTO providers (
                provider_uid, praxis_id, source, anrede, titel, vorname, name, namezusatz,
                geschlecht, email, tel, fax, handy, web, strasse, hausnummer, plz, ort,
                lat, lon, distance_m, geoeffnet, fachgebiete, psy, sprechzeiten,
                sources_json, raw_json, last_seen_at, last_synced_at
            ) VALUES (
                :provider_uid, :praxis_id, :source, :anrede, :titel, :vorname, :name,
                :namezusatz, :geschlecht, :email, :tel, :fax, :handy, :web, :strasse,
                :hausnummer, :plz, :ort, :lat, :lon, :distance_m, :geoeffnet, :fachgebiete,
                :psy, :sprechzeiten, :sources_json, :raw_json, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
            )
            ON CONFLICT(provider_uid) DO UPDATE SET
                praxis_id=COALESCE(excluded.praxis_id, providers.praxis_id),
                source=excluded.source,
                anrede=excluded.anrede, titel=excluded.titel, vorname=excluded.vorname,
                name=excluded.name, namezusatz=excluded.namezusatz,
                geschlecht=excluded.geschlecht,
                email=excluded.email, tel=excluded.tel,
                fax=excluded.fax, handy=excluded.handy, web=excluded.web,
                strasse=excluded.strasse, hausnummer=excluded.hausnummer, plz=excluded.plz,
                ort=excluded.ort,
                lat=COALESCE(excluded.lat, providers.lat),
                lon=COALESCE(excluded.lon, providers.lon),
                distance_m=COALESCE(excluded.distance_m, providers.distance_m),
                geoeffnet=excluded.geoeffnet, fachgebiete=excluded.fachgebiete,
                psy=excluded.psy, sprechzeiten=excluded.sprechzeiten,
                sources_json=excluded.sources_json, raw_json=excluded.raw_json,
                last_seen_at=CURRENT_TIMESTAMP, last_synced_at=CURRENT_TIMESTAMP
            """,
            params,
        )
        merged_list.append(merged)
    conn.commit()

    for p in merged_list:
        for source, slots in slots_from_provider(p).items():
            replace_availability(conn, p.provider_uid, source, slots)

    emailable_after = len(emailable_providers(conn))
    return UpsertStats(
        total=len(providers), new=new, updated=updated, unchanged=unchanged,
        by_source=dict(Counter(p.source for p in providers)),
        emailable_before=emailable_before, emailable_after=emailable_after,
    )


def provider_from_row(row: sqlite3.Row) -> Provider:
    """Reconstruct a Provider from a catalogue row (no source-shape re-parsing)."""
    return Provider(
        praxis_id=row["praxis_id"],
        anrede=row["anrede"] or "", titel=row["titel"] or "",
        vorname=row["vorname"] or "", name=row["name"] or "",
        namezusatz=row["namezusatz"] or "", geschlecht=row["geschlecht"] or "",
        email=row["email"] or "", tel=row["tel"] or "", fax=row["fax"] or "",
        handy=row["handy"] or "", web=row["web"] or "",
        strasse=row["strasse"] or "", hausnummer=row["hausnummer"] or "",
        plz=row["plz"] or "", ort=row["ort"] or "",
        lat=row["lat"], lon=row["lon"], distance_m=row["distance_m"],
        geoeffnet=row["geoeffnet"] or "",
        fachgebiete=json.loads(row["fachgebiete"] or "[]"),
        psy=json.loads(row["psy"] or "[]"),
        sprechzeiten=json.loads(row["sprechzeiten"] or "[]"),
        raw=json.loads(row["raw_json"]),
        source=row["source"] or "116117",
        sources=json.loads(row["sources_json"] or "{}"),
    )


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
    for p in sorted(providers, key=lambda p: (p.praxis_id is None, p.praxis_id or 0)):
        if not p.is_emailable:
            continue
        key = p.email.strip().lower()
        if key not in seen:
            seen.add(key)
            unique.append(p)
    return unique


def emailable_providers(conn: sqlite3.Connection) -> list[Provider]:
    """``select_emailable`` applied to every provider stored in the database."""
    rows = conn.execute(
        "SELECT * FROM providers ORDER BY praxis_id IS NULL, praxis_id"
    ).fetchall()
    return select_emailable([provider_from_row(r) for r in rows])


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
    praxis_id: int | None,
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


def log_call(
    conn: sqlite3.Connection, provider_uid: str, outcome: str, note: str | None = None
) -> None:
    """Append a phone call attempt for a provider (append-only event log)."""
    if outcome not in PHONE_OUTCOMES:
        raise ValueError(f"unknown phone outcome: {outcome!r}")
    conn.execute(
        "INSERT INTO contact_attempts (provider_uid, channel, outcome, note) "
        "VALUES (?, 'phone', ?, ?)",
        (provider_uid, outcome, note),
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
    rows = conn.execute(
        "SELECT * FROM providers ORDER BY praxis_id IS NULL, praxis_id"
    ).fetchall()
    providers = [provider_from_row(r) for r in rows]
    if emailable_only:
        providers = select_emailable(providers)
    if search:
        needle = search.lower()
        providers = [
            p for p in providers
            if needle in p.name.lower() or needle in p.vorname.lower()
            or needle in p.ort.lower()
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


def analyzed_responses(
    conn: sqlite3.Connection, limit: int | None = None
) -> list[sqlite3.Row]:
    sql = "SELECT * FROM responses WHERE analyzed_at IS NOT NULL ORDER BY received_at ASC, id ASC"
    params: list[object] = []
    if limit is not None:
        sql += " LIMIT ?"
        params.append(limit)
    return conn.execute(sql, params).fetchall()


def provider_uid_for_response(conn: sqlite3.Connection, row: sqlite3.Row) -> str | None:
    uid = row["provider_uid"] if "provider_uid" in row.keys() else None
    if uid:
        return uid
    r = conn.execute(
        "SELECT provider_uid FROM providers WHERE LOWER(email)=?",
        (normalize_email(row["contact_email"]),),
    ).fetchone()
    return r["provider_uid"] if r else None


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


def count_providers_by_source(conn: sqlite3.Connection) -> dict[str, int]:
    """Count providers per ``source`` value (e.g. {'116117': 300, 'kvs': 16, '116117,kvs': 5})."""
    rows = conn.execute("SELECT source, COUNT(*) FROM providers GROUP BY source").fetchall()
    return {r[0]: r[1] for r in rows}


def replace_availability(
    conn: sqlite3.Connection, provider_uid: str, source: str, slots: list[Slot]
) -> None:
    """Replace a provider's availability for one source (delete-then-insert; idempotent)."""
    conn.execute(
        "DELETE FROM availability WHERE provider_uid=? AND source=?", (provider_uid, source)
    )
    conn.executemany(
        """INSERT OR IGNORE INTO availability
           (provider_uid, kind, weekday, start, end, source, note)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        [(provider_uid, s.kind, s.weekday, s.start, s.end, source, s.note) for s in slots],
    )
    conn.commit()


def count_availability(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM availability").fetchone()[0]


_LATEST_ATTEMPT_CTE = """
WITH latest AS (
    SELECT provider_uid, outcome, attempted_at,
           ROW_NUMBER() OVER (
               PARTITION BY provider_uid ORDER BY attempted_at DESC, id DESC
           ) AS rn
    FROM contact_attempts WHERE channel='phone'
)
"""


def recent_attempts(
    conn: sqlite3.Connection, limit: int = 20, outcome: str | None = None
) -> list[sqlite3.Row]:
    sql = (
        "SELECT a.id, a.provider_uid, a.outcome, a.note, a.attempted_at, "
        "p.name, p.vorname, p.tel "
        "FROM contact_attempts a LEFT JOIN providers p ON p.provider_uid=a.provider_uid "
        "WHERE a.channel='phone'"
    )
    params: list[object] = []
    if outcome is not None:
        sql += " AND a.outcome=?"
        params.append(outcome)
    sql += " ORDER BY a.attempted_at DESC, a.id DESC LIMIT ?"
    params.append(limit)
    return conn.execute(sql, params).fetchall()


def call_list_rows(
    conn: sqlite3.Connection, uncontacted_only: bool = False
) -> list[sqlite3.Row]:
    sql = _LATEST_ATTEMPT_CTE + """
        SELECT p.provider_uid, p.name, p.vorname, p.titel, p.tel, p.plz, p.ort,
               l.outcome AS last_outcome, l.attempted_at AS last_at
        FROM providers p
        LEFT JOIN latest l ON l.provider_uid = p.provider_uid AND l.rn = 1
        WHERE p.tel IS NOT NULL AND p.tel <> ''
    """
    if uncontacted_only:
        sql += " AND l.outcome IS NULL"
    sql += " ORDER BY (l.outcome IS NOT NULL), p.name"
    return conn.execute(sql).fetchall()


def phone_outcome_counts(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute(
        _LATEST_ATTEMPT_CTE
        + "SELECT outcome, COUNT(*) FROM latest WHERE rn=1 GROUP BY outcome"
    ).fetchall()
    return {r[0]: r[1] for r in rows}


def count_providers_with_phone(conn: sqlite3.Connection) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM providers WHERE tel IS NOT NULL AND tel <> ''"
    ).fetchone()[0]


def count_uncontacted_phone(conn: sqlite3.Connection) -> int:
    return conn.execute(
        "SELECT COUNT(*) FROM providers p WHERE p.tel IS NOT NULL AND p.tel <> '' "
        "AND NOT EXISTS (SELECT 1 FROM contact_attempts a "
        "WHERE a.provider_uid = p.provider_uid AND a.channel = 'phone')"
    ).fetchone()[0]


def callable_targets(conn: sqlite3.Connection, term: str) -> list[Provider]:
    """All providers whose name/vorname/ort/tel contains ``term`` (case-insensitive)."""
    needle = f"%{term.lower()}%"
    rows = conn.execute(
        "SELECT * FROM providers WHERE "
        "LOWER(name) LIKE ? OR LOWER(vorname) LIKE ? OR LOWER(ort) LIKE ? "
        "OR LOWER(IFNULL(tel,'')) LIKE ? "
        "ORDER BY name, vorname",
        (needle, needle, needle, needle),
    ).fetchall()
    return [provider_from_row(r) for r in rows]


def callable_providers(
    conn: sqlite3.Connection, weekday: int, time_hhmm: str
) -> list[sqlite3.Row]:
    """Providers with a telephone window covering (weekday, time). Deduped, earliest first.

    When multiple overlapping telephone slots exist for the same provider, the one with the
    earliest ``start`` is chosen deterministically via ``ROW_NUMBER()`` — the old ``GROUP BY``
    left non-aggregated slot columns undefined (SQLite picks an arbitrary row).
    """
    return conn.execute(
        """WITH ranked AS (
               SELECT *, ROW_NUMBER() OVER (
                   PARTITION BY provider_uid ORDER BY start, end
               ) AS rn
               FROM availability
               WHERE kind = 'telephone' AND weekday = ? AND start <= ? AND end >= ?
           )
           SELECT p.provider_uid, p.name, p.vorname, p.titel, p.anrede, p.tel,
                  p.plz, p.ort, r.start, r.end, r.source, r.note
           FROM ranked r JOIN providers p ON p.provider_uid = r.provider_uid
           WHERE r.rn = 1
           ORDER BY r.start, p.name""",
        (weekday, time_hhmm, time_hhmm),
    ).fetchall()


def upsert_ets_slot(
    conn: sqlite3.Connection,
    *,
    slot_uid: str,
    praxis_name: str,
    bsnr: str | None,
    slot_datetime: str | None,
    termin_typ: str | None,
    raw_json: str,
) -> bool:
    """Insert a slot or refresh an existing one. Returns True iff it is a NEW opening
    (never seen before, or previously marked gone and now reappearing)."""
    row = conn.execute(
        "SELECT gone_at FROM ets_slots WHERE slot_uid = ?", (slot_uid,)
    ).fetchone()
    if row is None:
        conn.execute(
            """INSERT INTO ets_slots
                   (slot_uid, praxis_name, bsnr, slot_datetime, termin_typ, raw_json)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (slot_uid, praxis_name, bsnr, slot_datetime, termin_typ, raw_json),
        )
        conn.commit()
        return True
    is_reappearance = row["gone_at"] is not None
    conn.execute(
        """UPDATE ets_slots
              SET last_seen_at = CURRENT_TIMESTAMP,
                  gone_at = NULL,
                  praxis_name = ?, bsnr = ?, slot_datetime = ?, termin_typ = ?, raw_json = ?
            WHERE slot_uid = ?""",
        (praxis_name, bsnr, slot_datetime, termin_typ, raw_json, slot_uid),
    )
    if is_reappearance:
        # Reappearing slot must be alerted again: reset notified_at.
        conn.execute("UPDATE ets_slots SET notified_at = NULL WHERE slot_uid = ?", (slot_uid,))
    conn.commit()
    return is_reappearance


def mark_ets_slots_gone(conn: sqlite3.Connection, open_uids: set[str]) -> int:
    """Flip every currently-open slot not in open_uids to gone. Returns rows flipped."""
    open_rows = conn.execute(
        "SELECT slot_uid FROM ets_slots WHERE gone_at IS NULL"
    ).fetchall()
    stale = [r["slot_uid"] for r in open_rows if r["slot_uid"] not in open_uids]
    for uid in stale:
        conn.execute(
            "UPDATE ets_slots SET gone_at = CURRENT_TIMESTAMP WHERE slot_uid = ?", (uid,)
        )
    conn.commit()
    return len(stale)


def mark_ets_slot_notified(conn: sqlite3.Connection, slot_uid: str) -> None:
    conn.execute(
        "UPDATE ets_slots SET notified_at = CURRENT_TIMESTAMP WHERE slot_uid = ?", (slot_uid,)
    )
    conn.commit()


def select_open_ets_slots(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM ets_slots WHERE gone_at IS NULL ORDER BY slot_datetime"
    ).fetchall()


def select_unnotified_open_ets_slots(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Currently-open slots that have not yet been successfully notified."""
    return conn.execute(
        "SELECT * FROM ets_slots WHERE gone_at IS NULL AND notified_at IS NULL "
        "ORDER BY slot_datetime"
    ).fetchall()


def record_ets_booking(
    conn: sqlite3.Connection,
    *,
    slot_uid: str,
    praxis_name: str | None,
    slot_datetime: str | None,
    detail: str,
    screenshot_path: str | None,
    raw_json: str,
) -> None:
    """Record a completed booking. INSERT OR REPLACE so a re-run is idempotent."""
    conn.execute(
        """INSERT OR REPLACE INTO ets_bookings
               (slot_uid, praxis_name, slot_datetime, detail, screenshot_path, raw_json)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (slot_uid, praxis_name, slot_datetime, detail, screenshot_path, raw_json),
    )
    conn.commit()


def has_ets_booking(conn: sqlite3.Connection) -> bool:
    return conn.execute("SELECT 1 FROM ets_bookings LIMIT 1").fetchone() is not None


def is_already_booked(conn: sqlite3.Connection, status_text: str | None) -> bool:
    """True if the single-use code has already been spent.

    A local booking record is authoritative. The portal /status string is a
    secondary signal: only treat it as 'booked' when it is non-empty AND lacks the
    'noch keine Termine gebucht' phrase — an empty/unknown status must NOT block
    booking (that would be a false positive that disarms the booker permanently)."""
    if has_ets_booking(conn):
        return True
    s = (status_text or "").strip()
    if not s:
        return False
    return "noch keine Termine gebucht" not in s
