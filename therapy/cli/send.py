from __future__ import annotations

import click
from rich.text import Text

from therapy import ui
from therapy.config import load_config
from therapy.models import Provider
from therapy.runner import run


def _make_confirm():
    """Build a confirm callback: show a preview table, then ask y/N."""

    def confirm(pending: list[Provider], already: int) -> bool:
        table = ui.Table(
            box=ui.box.SIMPLE_HEAVY,
            header_style="heading",
            title=f"{len(pending)} pending · {already} already contacted",
            title_style="table.title",
            expand=True,
            caption_style="table.caption",
        )
        table.add_column("Email", no_wrap=True, overflow="ellipsis", max_width=34)
        table.add_column("Name", no_wrap=True, overflow="ellipsis", max_width=24)
        table.add_column("Salutation", ratio=1)
        for p in pending:
            try:
                anrede = Text(p.salutation)
            except ValueError:
                anrede = Text("(unaddressable — will be recorded as failed)", style="warning")
            table.add_row(Text(p.email), Text(p.name), anrede)
        ui.console.print(table)
        return click.confirm(f"Send to {len(pending)} recipients now?", default=False)

    return confirm


@click.command()
@click.option("--dry-run", is_flag=True, help="Preview recipients and salutations; never send, never write the DB.")
@click.option("--test-email", metavar="ADDRESS", help="Send the first provider's email to this address only (no DB write).")
@click.option("--limit", type=int, metavar="N", help="Process only the first N providers (by praxis_id order).")
@click.option("--yes", "-y", "assume_yes", is_flag=True, help="Skip the confirmation prompt (for scripts/cron).")
@click.option("--json", "json_paths", multiple=True, metavar="PATH", help="Provider JSON page(s) to ingest, overriding SEARCH_JSON. Repeatable; later files win.")
def send(dry_run: bool, test_email: str | None, limit: int | None, assume_yes: bool, json_paths: tuple[str, ...]) -> None:
    """Send personalised outreach emails to therapist providers."""
    try:
        config = load_config()
    except ValueError as e:
        ui.print_error(
            f"Configuration error: {e}",
            "Did you copy .env.example to .env and fill in your credentials?",
        )
        raise SystemExit(1)

    # A live, unattended-or-attended send gets a confirm callback unless --yes.
    # Dry-run and test-email never prompt.
    confirm = None if (dry_run or test_email or assume_yes) else _make_confirm()

    result = run(
        config,
        dry_run=dry_run,
        test_email=test_email,
        limit=limit,
        json_paths=list(json_paths) or None,
        confirm=confirm,
    )

    mode = "DRY RUN · " if dry_run else ""
    style = "error" if result.failed else "success"
    ui.console.print(Text(
        f"{mode}Run complete: "
        f"{result.sent} sent, {result.failed} failed, {result.skipped} skipped (already sent)",
        style=style,
    ))
    if result.failed > 0:
        raise SystemExit(1)
