from __future__ import annotations

import types

from click.testing import CliRunner

from therapy.cli import cli


def test_scrape_dry_run_makes_no_requests(monkeypatch):
    called = {"crawl": 0}

    def fake_crawl(*a, **k):
        called["crawl"] += 1
        return []

    monkeypatch.setattr("therapy.cli.scrape.crawl_area", fake_crawl)
    result = CliRunner().invoke(cli, ["scrape", "--dry-run", "--radius", "10"])
    assert result.exit_code == 0
    assert called["crawl"] == 0
    assert "Dry run" in result.output


def test_scrape_writes_output(tmp_path, monkeypatch):
    out = tmp_path / "results.json"
    monkeypatch.setattr(
        "therapy.cli.scrape.crawl_area",
        lambda *a, **k: [{"id": "1", "name": "X", "lat": 51.3, "lon": 12.3, "email": "a@b.de"}],
    )
    monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: types.SimpleNamespace(search=object()))
    result = CliRunner().invoke(
        cli, ["scrape", "--lat", "51.3", "--lon", "12.3", "--radius", "5",
              "--out", str(out), "--no-db"]
    )
    assert result.exit_code == 0, result.output
    assert out.exists()
    assert "1 unique providers" in result.output


def test_scrape_imports_into_db_by_default(tmp_path, monkeypatch):
    out = tmp_path / "results.json"
    db = tmp_path / "out.db"
    monkeypatch.setattr(
        "therapy.cli.scrape.crawl_area",
        lambda *a, **k: [{"id": "1", "anrede": "Frau", "name": "X",
                          "lat": 51.3, "lon": 12.3, "email": "a@b.de"}],
    )
    monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: types.SimpleNamespace(search=object()))
    result = CliRunner().invoke(
        cli, ["scrape", "--lat", "51.3", "--lon", "12.3", "--radius", "5",
              "--out", str(out), "--db", str(db)]
    )
    assert result.exit_code == 0, result.output
    assert "catalogue updated" in result.output
    from therapy.store import init_db
    conn = init_db(str(db))
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    conn.close()


def test_scrape_db_failure_exits_1_and_file_still_written(tmp_path, monkeypatch):
    out = tmp_path / "results.json"
    db = tmp_path / "out.db"
    monkeypatch.setattr(
        "therapy.cli.scrape.crawl_area",
        lambda *a, **k: [{"id": "1", "anrede": "Frau", "name": "X",
                          "lat": 51.3, "lon": 12.3, "email": "a@b.de"}],
    )
    monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: types.SimpleNamespace(search=object()))
    monkeypatch.setattr("therapy.cli.scrape.apply_providers_to_db", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("disk full")))
    result = CliRunner().invoke(
        cli, ["scrape", "--lat", "51.3", "--lon", "12.3", "--radius", "5",
              "--out", str(out), "--db", str(db)]
    )
    assert result.exit_code == 1
    assert "therapy ingest" in result.output
    assert out.exists(), "JSON file must be written before the DB import attempt"


def test_scrape_no_db_does_not_create_db(tmp_path, monkeypatch):
    out = tmp_path / "results.json"
    db = tmp_path / "out.db"
    monkeypatch.setattr(
        "therapy.cli.scrape.crawl_area",
        lambda *a, **k: [{"id": "1", "anrede": "Frau", "name": "X",
                          "lat": 51.3, "lon": 12.3, "email": "a@b.de"}],
    )
    monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: types.SimpleNamespace(search=object()))
    result = CliRunner().invoke(
        cli, ["scrape", "--lat", "51.3", "--lon", "12.3", "--radius", "5",
              "--out", str(out), "--db", str(db), "--no-db"]
    )
    assert result.exit_code == 0, result.output
    assert not db.exists()
    assert "catalogue updated" not in result.output
