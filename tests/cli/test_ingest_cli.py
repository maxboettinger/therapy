from __future__ import annotations

import json

from click.testing import CliRunner

from therapy.cli import cli
from therapy.store import init_db


def _write_page(path, *records):
    path.write_text(json.dumps({"arztPraxisDatas": list(records), "moreResults": False}), encoding="utf-8")


def test_ingest_loads_into_db(tmp_path):
    page = tmp_path / "p.json"
    _write_page(page, {"id": "1", "anrede": "Frau", "name": "Behrens", "email": "a@b.de"})
    db = tmp_path / "out.db"
    result = CliRunner().invoke(cli, ["ingest", str(page), "--db", str(db)])
    assert result.exit_code == 0, result.output
    assert "New" in result.output            # rich import summary, not the old one-liner
    assert "catalogue updated" in result.output
    conn = init_db(str(db))
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    conn.close()
