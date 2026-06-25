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
    # Avoid constructing a live HTTP client.
    monkeypatch.setattr("therapy.cli.scrape.SearchClient", lambda *a, **k: types.SimpleNamespace(search=object()))
    result = CliRunner().invoke(
        cli, ["scrape", "--lat", "51.3", "--lon", "12.3", "--radius", "5", "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    assert out.exists()
    assert "1 unique providers" in result.output
