from __future__ import annotations

import datetime as dt
import email
import imaplib
import re
import ssl
from dataclasses import dataclass
from email.header import decode_header, make_header
from email.message import Message
from email.utils import getaddresses

from therapy.config import ImapConfig

# Seconds to wait on connect before giving up, so an unresponsive server never hangs a scan.
IMAP_TIMEOUT = 30.0

# Folders to skip: our own outgoing copies share the reply threading headers.
_SKIP_FLAGS = {"\\Sent", "\\Drafts"}
_SKIP_NAMES = {"sent", "drafts", "gesendet", "entwürfe", "entwuerfe"}

# RFC 3501 SEARCH dates are always English three-letter months, independent of the host
# locale. ``strftime("%b")`` would emit e.g. "Mär" under de_DE and make every search fail.
_RFC3501_MONTHS = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


def imap_date(day: dt.date) -> str:
    """Format a date as an RFC 3501 SEARCH date (``DD-Mon-YYYY``), locale-independent."""
    return f"{day.day:02d}-{_RFC3501_MONTHS[day.month - 1]}-{day.year}"

_INTERNALDATE_RE = re.compile(rb'INTERNALDATE "([^"]+)"')
_LIST_RE = re.compile(rb'\((?P<flags>[^)]*)\) "[^"]*" (?P<name>.+)$')


@dataclass(frozen=True)
class FetchedMessage:
    folder: str
    message_id: str | None
    in_reply_to: str | None
    references: list[str]
    from_addr: str
    subject: str
    internaldate: dt.datetime
    body_text: str


class ImapReader:
    """Read-only IMAP client. Opens folders with EXAMINE and fetches with BODY.PEEK[];
    issues no STORE/APPEND/COPY/MOVE/DELETE/EXPUNGE — mailbox mutation is impossible."""

    def __init__(self, config: ImapConfig, imap: imaplib.IMAP4 | None = None) -> None:
        self._config = config
        self._imap = imap

    def __enter__(self) -> ImapReader:
        if self._imap is None:
            # A verifying default context (cert chain + hostname) protects the IMAP login
            # credentials; imaplib's default context does not verify. Timeout guards against
            # a hung connect.
            self._imap = imaplib.IMAP4_SSL(
                self._config.imap_host,
                self._config.imap_port,
                ssl_context=ssl.create_default_context(),
                timeout=IMAP_TIMEOUT,
            )
        self._imap.login(self._config.imap_user, self._config.imap_password)
        return self

    def __exit__(self, *exc: object) -> None:
        try:
            self._imap.logout()
        except Exception:
            pass

    def folders(self) -> list[str]:
        typ, data = self._imap.list()
        if typ != "OK":
            return []
        names: list[str] = []
        for raw in data:
            if raw is None:
                continue
            match = _LIST_RE.match(raw if isinstance(raw, bytes) else bytes(raw))
            if not match:
                continue
            flags = {f.decode() for f in match.group("flags").split()}
            name = _unquote(match.group("name").decode(errors="replace"))
            if flags & _SKIP_FLAGS or name.lower() in _SKIP_NAMES:
                continue
            names.append(name)
        return names

    def search_since(self, folder: str, since: dt.date) -> list[FetchedMessage]:
        typ, _ = self._imap.select(folder, readonly=True)  # read-only SELECT -> EXAMINE on the wire
        if typ != "OK":
            return []
        typ, data = self._imap.search(None, "SINCE", imap_date(since))
        if typ != "OK" or not data or not data[0]:
            return []
        out: list[FetchedMessage] = []
        for num in data[0].split():
            typ, fetched = self._imap.fetch(num, "(INTERNALDATE BODY.PEEK[])")
            if typ != "OK":
                continue
            parsed = _parse_fetch(folder, fetched)
            if parsed is not None:
                out.append(parsed)
        return out


def _unquote(value: str) -> str:
    value = value.strip()
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value


def _parse_fetch(folder: str, fetched: list) -> FetchedMessage | None:
    raw_bytes: bytes | None = None
    meta: bytes = b""
    for part in fetched:
        if isinstance(part, tuple):
            meta = part[0] or b""
            raw_bytes = part[1]
            break
    if raw_bytes is None:
        return None
    msg = email.message_from_bytes(raw_bytes)
    idate = _parse_internaldate(meta)
    if idate is None:
        return None
    return FetchedMessage(
        folder=folder,
        message_id=_clean(msg.get("Message-ID")),
        in_reply_to=_clean(msg.get("In-Reply-To")),
        references=_split_refs(msg.get("References")),
        from_addr=_first_address(msg.get("From", "")),
        subject=_decode(msg.get("Subject", "")),
        internaldate=idate,
        body_text=_extract_text(msg),
    )


def _parse_internaldate(meta: bytes) -> dt.datetime | None:
    match = _INTERNALDATE_RE.search(meta)
    if not match:
        return None
    try:
        parsed = dt.datetime.strptime(match.group(1).decode(), "%d-%b-%Y %H:%M:%S %z")
    except ValueError:
        return None
    return parsed.astimezone(dt.timezone.utc)


def _clean(value: str | None) -> str | None:
    return value.strip() if value else None


def _split_refs(value: str | None) -> list[str]:
    if not value:
        return []
    return [tok for tok in value.split() if tok.startswith("<")]


def _decode(value: str) -> str:
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


def _first_address(value: str) -> str:
    addrs = getaddresses([value])
    return addrs[0][1].lower() if addrs else ""


def _extract_text(msg: Message) -> str:
    """Prefer text/plain; fall back to a crude HTML-to-text strip."""
    if msg.is_multipart():
        plain = _find_part(msg, "text/plain")
        if plain is not None:
            return plain
        html = _find_part(msg, "text/html")
        if html is not None:
            return _strip_html(html)
        return ""
    payload = _payload_text(msg)
    if msg.get_content_type() == "text/html":
        return _strip_html(payload)
    return payload


def _find_part(msg: Message, content_type: str) -> str | None:
    for part in msg.walk():
        if part.get_content_type() == content_type and not part.get_filename():
            return _payload_text(part)
    return None


def _payload_text(part: Message) -> str:
    payload = part.get_payload(decode=True)
    if payload is None:
        return ""
    charset = part.get_content_charset() or "utf-8"
    try:
        return payload.decode(charset, errors="replace")
    except LookupError:
        return payload.decode("utf-8", errors="replace")


def _strip_html(html: str) -> str:
    text = re.sub(r"(?is)<(script|style).*?>.*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()
