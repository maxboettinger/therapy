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


def test_render_autobook_failure_uses_theme_style(monkeypatch):
    from types import SimpleNamespace

    from rich.console import Console

    rec = Console(theme=ui.THEME, record=True, width=100, force_terminal=True,
                  color_system="256", highlight=False)
    monkeypatch.setattr(ui, "console", rec)
    slot = SimpleNamespace(praxis_name="Praxis X", slot_datetime="2026-07-02T10:00:00")
    res = SimpleNamespace(already_booked=False, attempted_slot=slot, booked=False,
                          notified=True, pi_result=SimpleNamespace(status="FAILED"))
    ui.render_autobook(res, dry_run=False)
    styled = rec.export_text(styles=True)
    assert "nein" in styled
    assert "38;5;160" in styled
