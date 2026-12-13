from unittest.mock import patch, MagicMock

from click.testing import CliRunner

from therapy import store
from therapy.cli.analyze import analyze as analyze_cmd
from therapy.analysis import ResponseAnalysis


def _seed_response(db):
    conn = store.init_db(db)
    store.record(conn, "a@b.de", "Name", 1, "sent")
    import datetime as dt
    store.record_response(
        conn, contact_email="a@b.de", reply_message_id="<r@x.de>", folder="INBOX",
        from_addr="a@b.de", subject="Re", received_at=dt.datetime(2026, 6, 27, tzinfo=dt.timezone.utc),
        body_text="Kein Platz.", matched_via="address",
    )
    conn.close()


_ANALYSIS = ResponseAnalysis(
    outcome="declined", accepting_new_patients=False, appointment_offered=False,
    contact_method=None, phone_number=None, availability=[], waitlist=False,
    waitlist_estimate=None, decline_reason="keine Kapazitaet", requires_action=False,
    next_step=None, language="de", summary="Absage.", relevant_excerpt="Kein Platz.",
    confidence="high",
)


def test_analyze_stores_results(tmp_path):
    db = str(tmp_path / "outreach.db")
    _seed_response(db)
    runner = CliRunner()
    with patch("therapy.cli.analyze.load_analysis_config") as cfg, \
         patch("therapy.cli.analyze.build_client") as build, \
         patch("therapy.cli.analyze.analyze_one", return_value=_ANALYSIS):
        cfg.return_value = MagicMock(openrouter_model="m")
        build.return_value = MagicMock()
        result = runner.invoke(analyze_cmd, ["--db", db])
    assert result.exit_code == 0
    conn = store.init_db(db)
    try:
        assert store.status_counts(conn)["analyzed"] == 1
        assert store.search_responses(conn, outcome="declined")
    finally:
        conn.close()


def test_analyze_dry_run_writes_nothing(tmp_path):
    db = str(tmp_path / "outreach.db")
    _seed_response(db)
    runner = CliRunner()
    with patch("therapy.cli.analyze.load_analysis_config") as cfg, \
         patch("therapy.cli.analyze.build_client") as build, \
         patch("therapy.cli.analyze.analyze_one", return_value=_ANALYSIS):
        cfg.return_value = MagicMock(openrouter_model="m")
        build.return_value = MagicMock()
        result = runner.invoke(analyze_cmd, ["--db", db, "--dry-run"])
    assert result.exit_code == 0
    conn = store.init_db(db)
    try:
        assert store.status_counts(conn)["analyzed"] == 0
    finally:
        conn.close()
