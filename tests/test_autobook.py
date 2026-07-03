from __future__ import annotations

import json

from therapy import store
from therapy.autobook import PiResult, run_autobook
from therapy.config import EtsConfig, TelegramConfig

ETS = EtsConfig(code="C", plz="04103", leistungen="G601", radius=10)
TG = TelegramConfig(bot_token="t", chat_id="c")


class FakeClient:
    """Stand-in for therapy.ets.client with injectable search/status payloads."""
    def __init__(self, search_payload, status_text):
        self._search = search_payload
        self._status = status_text
    def login(self, cfg, **kw): return {}
    def search(self, cfg, **kw): return self._search
    def status(self, cfg, **kw): return self._status


def _one_slot_payload():
    return {"praxen": {"123": {"name": "Dr. Behrens", "bsnr": "123",
            "slots": [{"datum": "2026-07-10 09:00", "typ": "Erst"}]}}}


def _no_slot_payload():
    return {"praxen": {}}


NONE_BOOKED = "Sie haben bisher noch keine Termine gebucht. Bis 06.07.2026 ..."


def _conn(tmp_path):
    return store.init_db(str(tmp_path / "t.db"))


def test_no_new_slots_sends_heartbeat_no_pi(tmp_path):
    notes = []
    pi_calls = []
    res = run_autobook(
        ETS, TG, _conn(tmp_path), dry_run=False,
        client=FakeClient(_no_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: (pi_calls.append(1) or PiResult("SUCCESS", "", None, None, None)),
        notifier=lambda cfg, text: notes.append(text),
    )
    assert res.attempted_slot is None
    assert pi_calls == []                       # pi never invoked
    assert res.notified is True                 # heartbeat sent
    assert len(notes) == 1 and "🔍" in notes[0]  # one "checked, nothing new" ping


def test_already_booked_sends_heartbeat_skips_pi(tmp_path):
    notes = []
    pi_calls = []
    res = run_autobook(
        ETS, TG, _conn(tmp_path), dry_run=False,
        client=FakeClient(_one_slot_payload(), "Sie haben einen Termin gebucht am 10.07."),
        pi_runner=lambda slot, url: (pi_calls.append(1) or PiResult("SUCCESS", "", None, None, None)),
        notifier=lambda cfg, text: notes.append(text),
    )
    assert res.already_booked is True
    assert pi_calls == []
    assert res.notified is True
    assert len(notes) == 1 and "gebucht" in notes[0]  # heartbeat notes the disarmed state


def test_dry_run_no_slots_stays_silent(tmp_path):
    notes = []
    res = run_autobook(
        ETS, TG, _conn(tmp_path), dry_run=True,
        client=FakeClient(_no_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: PiResult("SUCCESS", "", None, None, None),
        notifier=lambda cfg, text: notes.append(text),
    )
    assert res.notified is False
    assert notes == []                          # dry-run never pings Telegram


def test_new_slot_success_records_booking_and_notifies(tmp_path):
    conn = _conn(tmp_path)
    notes = []
    res = run_autobook(
        ETS, TG, conn, dry_run=False,
        client=FakeClient(_one_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: PiResult("SUCCESS", "done", "Dr. Behrens", "2026-07-10 09:00", "s.png"),
        notifier=lambda cfg, text: notes.append(text),
    )
    assert res.booked is True
    assert store.has_ets_booking(conn) is True
    assert any("✅" in n for n in notes)
    # Booking is recorded -> a second run is disarmed even though status still says "none booked".
    res2 = run_autobook(
        ETS, TG, conn, dry_run=False,
        client=FakeClient(_one_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: PiResult("SUCCESS", "SHOULD NOT RUN", None, None, None),
        notifier=lambda cfg, text: None,
    )
    assert res2.already_booked is True


def test_new_slot_pi_failure_notifies_with_url_no_record(tmp_path):
    conn = _conn(tmp_path)
    notes = []
    res = run_autobook(
        ETS, TG, conn, dry_run=False,
        client=FakeClient(_one_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: PiResult("ABORTED", "form asked for something", None, None, None),
        notifier=lambda cfg, text: notes.append(text),
    )
    assert res.booked is False
    assert store.has_ets_booking(conn) is False
    assert any("❌" in n and "http" in n for n in notes)


def test_dry_run_touches_nothing(tmp_path):
    conn = _conn(tmp_path)
    pi_calls = []
    res = run_autobook(
        ETS, TG, conn, dry_run=True,
        client=FakeClient(_one_slot_payload(), NONE_BOOKED),
        pi_runner=lambda slot, url: (pi_calls.append(1) or PiResult("SUCCESS", "", None, None, None)),
        notifier=lambda cfg, text: pi_calls.append("notify"),
    )
    assert res.attempted_slot is not None       # would-be slot reported
    assert res.booked is False
    assert pi_calls == []                        # neither pi nor notifier invoked
    assert store.has_ets_booking(conn) is False


# --- Fix 1 behavioral test --------------------------------------------------------


def test_pi_runner_crash_still_notifies_failure_url(tmp_path):
    """If pi_runner raises unexpectedly, run_autobook must not raise and must send ❌ + URL."""
    from therapy.ets.check import booking_url
    conn = _conn(tmp_path)
    notes = []
    url = booking_url(ETS)

    def crashing_pi_runner(slot, u):
        raise RuntimeError("pi exploded unexpectedly")

    res = run_autobook(
        ETS, TG, conn, dry_run=False,
        client=FakeClient(_one_slot_payload(), NONE_BOOKED),
        pi_runner=crashing_pi_runner,
        notifier=lambda cfg, text: notes.append(text),
    )
    assert res.booked is False
    # Caller must not raise (the test itself would fail otherwise)
    assert any("❌" in n and url in n for n in notes)


def test_render_autobook_smoke(tmp_path, capsys):
    from therapy import ui
    from therapy.autobook import AutobookResult, PiResult
    from therapy.ets.parse import Slot
    slot = Slot(praxis_name="Dr. Behrens", bsnr="1", slot_datetime="2026-07-10 09:00",
                termin_typ="Erst", raw={})

    class _Checked:  # minimal stand-in for CheckResult
        open_slots = [slot]; new_slots = [slot]; gone_count = 0
        status = "Sie haben bisher noch keine Termine gebucht"; notified = False

    result = AutobookResult(_Checked(), False, slot,
                            PiResult("SUCCESS", "ok", "Dr. Behrens", "2026-07-10 09:00", "s.png"),
                            True, True)
    ui.render_autobook(result, dry_run=False)
    out = capsys.readouterr().out
    assert "Dr. Behrens" in out
