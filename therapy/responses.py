from __future__ import annotations

import datetime as dt
import hashlib
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass

from therapy import store
from therapy.imap_reader import FetchedMessage, ImapReader


def _reply_key(msg: FetchedMessage) -> str:
    """Stable idempotency key for a reply. Uses the Message-ID when present; otherwise
    a deterministic synthetic id derived from sender, receive time, subject, and body so
    re-running CHECK never stores the same header-less reply twice."""
    if msg.message_id:
        return msg.message_id
    raw = "\x00".join([
        msg.from_addr,
        msg.internaldate.isoformat(),
        msg.subject or "",
        msg.body_text,
    ])
    digest = hashlib.sha1(raw.encode("utf-8", errors="replace")).hexdigest()
    return f"<synthetic-{digest}@therapy.local>"


@dataclass
class CheckResult:
    scanned: int = 0
    matched: int = 0
    new: int = 0
    skipped_before_send: int = 0


def match_message(
    msg: FetchedMessage,
    sent_index: dict[str, sqlite3.Row],
    contacted: dict[str, sqlite3.Row],
) -> tuple[sqlite3.Row, str] | None:
    """Match a fetched mail to a contacted provider: threading header first, sender second."""
    candidates = [msg.in_reply_to, *msg.references] if msg.in_reply_to else list(msg.references)
    for ref in candidates:
        if ref and ref.strip().lower() in sent_index:
            return sent_index[ref.strip().lower()], "header"
    sender = msg.from_addr.strip().lower()
    if sender in contacted:
        return contacted[sender], "address"
    return None


def check(
    conn: sqlite3.Connection,
    reader: ImapReader,
    *,
    limit: int | None = None,
    dry_run: bool = False,
    echo: Callable[..., None] = print,
) -> CheckResult:
    """Scan folders read-only, match replies, and (unless dry-run) store them.

    A non-capped, non-dry-run scan recomputes every contacted provider's response_status.
    A ``--limit`` run is a spot check: it only promotes matched providers to
    'response_found' and never downgrades others to 'none_found'.
    """
    result = CheckResult()
    sent_index = store.sent_message_index(conn)
    contacted = store.contacted_index(conn)
    earliest = store.earliest_contacted_at(conn)
    if earliest is None:
        echo("No contacted providers yet — nothing to check.")
        return result
    since = (earliest - dt.timedelta(days=1)).date()

    for folder in reader.folders():
        if limit is not None and result.scanned >= limit:
            break
        try:
            for msg in reader.search_since(folder, since):
                if limit is not None and result.scanned >= limit:
                    break
                result.scanned += 1
                matched = match_message(msg, sent_index, contacted)
                if matched is None:
                    continue
                contact_row, via = matched
                contacted_at = store._parse_sqlite_utc(contact_row["contacted_at"])
                if msg.internaldate <= contacted_at:
                    result.skipped_before_send += 1
                    continue
                result.matched += 1
                echo(f"  MATCH [{via}] {msg.folder}: {msg.from_addr} -> "
                     f"{contact_row['email']} ({msg.subject})")
                if dry_run:
                    continue
                inserted = store.record_response(
                    conn,
                    contact_email=contact_row["email"],
                    reply_message_id=_reply_key(msg),
                    folder=msg.folder,
                    from_addr=msg.from_addr,
                    subject=msg.subject,
                    received_at=msg.internaldate,
                    body_text=msg.body_text,
                    matched_via=via,
                )
                if inserted:
                    result.new += 1
                if limit is not None:
                    store.mark_response_found(conn, contact_row["email"])
        except Exception as e:
            echo(f"  WARN: skipped folder {folder}: {e}")
            continue

    if not dry_run and limit is None:
        store.recompute_response_statuses(conn)
    return result
