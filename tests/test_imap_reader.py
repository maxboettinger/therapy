import datetime as dt
import locale as _locale
import ssl
from unittest.mock import MagicMock, patch

import pytest

from therapy.config import ImapConfig
from therapy.imap_reader import ImapReader, FetchedMessage, imap_date


@pytest.fixture
def config():
    return ImapConfig("imap.test.de", 993, "user@test.de", "secret")


RAW = (
    b"From: Praxis Mueller <praxis@mueller.de>\r\n"
    b"To: user@test.de\r\n"
    b"Subject: Re: Anfrage Therapieplatz\r\n"
    b"Message-ID: <reply-1@mueller.de>\r\n"
    b"In-Reply-To: <our-1@test.de>\r\n"
    b"References: <our-1@test.de>\r\n"
    b"Content-Type: text/plain; charset=utf-8\r\n"
    b"\r\n"
    b"Leider haben wir keinen freien Platz.\r\n"
)


class FakeIMAP:
    """Minimal read-only IMAP stub. Any mutation verb raises, encoding no-data-loss."""

    def __init__(self):
        self.examined = []

    def login(self, user, password):
        return ("OK", [b"LOGIN completed"])

    def list(self):
        return ("OK", [
            b'(\\HasNoChildren) "/" "INBOX"',
            b'(\\Junk \\HasNoChildren) "/" "Spam"',
            b'(\\Sent \\HasNoChildren) "/" "Sent"',
            b'(\\Drafts \\HasNoChildren) "/" "Drafts"',
        ])

    def select(self, folder, readonly=False):
        # imaplib.IMAP4 has no examine(); read-only access is select(..., readonly=True),
        # which sends EXAMINE on the wire. A writable SELECT would risk mutation.
        assert readonly, "must open folders read-only (readonly=True / EXAMINE)"
        self.examined.append(folder)
        return ("OK", [b"1"])

    def search(self, charset, *criteria):
        return ("OK", [b"1"]) if self.examined and self.examined[-1] == "INBOX" else ("OK", [b""])

    def fetch(self, num, spec):
        assert "PEEK" in spec, "must not mark mail as read"
        return ("OK", [
            (b'1 (INTERNALDATE "27-Jun-2026 09:30:00 +0000" BODY[] {%d}' % len(RAW), RAW),
            b")",
        ])

    def logout(self):
        return ("BYE", [b"logout"])

    # Mutation verbs must never be called.
    def store(self, *a, **k): raise AssertionError("STORE called")
    def copy(self, *a, **k): raise AssertionError("COPY called")
    def expunge(self, *a, **k): raise AssertionError("EXPUNGE called")
    def append(self, *a, **k): raise AssertionError("APPEND called")
    def delete(self, *a, **k): raise AssertionError("DELETE called")


def test_folders_excludes_sent_and_drafts(config):
    with ImapReader(config, imap=FakeIMAP()) as reader:
        folders = reader.folders()
    assert "INBOX" in folders
    assert "Spam" in folders
    assert "Sent" not in folders
    assert "Drafts" not in folders


def test_search_since_parses_message(config):
    with ImapReader(config, imap=FakeIMAP()) as reader:
        msgs = reader.search_since("INBOX", dt.date(2026, 6, 1))
    assert len(msgs) == 1
    m = msgs[0]
    assert isinstance(m, FetchedMessage)
    assert m.message_id == "<reply-1@mueller.de>"
    assert m.in_reply_to == "<our-1@test.de>"
    assert m.references == ["<our-1@test.de>"]
    assert m.from_addr == "praxis@mueller.de"
    assert m.subject == "Re: Anfrage Therapieplatz"
    assert m.internaldate == dt.datetime(2026, 6, 27, 9, 30, tzinfo=dt.timezone.utc)
    assert "keinen freien Platz" in m.body_text


def test_search_empty_folder_returns_nothing(config):
    with ImapReader(config, imap=FakeIMAP()) as reader:
        assert reader.search_since("Spam", dt.date(2026, 6, 1)) == []


class MalformedDateIMAP(FakeIMAP):
    def fetch(self, num, spec):
        return ("OK", [
            (b'1 (INTERNALDATE "not-a-date" BODY[] {%d}' % len(RAW), RAW),
            b")",
        ])


def test_malformed_internaldate_is_skipped(config):
    with ImapReader(config, imap=MalformedDateIMAP()) as reader:
        assert reader.search_since("INBOX", dt.date(2026, 6, 1)) == []


def test_imap_date_is_english_regardless_of_locale():
    """RFC 3501 SEARCH dates are always English months. strftime('%b') would emit a
    localized name (e.g. 'Mär' under de_DE) and break the server-side search."""
    assert imap_date(dt.date(2026, 3, 3)) == "03-Mar-2026"
    assert imap_date(dt.date(2026, 12, 25)) == "25-Dec-2026"

    try:
        _locale.setlocale(_locale.LC_TIME, "de_DE.UTF-8")
    except _locale.Error:
        pytest.skip("de_DE.UTF-8 locale not available on this host")
    try:
        assert imap_date(dt.date(2026, 3, 3)) == "03-Mar-2026"
    finally:
        _locale.setlocale(_locale.LC_TIME, "C")


def test_connect_uses_verifying_ssl_context_and_timeout(config):
    """IMAP4_SSL must be constructed with a verifying context and a timeout, or the login
    credentials are exposed to a MITM and a dead server can hang the scan."""
    fake = FakeIMAP()
    with patch("therapy.imap_reader.imaplib.IMAP4_SSL", return_value=fake) as ssl_cls:
        with ImapReader(config):  # no injected imap -> real constructor path
            pass
    context = ssl_cls.call_args.kwargs.get("ssl_context")
    assert isinstance(context, ssl.SSLContext)
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True
    assert ssl_cls.call_args.kwargs.get("timeout") is not None
