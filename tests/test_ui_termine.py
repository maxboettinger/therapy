from __future__ import annotations

from therapy import ui
from therapy.ets.check import CheckResult
from therapy.ets.parse import Slot

SLOTS = [Slot("Praxis Mueller", "722211100", "2026-07-02T10:00:00", "PRAESENZTERMIN", {})]


def test_render_termine_shows_slot_and_status(capsys):
    res = CheckResult(open_slots=SLOTS, new_slots=SLOTS, gone_count=0,
                      status="Bis zum 06.07.2026 ...", notified=True)
    ui.render_termine(res, dry_run=False)
    out = capsys.readouterr().out
    assert "Praxis Mueller" in out
    assert "2026-07-02" in out


def test_render_termine_handles_no_slots(capsys):
    res = CheckResult(open_slots=[], new_slots=[], gone_count=0,
                      status="Keine Termine.", notified=False)
    ui.render_termine(res, dry_run=False)
    out = capsys.readouterr().out
    assert "Keine" in out or "0" in out
