from __future__ import annotations

import json
import math
from pathlib import Path

import click

from therapy import ui
from therapy.ingest import apply_providers_to_db, load_providers
from therapy.scrape import CrawlStats, SearchClient, crawl_area, finalize

DEFAULT_LAT = 51.3397
DEFAULT_LON = 12.3731
DEFAULT_RADIUS_KM = 25.0
DEFAULT_OUT = "data/search_results.json"


def import_saved_file(out_path: Path, db: str, no_db: bool, apply_to_db) -> None:
    """Import a freshly written scrape file into the DB, or say how to do it later.

    `apply_to_db` is passed by the calling command so tests can patch it in that module.
    """
    if no_db:
        ui.info(f"Skipped DB import (--no-db). Run `therapy ingest {out_path}` to import later.")
        return
    try:
        stats = apply_to_db(load_providers(str(out_path)), db)
    except Exception as e:  # noqa: BLE001 — file is safe on disk; surface and let user recover
        ui.print_error(
            f"Scrape saved to {out_path} but the DB import failed: {e}",
            hint=f"Recover with: therapy ingest {out_path}",
        )
        raise SystemExit(1)
    ui.render_import_summary(stats, db_path=db)


def _estimate_tiles(radius_km: float) -> int:
    """Rough upper bound on requests if every tile split to the floor (worst case)."""
    levels = max(0, math.ceil(math.log2(radius_km / 0.25)))
    return sum(4**i for i in range(levels + 1))


@click.command()
@click.option("--lat", type=float, default=DEFAULT_LAT, envvar="SCRAPE_LAT", show_default=True, help="Centre latitude.")
@click.option("--lon", type=float, default=DEFAULT_LON, envvar="SCRAPE_LON", show_default=True, help="Centre longitude.")
@click.option("--radius", type=float, default=DEFAULT_RADIUS_KM, envvar="SCRAPE_RADIUS_KM", show_default=True, help="Radius in km.")
@click.option("--out", default=DEFAULT_OUT, envvar="SEARCH_JSON", show_default=True, help="Output JSON path.")
@click.option("--delay", nargs=2, type=float, default=(2.0, 5.0), metavar="MIN MAX", help="Randomised delay (seconds) between requests.")
@click.option("--dry-run", is_flag=True, help="Print the plan and a worst-case estimate; make no requests.")
@click.option("--no-backup", is_flag=True, help="Do not back up an existing output file before overwriting.")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database to import into.")
@click.option("--no-db", is_flag=True, help="Write the JSON file but do not import into the database.")
def scrape(lat: float, lon: float, radius: float, out: str, delay: tuple[float, float], dry_run: bool, no_backup: bool, db: str, no_db: bool) -> None:
    """Crawl the full 116117 therapist search for an area, defeating the 120-result cap."""
    ui.console.print(ui.kv_panel("crawl plan", [
        ("Centre", f"{lat}, {lon}"),
        ("Radius", f"{radius} km"),
        ("Output", out),
        ("Worst-case requests", f"~{_estimate_tiles(radius)}"),
    ], "info"))
    ui.console.print(ui.Text(
        "dense areas split, sparse stay coarse — the real request count is far lower",
        style="muted",
    ))
    if dry_run:
        ui.info("Dry run: no requests made.")
        return

    client = SearchClient(delay_range=tuple(delay))
    stats = CrawlStats()
    try:
        with ui.console.status("[label]Crawling 116117…", spinner="dots"):
            records = crawl_area(client.search, lat, lon, radius, stats=stats)
    except Exception as e:  # noqa: BLE001 — surface any network/parse failure plainly
        ui.print_error(f"Crawl failed after {stats.requests} requests: {e}")
        raise SystemExit(1)

    payload = finalize(records, lat, lon)
    n = len(payload["arztPraxisDatas"])

    out_path = Path(out)
    if out_path.exists() and not no_backup:
        backup = out_path.with_suffix(out_path.suffix + ".backup")
        backup.write_bytes(out_path.read_bytes())
        ui.info(f"Backed up existing {out_path} -> {backup}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    emailable = sum(1 for r in payload["arztPraxisDatas"] if (r.get("email") or "").strip())
    ui.console.print(ui.kv_panel("crawl complete", [
        ("Requests", f"{stats.requests} ({stats.leaves} leaf tiles, {stats.splits} splits)"),
        ("Providers", f"{n} unique providers ({emailable} with email)"),
        ("Written to", out_path),
    ], "success"))

    import_saved_file(out_path, db, no_db, apply_providers_to_db)
