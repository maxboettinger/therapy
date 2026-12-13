from __future__ import annotations

import pytest

from therapy import store


@pytest.fixture
def conn(tmp_path):
    c = store.init_db(str(tmp_path / "outreach.db"))
    yield c
    c.close()
