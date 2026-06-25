from __future__ import annotations

import csv
import random
import time
from dataclasses import dataclass

from outreach.config import Config
from outreach.db import init_db, is_sent, record
from outreach.mailer import connect, send_with_retry
from outreach.template import load_template, parse_salutation, render

# A provider is a CSV row; every value arrives as a string.
Provider = dict[str, str]


@dataclass
class RunResult:
    sent: int = 0
    failed: int = 0
    skipped: int = 0


def load_providers(csv_path: str) -> list[Provider]:
    """Load providers eligible for outreach: a non-empty email, deduplicated by
    email address, sorted by praxis_id ascending.

    Several 116117 listings can share one practice inbox (e.g. several therapists
    in a Gemeinschaftspraxis / MVZ, each a separate praxis_id). Keeping every
    listing would send several near-identical emails to the same address, so we
    keep only the first listing (lowest praxis_id) per distinct email and drop the
    rest. Sorting before the dedup makes the kept representative deterministic, so
    re-runs always re-select the same row and the praxis_id-keyed contact log stays
    idempotent. Emails are compared case-insensitively.
    """
    with open(csv_path, encoding="utf-8-sig") as f:
        rows: list[Provider] = list(csv.DictReader(f))
    rows = [r for r in rows if r.get("email", "").strip()]
    rows.sort(key=lambda r: int(r["praxis_id"]))

    seen: set[str] = set()
    unique: list[Provider] = []
    for r in rows:
        key = r["email"].strip().lower()
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique


def run(
    config: Config,
    dry_run: bool = False,
    test_email: str | None = None,
    limit: int | None = None,
) -> RunResult:
    template = load_template(config.email_template)
    providers = load_providers(config.providers_csv)

    if limit is not None:
        providers = providers[:limit]

    total = len(providers)
    result = RunResult()

    if not providers:
        print("No providers with an email address to contact.")
        return result

    if dry_run:
        return _run_dry(providers, total, result)
    if test_email is not None:
        return _run_test(config, template, providers[0], test_email, result)
    return _run_live(config, template, providers, total, result)


def _run_dry(providers: list[Provider], total: int, result: RunResult) -> RunResult:
    """Simulate only: print each recipient and its salutation. No SMTP, no DB."""
    for i, provider in enumerate(providers, 1):
        try:
            anrede = parse_salutation(provider["name"])
        except ValueError as e:
            print(f"[{i:03d}/{total:03d}] WOULD FAIL → {provider['email']} ({provider['name']}): {e}")
            result.failed += 1
            continue
        print(f"[{i:03d}/{total:03d}] DRY-RUN → {provider['email']} ({provider['name']})")
        print(f"           Anrede: {anrede}")
        result.sent += 1
    return result


def _run_test(
    config: Config,
    template: str,
    provider: Provider,
    test_email: str,
    result: RunResult,
) -> RunResult:
    """Send the first provider's rendered body to an override address. No DB write."""
    smtp = connect(config)
    try:
        body = render(template, provider["name"])
        smtp = send_with_retry(smtp, config, test_email, body)
        print(f"[TEST] Sent to {test_email} using provider: {provider['name']}")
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
    providers: list[Provider],
    total: int,
    result: RunResult,
) -> RunResult:
    """Send to every unsent provider, recording each outcome for resumability."""
    conn = init_db(config.contact_log_db)
    smtp = connect(config)

    try:
        for i, provider in enumerate(providers, 1):
            praxis_id = int(provider["praxis_id"])
            name = provider["name"]
            email = provider["email"]

            already_sent, contacted_at = is_sent(conn, praxis_id)
            if already_sent:
                print(f"[{i:03d}/{total:03d}] SKIP   → already sent on {contacted_at}")
                result.skipped += 1
                continue

            t0 = time.monotonic()
            try:
                # render() inside the try so an unparseable name is recorded as a
                # per-provider failure rather than aborting the whole batch.
                body = render(template, name)
                smtp = send_with_retry(smtp, config, email, body)
                elapsed = time.monotonic() - t0
                record(conn, praxis_id, name, email, "sent")
                print(f"[{i:03d}/{total:03d}] Sending → {email} ({name}) ... OK ({elapsed:.1f}s)")
                result.sent += 1
            except Exception as e:
                record(conn, praxis_id, name, email, "failed", str(e))
                print(f"[{i:03d}/{total:03d}] FAILED → {email} — {e}")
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
        conn.close()

    return result


def _close_quietly(smtp) -> None:
    """Close an SMTP connection, ignoring errors from an already-dead socket."""
    try:
        smtp.quit()
    except Exception:
        pass
