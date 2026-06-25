#!/usr/bin/env python3
"""
Crawl the full 116117 therapist search for an area, defeating the 120-result cap.

The endpoint returns only the 120 nearest matches and never paginates. This tool tiles the
area adaptively (see outreach/scrape.py): it queries a tile, and wherever the cap bit it
splits the tile into quarters and recurses, until every provider in the disk is recovered.
Results are deduped and written as a search_results.json-compatible file the existing
outreach pipeline ingests unchanged.

Usage:
    uv run python scrape_all.py --dry-run         # plan only: count tiles, no requests
    uv run python scrape_all.py                   # full crawl -> data/search_results.json
    uv run python scrape_all.py --radius 10       # smaller area
    uv run python scrape_all.py --lat 51.34 --lon 12.37 --radius 25 --out data/full.json

Defaults centre on Leipzig (PLZ 04103) with a 25 km radius and the VT/adults filter.
Real runs hit a live server; a randomised delay between requests keeps it polite.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from outreach.scrape import (
    CrawlStats,
    SearchClient,
    crawl_area,
    finalize,
)

# Leipzig city centre (≈ PLZ 04103). Override with --lat/--lon.
DEFAULT_LAT = 51.3397
DEFAULT_LON = 12.3731
DEFAULT_RADIUS_KM = 25.0
DEFAULT_OUT = "data/search_results.json"


def _estimate_tiles(radius_km: float) -> int:
    """Rough upper bound on requests if every tile split to the floor (worst case)."""
    levels = max(0, math.ceil(math.log2(radius_km / 0.25)))
    return sum(4**i for i in range(levels + 1))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--lat", type=float, default=DEFAULT_LAT, help="Centre latitude.")
    parser.add_argument("--lon", type=float, default=DEFAULT_LON, help="Centre longitude.")
    parser.add_argument("--radius", type=float, default=DEFAULT_RADIUS_KM, help="Radius in km.")
    parser.add_argument("--out", default=DEFAULT_OUT, help="Output JSON path.")
    parser.add_argument(
        "--delay", nargs=2, type=float, metavar=("MIN", "MAX"), default=[2.0, 5.0],
        help="Randomised delay (seconds) between requests.",
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Print the plan and a worst-case request estimate without making any request.",
    )
    parser.add_argument(
        "--no-backup", action="store_true",
        help="Do not back up an existing output file before overwriting.",
    )
    args = parser.parse_args()

    print(
        f"Crawl plan: centre ({args.lat}, {args.lon}), radius {args.radius} km -> {args.out}\n"
        f"Worst-case requests (all tiles split to floor): ~{_estimate_tiles(args.radius)} "
        f"(dense areas split, sparse areas stay coarse, so the real count is far lower)."
    )

    if args.dry_run:
        print("Dry run: no requests made.")
        return

    client = SearchClient(delay_range=tuple(args.delay))
    stats = CrawlStats()
    try:
        records = crawl_area(client.search, args.lat, args.lon, args.radius, stats=stats)
    except Exception as e:  # noqa: BLE001 — surface any network/parse failure plainly
        print(f"Crawl failed after {stats.requests} requests: {e}", file=sys.stderr)
        sys.exit(1)

    payload = finalize(records, args.lat, args.lon)
    n = len(payload["arztPraxisDatas"])

    out_path = Path(args.out)
    if out_path.exists() and not args.no_backup:
        backup = out_path.with_suffix(out_path.suffix + ".backup")
        backup.write_bytes(out_path.read_bytes())
        print(f"Backed up existing {out_path} -> {backup}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    emailable = sum(1 for r in payload["arztPraxisDatas"] if (r.get("email") or "").strip())
    print(
        f"\nDone: {stats.requests} requests "
        f"({stats.leaves} leaf tiles, {stats.splits} splits) -> "
        f"{n} unique providers ({emailable} with email) written to {out_path}."
    )


if __name__ == "__main__":
    main()
