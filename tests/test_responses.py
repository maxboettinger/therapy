import datetime as dt
import pytest

from therapy import store, responses
from therapy.imap_reader import FetchedMessage


@pytest.fixture
def conn(tmp_path):
    c = store.init_db(str(tmp_path / "outreach.db"))
    yield c
    c.close()


def _msg(**over):
    base = dict(
        folder="INBOX", message_id="<r@x.de>", in_reply_to=None, references=[],
        from_addr="praxis@x.de", subject="Re: Anfrage",
        internaldate=dt.datetime(2026, 6, 27, 9, 0, tzinfo=dt.timezone.utc),
        body_text="Antwort",
    )
    base.update(over)
    return FetchedMessage(**base)


class FakeReader:
    def __init__(self, by_folder):
        self._by_folder = by_folder
    def folders(self):
        return list(self._by_folder)
    def search_since(self, folder, since):
        return self._by_folder.get(folder, [])


def _seed_sent(conn, email, praxis_id, message_id=None):
    store.record(conn, email, "Name", praxis_id, "sent", sent_message_id=message_id)
    # Force contacted_at into the past so 'after send' gating is meaningful.
    conn.execute(
        "UPDATE contact_log SET contacted_at='2026-06-20 08:00:00' WHERE email=?",
        (store.normalize_email(email),),
    )
    conn.commit()


def test_match_by_header(conn):
    _seed_sent(conn, "praxis@x.de", 1, message_id="<our-1@test.de>")
    sent_index = store.sent_message_index(conn)
    contacted = store.contacted_index(conn)
    msg = _msg(from_addr="someoneelse@y.de", in_reply_to="<our-1@test.de>")
    row, via = responses.match_message(msg, sent_index, contacted)
    assert row["email"] == "praxis@x.de"
    assert via == "header"


def test_match_by_address_fallback(conn):
    _seed_sent(conn, "praxis@x.de", 1)
    sent_index = store.sent_message_index(conn)
    contacted = store.contacted_index(conn)
    row, via = responses.match_message(_msg(from_addr="Praxis@X.de"), sent_index, contacted)
    assert row["email"] == "praxis@x.de"
    assert via == "address"


def test_no_match_returns_none(conn):
    _seed_sent(conn, "praxis@x.de", 1)
    sent_index = store.sent_message_index(conn)
    contacted = store.contacted_index(conn)
    assert responses.match_message(_msg(from_addr="stranger@z.de"), sent_index, contacted) is None


def test_check_stores_match_and_gates_old_mail(conn):
    _seed_sent(conn, "praxis@x.de", 1, message_id="<our-1@test.de>")
    after = _msg(message_id="<after@x.de>", in_reply_to="<our-1@test.de>",
                 internaldate=dt.datetime(2026, 6, 26, tzinfo=dt.timezone.utc))
    before = _msg(message_id="<before@x.de>", from_addr="praxis@x.de",
                  internaldate=dt.datetime(2026, 6, 1, tzinfo=dt.timezone.utc))
    reader = FakeReader({"INBOX": [after, before]})
    result = responses.check(conn, reader, echo=lambda *a, **k: None)
    assert result.matched == 1
    assert result.new == 1
    assert result.skipped_before_send == 1
    rows = store.search_responses(conn)
    assert len(rows) == 1
    assert rows[0]["reply_message_id"] == "<after@x.de>"
    assert dict(store.contacted_index(conn))["praxis@x.de"]["response_status"] == "response_found"


def test_reply_key_returns_message_id_when_present():
    msg = _msg(message_id="<real@example.de>")
    assert responses._reply_key(msg) == "<real@example.de>"


def test_headerless_reply_dedupes_across_check_runs(conn):
    _seed_sent(conn, "praxis@x.de", 1)
    msg = _msg(
        message_id=None,
        from_addr="praxis@x.de",
        internaldate=dt.datetime(2026, 6, 27, 9, 0, tzinfo=dt.timezone.utc),
    )
    reader = FakeReader({"INBOX": [msg]})
    echo = lambda *a, **k: None

    responses.check(conn, reader, echo=echo)
    assert len(store.search_responses(conn)) == 1

    responses.check(conn, reader, echo=echo)
    assert len(store.search_responses(conn)) == 1


def test_check_dry_run_writes_nothing(conn):
    _seed_sent(conn, "praxis@x.de", 1, message_id="<our-1@test.de>")
    msg = _msg(message_id="<after@x.de>", in_reply_to="<our-1@test.de>")
    reader = FakeReader({"INBOX": [msg]})
    result = responses.check(conn, reader, dry_run=True, echo=lambda *a, **k: None)
    assert result.matched == 1
    assert store.search_responses(conn) == []
    assert store.contacted_index(conn)["praxis@x.de"]["response_status"] == "unchecked"


def test_check_skips_bad_folder_and_stores_good_match(conn):
    """A folder whose search_since raises must be skipped; the next folder is still processed."""
    _seed_sent(conn, "praxis@x.de", 1, message_id="<our-1@test.de>")
    good_msg = _msg(
        folder="Sent",
        message_id="<after@x.de>",
        in_reply_to="<our-1@test.de>",
        internaldate=dt.datetime(2026, 6, 26, tzinfo=dt.timezone.utc),
    )

    class FaultingReader:
        def folders(self):
            return ["BROKEN", "Sent"]

        def search_since(self, folder, since):
            if folder == "BROKEN":
                raise Exception("IMAP examine failed")
            return [good_msg]

    warnings = []
    result = responses.check(conn, FaultingReader(), echo=lambda *a, **k: warnings.append(a[0]))
    assert result.new == 1
    rows = store.search_responses(conn)
    assert len(rows) == 1
    assert any("WARN" in w and "BROKEN" in w for w in warnings)


def test_check_limit_promotes_match_but_does_not_downgrade_others(conn):
    _seed_sent(conn, "praxis@x.de", 1, message_id="<our-1@test.de>")
    _seed_sent(conn, "other@x.de", 2)  # contacted, no reply
    msg = _msg(message_id="<after@x.de>", in_reply_to="<our-1@test.de>",
               internaldate=dt.datetime(2026, 6, 26, tzinfo=dt.timezone.utc))
    reader = FakeReader({"INBOX": [msg]})
    result = responses.check(conn, reader, limit=5, echo=lambda *a, **k: None)
    assert result.new == 1
    contacted = store.contacted_index(conn)
    statuses = {email: row["response_status"] for email, row in contacted.items()}
    assert statuses["praxis@x.de"] == "response_found"   # promoted on match
    assert statuses["other@x.de"] == "unchecked"          # NOT downgraded under capped run
