from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from rich.text import Text

from therapy import ui
from therapy.config import Config
from therapy.ingest import load_providers
from therapy.mailer import connect, send_with_retry
from therapy.models import Provider
from therapy.store import (
    emailable_providers,
    init_db,
    is_sent,
    record,
    select_emailable,
    upsert_providers,
)


def load_template(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def render(template: str, salutation: str) -> str:
    """Substitute the ``{anrede}`` placeholder with a ready-made salutation.

    The salutation is produced upstream from structured provider fields
    (``Provider.salutation``), so this stays a pure string substitution with no parsing.
    """
    return template.replace("{anrede}", salutation)


@dataclass
class RunResult:
    sent: int = 0
    failed: int = 0
    skipped: int = 0


def run(
    config: Config,
    dry_run: bool = False,
    test_email: str | None = None,
    limit: int | None = None,
    json_paths: list[str] | None = None,
    confirm: Callable[[list[Provider], int], bool] | None = None,
) -> RunResult:
    """Ingest provider JSON and send outreach, branching on mode.

    ``--dry-run`` and ``--test-email`` work purely in memory and never touch the database;
    only a live run syncs the provider catalogue and records sends. The contact log is the
    single source of truth for "already contacted", so the live run is idempotent/resumable.
    """
    template = load_template(config.email_template)
    paths = json_paths or [config.search_json]
    all_providers = load_providers(*paths)

    if dry_run or test_email is not None:
        emailable = select_emailable(all_providers)
        if limit is not None:
            emailable = emailable[:limit]
        if not emailable:
            ui.info("No providers with an email address to contact.")
            return RunResult()
        if dry_run:
            return _run_dry(emailable)
        return _run_test(config, template, emailable[0], test_email)

    return _run_live(config, template, all_providers, limit, confirm)


def _run_dry(providers: list[Provider]) -> RunResult:
    """Simulate only: tabulate each recipient and its salutation. No SMTP, no DB."""
    result = RunResult()
    table = ui.Table(
        box=ui.box.SIMPLE_HEAVY,
        header_style="heading",
        title="dry run · no email sent, DB untouched",
        title_style="table.title",
        expand=True,
        caption_style="table.caption",
    )
    table.add_column("#", style="muted", justify="right", no_wrap=True)
    table.add_column("Email", no_wrap=True, overflow="ellipsis", max_width=34)
    table.add_column("Name", no_wrap=True, overflow="ellipsis", max_width=24)
    table.add_column("Salutation", ratio=1)
    for i, provider in enumerate(providers, 1):
        try:
            anrede = Text(provider.salutation)
        except ValueError as e:
            table.add_row(
                str(i), Text(provider.email), Text(provider.name),
                Text(f"WOULD FAIL — {e}", style="status.failed"),
            )
            result.failed += 1
            continue
        table.add_row(str(i), Text(provider.email), Text(provider.name), anrede)
        result.sent += 1
    table.caption = f"{result.sent} would send · {result.failed} would fail"
    ui.console.print(table)
    return result


def _run_test(
    config: Config,
    template: str,
    provider: Provider,
    test_email: str,
) -> RunResult:
    """Send the first provider's rendered body to an override address. No DB write."""
    result = RunResult()
    smtp = connect(config)
    try:
        body = render(template, provider.salutation)
        smtp, _ = send_with_retry(smtp, config, test_email, body)
        ui.success(f"[TEST] Sent to {test_email} using provider: {provider.name}")
        result.sent = 1
    except Exception as e:
        ui.print_error(f"[TEST] FAILED: {e}")
        result.failed = 1
    finally:
        _close_quietly(smtp)
    return result


def _run_live(
    config: Config,
    template: str,
    all_providers: list[Provider],
    limit: int | None,
    confirm: Callable[[list[Provider], int], bool] | None = None,
) -> RunResult:
    """Sync the catalogue, then send to every unsent provider, recording each outcome."""
    result = RunResult()
    conn = init_db(config.outreach_db)
    try:
        upsert_providers(conn, all_providers)
        providers = emailable_providers(conn)
        if limit is not None:
            providers = providers[:limit]
        total = len(providers)

        if not providers:
            ui.info("No providers with an email address to contact.")
            return result

        if confirm is not None:
            pending = [p for p in providers if not is_sent(conn, p.email)[0]]
            already = total - len(pending)
            if not confirm(pending, already):
                ui.console.print(Text("Aborted — nothing sent.", style="warning"))
                return result

        smtp = connect(config)
        progress = ui.make_send_progress()
        try:
            with progress:
                task = progress.add_task("Sending outreach", total=total)
                for i, provider in enumerate(providers, 1):
                    already_sent, contacted_at = is_sent(conn, provider.email)
                    if already_sent:
                        progress.console.print(Text(
                            f"⏭  {provider.email} — already sent on {contacted_at}",
                            style="status.skip",
                        ))
                        result.skipped += 1
                        progress.advance(task)
                        continue

                    t0 = time.monotonic()
                    try:
                        # salutation + render inside the try so an unaddressable provider is
                        # recorded as a per-provider failure rather than aborting the batch.
                        body = render(template, provider.salutation)
                        smtp, message_id = send_with_retry(smtp, config, provider.email, body)
                        elapsed = time.monotonic() - t0
                        record(conn, provider.email, provider.name, provider.praxis_id,
                               "sent", sent_message_id=message_id)
                        line = Text("✓ ", style="status.sent")
                        line.append(provider.email, style="label")
                        line.append(f"  {provider.name}  ", style="default")
                        line.append(f"({elapsed:.1f}s)", style="muted")
                        progress.console.print(line)
                        result.sent += 1
                    except Exception as e:
                        record(conn, provider.email, provider.name, provider.praxis_id,
                               "failed", str(e))
                        progress.console.print(Text(
                            f"✗ {provider.email} — {e}", style="status.failed"
                        ))
                        result.failed += 1
                    finally:
                        progress.advance(task)

                    # Sleep between sends, never after the last one.
                    if i != total:
                        delay = random.uniform(config.delay_min_seconds, config.delay_max_seconds)
                        if delay > 0:
                            time.sleep(delay)
        except KeyboardInterrupt:
            ui.console.print(Text("\nInterrupted.", style="warning"))
        finally:
            _close_quietly(smtp)
    finally:
        conn.close()

    return result


def _close_quietly(smtp) -> None:
    """Close an SMTP connection, ignoring errors from an already-dead socket."""
    try:
        smtp.quit()
    except Exception:
        pass
