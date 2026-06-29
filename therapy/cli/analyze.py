from __future__ import annotations

import click
from rich.text import Text

from therapy import ui

# Aliased: the Click command below is named `analyze`, so the analysis function is
# imported under a distinct name to avoid the command shadowing it at call time.
from therapy.analysis import ResponseAnalysis, analyze as analyze_one, build_client
from therapy.availability import render_phone_times, slots_from_analysis
from therapy.config import load_analysis_config
from therapy.store import (
    analyzed_responses, init_db, provider_uid_for_response, replace_availability,
    store_analysis, unanalyzed_responses,
)


def analyze_pending(
    conn,
    client,
    model: str,
    *,
    limit: int | None,
    dry_run: bool,
    reanalyze: bool = False,
) -> tuple[int, int]:
    """Analyze unanalyzed responses. Returns (analyzed, failed). Per-row errors don't abort."""
    rows = analyzed_responses(conn, limit=limit) if reanalyze else unanalyzed_responses(conn, limit=limit)
    if not rows:
        ui.info("No analyzed responses to re-analyze." if reanalyze else "No unanalyzed responses.")
        return 0, 0
    analyzed = failed = 0
    progress = ui.make_progress()
    with progress:
        task = progress.add_task("Analyzing replies", total=len(rows))
        for row in rows:
            try:
                res: ResponseAnalysis = analyze_one(client, model, row["body_text"])
            except Exception as e:  # network/validation — record nothing, continue
                progress.console.print(
                    Text(f"  ✗ id={row['id']} ({row['from_addr']}): {e}", style="error")
                )
                failed += 1
                progress.advance(task)
                continue
            line = Text("  ")
            line.append(f"{res.outcome:<20}", style=ui.OUTCOME_STYLES.get(res.outcome, "info"))
            line.append(f"{row['from_addr']}  ", style="label")
            line.append(res.summary, style="muted")
            progress.console.print(line)
            progress.advance(task)
            if not dry_run:
                slots = slots_from_analysis(res.availability)
                store_analysis(
                    conn, row["id"], model=model,
                    analysis_json=res.model_dump_json(),
                    outcome=res.outcome, accepting_new_patients=res.accepting_new_patients,
                    appointment_offered=res.appointment_offered, contact_method=res.contact_method,
                    phone_number=res.phone_number,
                    phone_call_times=render_phone_times(slots) or None,
                    waitlist=res.waitlist, waitlist_estimate=res.waitlist_estimate,
                    decline_reason=res.decline_reason, requires_action=res.requires_action,
                    next_step=res.next_step, language=res.language, summary=res.summary,
                    relevant_excerpt=res.relevant_excerpt, confidence=res.confidence,
                )
                uid = provider_uid_for_response(conn, row)
                if uid:
                    # reply availability is keyed per (provider, 'email_reply'), so the
                    # most-recently-analyzed reply's times replace earlier ones for that
                    # provider (newest-wins).
                    replace_availability(conn, uid, "email_reply", slots)
            analyzed += 1
    return analyzed, failed


_DB = dict(default="data/outreach.db", envvar="OUTREACH_DB", show_default=True, help="SQLite database path.")


@click.command()
@click.option("--db", **_DB)
@click.option("--limit", type=int, metavar="N", help="Analyze at most N responses.")
@click.option("--dry-run", is_flag=True, help="Call the LLM and print results, but do not write the DB.")
@click.option("--reanalyze", is_flag=True, help="Re-run the LLM over already-analyzed replies.")
def analyze(db: str, limit: int | None, dry_run: bool, reanalyze: bool) -> None:  # noqa: F811 - Click command shadows import intentionally
    """Analyze stored therapist replies with an LLM (OpenRouter) into structured fields."""
    try:
        config = load_analysis_config()
    except ValueError as e:
        ui.print_error(
            f"Configuration error: {e}",
            "Did you set OPENROUTER_API_KEY and OPENROUTER_MODEL in your .env?",
        )
        raise SystemExit(1)

    conn = init_db(db)
    try:
        client = build_client(config)
        analyzed, failed = analyze_pending(
            conn, client, config.openrouter_model, limit=limit, dry_run=dry_run, reanalyze=reanalyze,
        )
    finally:
        conn.close()

    mode = "DRY RUN · " if dry_run else ""
    style = "warning" if failed else "success"
    ui.console.print(Text(f"{mode}Analysis complete: {analyzed} analyzed, {failed} failed", style=style))
    if failed > 0 and analyzed == 0:
        raise SystemExit(1)
