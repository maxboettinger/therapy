from __future__ import annotations

import pytest

from therapy.config import load_ets_config
from therapy.ets import client


@pytest.mark.live
def test_live_login_and_search():
    """Hits the real eTerminservice API. Requires ETS_* in the environment.
    Run explicitly with: uv run pytest -m live tests/ets/test_live.py
    """
    cfg = load_ets_config()
    info = client.login(cfg)
    assert "qualifikationen" in info
    resp = client.search(cfg)
    assert "praxen" in resp        # shape sanity; may legitimately be empty
