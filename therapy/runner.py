from __future__ import annotations

import random
import time
from collections.abc import Callable
from dataclasses import dataclass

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
from therapy.template import load_template, render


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
            print("No providers with an email address to contact.")
            return RunResult()
        if dry_run:
            return _run_dry(emailable)
        return _run_test(config, template, emailable[0], test_email)

    return _run_live(config, template, all_providers, limit, confirm)


def _run_dry(providers: list[Provider]) -> RunResult:
    """Simulate only: print each recipient and its salutation. No SMTP, no DB."""
    result = RunResult()
    total = len(providers)
    for i, provider in enumerate(providers, 1):
        try:
            anrede = provider.salutation
        except ValueError as e:
            print(f"[{i:03d}/{total:03d}] WOULD FAIL → {provider.email} ({provider.name}): {e}")
            result.failed += 1
            continue
        print(f"[{i:03d}/{total:03d}] DRY-RUN → {provider.email} ({provider.name})")
        print(f"           Anrede: {anrede}")
        result.sent += 1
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
        print(f"[TEST] Sent to {test_email} using provider: {provider.name}")
        result.sent = 1
    except Exception as e:
        print(f"[TEST] FAILED: {e}")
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
            print("No providers with an email address to contact.")
            return result

        if confirm is not None:
            pending = [p for p in providers if not is_sent(conn, p.email)[0]]
            already = total - len(pending)
            if not confirm(pending, already):
                print("Aborted — nothing sent.")
                return result

        smtp = connect(config)
        try:
            for i, provider in enumerate(providers, 1):
                already_sent, contacted_at = is_sent(conn, provider.email)
                if already_sent:
                    print(f"[{i:03d}/{total:03d}] SKIP   → already sent on {contacted_at}")
                    result.skipped += 1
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
                    print(f"[{i:03d}/{total:03d}] Sending → {provider.email} "
                          f"({provider.name}) ... OK ({elapsed:.1f}s)")
                    result.sent += 1
                except Exception as e:
                    record(conn, provider.email, provider.name, provider.praxis_id,
                           "failed", str(e))
                    print(f"[{i:03d}/{total:03d}] FAILED → {provider.email} — {e}")
                    result.failed += 1

                # Sleep between sends, never after the last one.
                if i != total:
                    delay = random.uniform(config.delay_min_seconds, config.delay_max_seconds)
                    if delay > 0:
                        time.sleep(delay)
        except KeyboardInterrupt:
            print("\nInterrupted.")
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
