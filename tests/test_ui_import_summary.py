from __future__ import annotations

from therapy import ui
from therapy.store import UpsertStats


def test_render_import_summary_shows_counts_and_delta():
    stats = UpsertStats(
        total=218, new=0, updated=4, unchanged=214,
        by_source={"116117": 218}, emailable_before=109, emailable_after=109,
    )
    with ui.console.capture() as cap:
        ui.render_import_summary(stats, db_path="data/outreach.db")
    out = cap.get()
    assert "New" in out and "Updated" in out and "Unchanged" in out
    assert "218" in out and "4" in out and "214" in out
    assert "109 → 109" in out
    assert "data/outreach.db" in out
