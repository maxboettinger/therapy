from __future__ import annotations

import json
from pathlib import Path

import click

from therapy import ui
from therapy.kvs.scrape import ALLOWED_RADII, build_kvs_payload, scrape_kvs

DEFAULT_OUT = "data/kvs/kvs_results.json"


@click.command(name="scrape-kvs")
@click.option("--plz", required=True, help="Postal code to centre the search on, e.g. 04103.")
@click.option("--radius", default="5", show_default=True,
              type=click.Choice(ALLOWED_RADII), help="Umkreis in km ('-SAXONY-' = all of Saxony).")
@click.option("--out", default=DEFAULT_OUT, show_default=True, help="Output KVS JSON path.")
@click.option("--headless/--no-headless", default=True, show_default=True,
              help="Run the browser headless.")
@click.option("--delay", nargs=2, type=float, default=(2.0, 5.0), metavar="MIN MAX",
              help="Randomised delay (seconds) between detail-page loads.")
@click.option("--dry-run", is_flag=True, help="Print the plan; launch no browser.")
def scrape_kvs_cmd(plz: str, radius: str, out: str, headless: bool, delay: tuple[float, float], dry_run: bool) -> None:
    """Crawl KV-Sachsen psychotherapists for an area into a KVS JSON file (no sending)."""
    plan = ui.Table.grid(padding=(0, 2))
    plan.add_column(style="label", justify="right")
    plan.add_column()
    plan.add_row("PLZ", plz)
    plan.add_row("Umkreis", f"{radius} km")
    plan.add_row("Output", str(out))
    ui.console.print(ui.Panel(plan, title="kvs crawl plan", border_style="info",
                              box=ui.box.ROUNDED, expand=False))
    if dry_run:
        ui.info("Dry run: no browser launched.")
        return

    try:
        with ui.console.status("[label]Crawling KV-Sachsen…", spinner="dots"):
            records = scrape_kvs(plz, radius, headless=headless, delay_range=tuple(delay))
    except Exception as e:  # noqa: BLE001 — surface any browser/parse failure plainly
        ui.print_error(f"KVS crawl failed: {e}")
        raise SystemExit(1)

    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(build_kvs_payload(records), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    ui.success(f"Scraped {len(records)} KVS providers into {out_path}. "
               f"Run `therapy ingest {out_path}` to merge them.")
