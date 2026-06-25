from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import click

from therapy.scrape import CrawlStats, SearchClient, crawl_area, finalize

DEFAULT_LAT = 51.3397
DEFAULT_LON = 12.3731
DEFAULT_RADIUS_KM = 25.0
DEFAULT_OUT = "data/search_results.json"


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
def scrape(lat: float, lon: float, radius: float, out: str, delay: tuple[float, float], dry_run: bool, no_backup: bool) -> None:
    """Crawl the full 116117 therapist search for an area, defeating the 120-result cap."""
    click.echo(
        f"Crawl plan: centre ({lat}, {lon}), radius {radius} km -> {out}\n"
        f"Worst-case requests (all tiles split to floor): ~{_estimate_tiles(radius)} "
        f"(dense areas split, sparse areas stay coarse, so the real count is far lower)."
    )
    if dry_run:
        click.echo("Dry run: no requests made.")
        return

    client = SearchClient(delay_range=tuple(delay))
    stats = CrawlStats()
    try:
        records = crawl_area(lambda *a, **k: client.search(*a, **k), lat, lon, radius, stats=stats)
    except Exception as e:  # noqa: BLE001 — surface any network/parse failure plainly
        click.secho(f"Crawl failed after {stats.requests} requests: {e}", fg="red", err=True)
        sys.exit(1)

    payload = finalize(records, lat, lon)
    n = len(payload["arztPraxisDatas"])

    out_path = Path(out)
    if out_path.exists() and not no_backup:
        backup = out_path.with_suffix(out_path.suffix + ".backup")
        backup.write_bytes(out_path.read_bytes())
        click.echo(f"Backed up existing {out_path} -> {backup}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    emailable = sum(1 for r in payload["arztPraxisDatas"] if (r.get("email") or "").strip())
    click.echo(
        f"\nDone: {stats.requests} requests "
        f"({stats.leaves} leaf tiles, {stats.splits} splits) -> "
        f"{n} unique providers ({emailable} with email) written to {out_path}."
    )
