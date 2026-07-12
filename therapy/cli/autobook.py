from __future__ import annotations

import dataclasses
import functools
import os

import click

from therapy import jsonout, ui
from therapy.autobook import run_autobook
from therapy.config import load_ets_config, load_patient_config, load_telegram_config
from therapy.ets import client
from therapy.ets.client import EtsError
from therapy.ets.notify import send_telegram
from therapy.pi_agent import run_pi
from therapy.store import init_db

DEFAULT_DB = "data/outreach.db"
DEFAULT_TEMPLATE = "automations/book_prompt.md"
DEFAULT_LOG_DIR = "automations/logs"


@click.command(name="autobook")
@click.option("--db", default=DEFAULT_DB, envvar="OUTREACH_DB", show_default=True,
              help="SQLite database to record bookings in.")
@click.option("--dry-run", is_flag=True,
              help="Detect only; print the would-be slot, no pi, no DB write.")
@click.option("--code", default=None, help="Override ETS_CODE (Vermittlungscode).")
@click.option("--plz", default=None, help="Override ETS_PLZ.")
@click.option("--radius", default=None, type=int, help="Override ETS_RADIUS (km).")
@jsonout.json_option
def autobook(db: str, dry_run: bool,
             code: str | None, plz: str | None, radius: int | None,
             output_json: bool) -> None:
    """Auto-book the first new eTerminservice slot via the pi agent."""
    if os.getenv("AUTOBOOK_ENABLED", "true").lower() in ("0", "false", "no"):
        if output_json:
            jsonout.emit({"disabled": True})
            return
        ui.info("autobook is disabled (AUTOBOOK_ENABLED=false).")
        return

    try:
        ets_cfg = load_ets_config()
        patient = load_patient_config()
        telegram_cfg = load_telegram_config()
        pi_timeout_raw = os.getenv("PI_TIMEOUT_SECONDS", "600")
        try:
            pi_timeout = int(pi_timeout_raw)
        except ValueError:
            raise ValueError(
                f"PI_TIMEOUT_SECONDS must be a number, got: {pi_timeout_raw!r}"
            )
    except ValueError as e:
        ui.print_error(str(e), hint="Set the ETS_*, PATIENT_*, and TELEGRAM_* vars in .env.")
        raise SystemExit(1)

    overrides = {k: v for k, v in {"code": code, "plz": plz, "radius": radius}.items()
                 if v is not None}
    if overrides:
        ets_cfg = dataclasses.replace(ets_cfg, **overrides)

    pi_runner = functools.partial(
        run_pi, patient=patient,
        template_path=DEFAULT_TEMPLATE, log_dir=DEFAULT_LOG_DIR,
        cmd=os.getenv("PI_COMMAND", "pi"),
        timeout=pi_timeout,
    )

    conn = init_db(db)
    try:
        with ui.console.status("[label]Prüfe eTerminservice…", spinner="dots"):
            result = run_autobook(
                ets_cfg, telegram_cfg, conn,
                dry_run=dry_run, client=client,
                pi_runner=pi_runner, notifier=send_telegram,
            )
    except EtsError as e:
        hint = "The Vermittlungscode may have expired." if e.status == 401 else None
        ui.print_error(f"autobook failed: {e}", hint=hint)
        raise SystemExit(1)
    finally:
        conn.close()

    if output_json:
        slot = result.attempted_slot
        pi = result.pi_result
        jsonout.emit({
            "dry_run": dry_run,
            "already_booked": result.already_booked,
            "booked": result.booked,
            "notified": result.notified,
            "attempted_slot": dataclasses.asdict(slot) if slot else None,
            "pi_result": dataclasses.asdict(pi) if pi else None,
        })
        return
    ui.render_autobook(result, dry_run=dry_run)
