from __future__ import annotations

from click.testing import CliRunner

from therapy.cli import cli
from therapy.models import Provider
from therapy.store import init_db, record, upsert_providers


def _seed(db):
    conn = init_db(str(db))
    upsert_providers(conn, [
        Provider.from_json({"id": "1", "anrede": "Frau", "name": "Behrens", "ort": "Leipzig", "email": "a@b.de"}),
        Provider.from_json({"id": "2", "anrede": "Herr", "name": "Müller", "ort": "Halle", "email": "c@d.de"}),
    ])
    record(conn, "a@b.de", "Behrens", 1, "sent")
    conn.close()


def test_status_counts(tmp_path):
    db = tmp_path / "s.db"
    _seed(db)
    result = CliRunner().invoke(cli, ["status", "--db", str(db)])
    assert result.exit_code == 0, result.output
    assert "Providers" in result.output
    # Status is rendered as a table; assert the Sent row carries the count of 1.
    sent_rows = [line for line in result.output.splitlines() if "Sent" in line]
    assert sent_rows and "1" in sent_rows[0], result.output


def test_log_filters_status(tmp_path):
    db = tmp_path / "s.db"
    _seed(db)
    result = CliRunner().invoke(cli, ["log", "--db", str(db), "--status", "sent"])
    assert result.exit_code == 0, result.output
    assert "a@b.de" in result.output


def test_providers_search(tmp_path):
    db = tmp_path / "s.db"
    _seed(db)
    result = CliRunner().invoke(cli, ["providers", "--db", str(db), "--search", "müll"])
    assert result.exit_code == 0, result.output
    assert "Müller" in result.output
    assert "Behrens" not in result.output


def test_status_shows_phone_section(tmp_path):
    from click.testing import CliRunner
    from therapy import store
    from therapy.cli import cli
    from therapy.models import Provider
    db = str(tmp_path / "p.db")
    conn = store.init_db(db)
    p = Provider.from_kvs({"anrede": "Frau", "name": "Behrens", "vorname": "A",
                           "tel": "0341 1", "plz": "04103", "strasse": "S",
                           "hausnummer": "1", "ort": "Leipzig"})
    store.upsert_providers(conn, [p])
    store.log_call(conn, p.provider_uid, "reached_appointment")
    conn.close()
    r = CliRunner().invoke(cli, ["status", "--db", db])
    assert r.exit_code == 0, r.output
    assert "Phone" in r.output  # the phone section heading
    assert "with phone" in r.output.lower() or "uncontacted" in r.output.lower()


def test_status_json_with_messy_inboxes(tmp_path):
    import datetime as dt
    import json
    from therapy import store

    db = str(tmp_path / "m.db")
    conn = init_db(db)
    base = {"anrede": "Frau", "ort": "Leipzig", "tel": ""}
    providers = [
        Provider.from_json({**base, "id": "1", "name": "A", "email": "shared@x.de", "tel": "0341 1"}),
        Provider.from_json({**base, "id": "2", "name": "B", "email": "shared@x.de"}),
        Provider.from_json({**base, "id": "3", "name": "C", "email": "Mixed@X.de"}),
        Provider.from_json({**base, "id": "4", "name": "D", "email": "  pad@x.de  ", "tel": "0341 2"}),
        Provider.from_json({**base, "id": "5", "name": "E", "email": ""}),
    ]
    upsert_providers(conn, providers)
    record(conn, "mixed@x.de", "C", 3, "sent")
    record(conn, "MIXED@x.de", "C", 3, "failed")
    record(conn, "Mixed@X.de", "C", 3, "sent")
    record(conn, "shared@x.de", "A", 1, "failed")
    record(conn, "pad@x.de", "D", 4, "sent")
    for i, mid in enumerate(["<r1@x>", "<r2@x>"]):
        store.record_response(
            conn, contact_email="mixed@x.de" if i == 0 else "pad@x.de", reply_message_id=mid,
            folder="INBOX", from_addr="a@b.de", subject="Re",
            received_at=dt.datetime(2026, 6, 27, tzinfo=dt.timezone.utc),
            body_text="x", matched_via="address",
        )
    conn.execute(
        "UPDATE responses SET analyzed_at='2026-06-28', outcome='declined' WHERE reply_message_id='<r2@x>'"
    )
    conn.commit()
    store.recompute_response_statuses(conn)
    store.log_call(conn, providers[0].provider_uid, "reached_full")
    conn.close()

    result = CliRunner().invoke(cli, ["status", "--db", db, "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output) == {
        "counts": {
            "providers": 5, "emailable": 3, "sent": 2, "failed": 1, "pending": 1,
            "responded": 2, "unchecked": 0, "analyzed": 1, "unanalyzed": 1,
        },
        "outcomes": {"declined": 1},
        "by_source": {"116117": 5},
        "phone": {"with_phone": 2, "uncontacted": 1, "outcomes": {"reached_full": 1}},
    }
