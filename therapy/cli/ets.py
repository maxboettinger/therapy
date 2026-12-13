from __future__ import annotations

import dataclasses

import click

from therapy import jsonout, ui
from therapy.cli import open_db
from therapy.config import EtsConfig
from therapy.config import load_ets_config, load_telegram_config
from therapy.ets import client
from therapy.ets.check import run_check
from therapy.ets.client import EtsError
from therapy.ets.notify import send_telegram


def with_overrides(cfg: EtsConfig, **given: object) -> EtsConfig:
    """Apply the --code/--plz/--radius options that were actually passed."""
    overrides = {k: v for k, v in given.items() if v is not None}
    return dataclasses.replace(cfg, **overrides) if overrides else cfg


def print_ets_error(prefix: str, e: EtsError) -> None:
    hint = "The Vermittlungscode may have expired." if e.status == 401 else None
    ui.print_error(f"{prefix}: {e}", hint=hint)


@click.command(name="termine")
@click.option("--db", default="data/outreach.db", envvar="OUTREACH_DB", show_default=True,
              help="SQLite database to record slots in.")
@click.option("--dry-run", is_flag=True, help="Check and print only; no DB write, no Telegram.")
@click.option("--no-notify", is_flag=True, help="Record to the DB but send no Telegram message.")
@click.option("--code", default=None, help="Override ETS_CODE (Vermittlungscode).")
@click.option("--plz", default=None, help="Override ETS_PLZ.")
@click.option("--radius", default=None, type=int, help="Override ETS_RADIUS (km).")
@jsonout.json_option
def termine(db: str, dry_run: bool, no_notify: bool,
            code: str | None, plz: str | None, radius: int | None,
            output_json: bool) -> None:
    """Check eTerminservice for available appointments for your Vermittlungscode."""
    try:
        ets_cfg = load_ets_config()
    except ValueError as e:
        ui.print_error(str(e), hint="Set ETS_CODE / ETS_PLZ / ETS_LEISTUNGEN in .env.")
        raise SystemExit(1)

    ets_cfg = with_overrides(ets_cfg, code=code, plz=plz, radius=radius)

    telegram_cfg = None
    if not dry_run and not no_notify:
        try:
            telegram_cfg = load_telegram_config()
        except ValueError as e:
            ui.print_error(str(e), hint="Set TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID, or use --no-notify.")
            raise SystemExit(1)

    try:
        with open_db(db) as conn, ui.console.status("[label]Checking eTerminservice…", spinner="dots"):
            result = run_check(
                ets_cfg, telegram_cfg, conn,
                dry_run=dry_run, notify=not no_notify,
                client=client, notifier=send_telegram,
            )
    except EtsError as e:
        print_ets_error("eTerminservice check failed", e)
        raise SystemExit(1)

    if output_json:
        jsonout.emit({
            "dry_run": dry_run,
            "status": result.status,
            "gone_count": result.gone_count,
            "notified": result.notified,
            "open_slots": [dataclasses.asdict(s) for s in result.open_slots],
            "new_slots": [dataclasses.asdict(s) for s in result.new_slots],
        })
        return
    ui.render_termine(result, dry_run=dry_run)
