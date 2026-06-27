import datetime as dt

from click.testing import CliRunner

from therapy import store
from therapy.cli.responses import responses as responses_cmd
from therapy.cli.inspect import status


def _seed(db):
    conn = store.init_db(db)
    store.record(conn, "a@b.de", "Mueller", 1, "sent")
    store.record_response(
        conn, contact_email="a@b.de", reply_message_id="<r@x.de>", folder="INBOX",
        from_addr="a@b.de", subject="Re: Anfrage",
        received_at=dt.datetime(2026, 6, 27, tzinfo=dt.timezone.utc),
        body_text="Kein Platz.", matched_via="address",
    )
    rid = conn.execute("SELECT id FROM responses").fetchone()["id"]
    store.store_analysis(
        conn, rid, model="m", analysis_json='{"outcome":"declined"}', outcome="declined",
        accepting_new_patients=False, appointment_offered=False, contact_method=None,
        phone_number=None, phone_call_times=None, waitlist=False, waitlist_estimate=None,
        decline_reason="keine Kapazitaet", requires_action=False, next_step=None,
        language="de", summary="Absage.", relevant_excerpt="Kein Platz.", confidence="high",
    )
    store.recompute_response_statuses(conn)
    conn.close()


def test_responses_lists_and_filters(tmp_path):
    db = str(tmp_path / "outreach.db")
    _seed(db)
    runner = CliRunner()
    out = runner.invoke(responses_cmd, ["--db", db, "--outcome", "declined"])
    assert out.exit_code == 0
    assert "a@b.de" in out.output
    assert "declined" in out.output
    none = runner.invoke(responses_cmd, ["--db", db, "--outcome", "accepted"])
    assert "No matching responses" in none.output


def test_status_shows_response_counts(tmp_path):
    db = str(tmp_path / "outreach.db")
    _seed(db)
    runner = CliRunner()
    out = runner.invoke(status, ["--db", db])
    assert out.exit_code == 0
    assert "Responses" in out.output or "response_found" in out.output.lower()
