from __future__ import annotations

import csv
import random
import smtplib
import time
from dataclasses import dataclass, field

from outreach.config import Config
from outreach.db import init_db, is_sent, record
from outreach.mailer import connect, send_with_retry
from outreach.template import load_template, render


@dataclass
class RunResult:
    sent: int = 0
    failed: int = 0
    skipped: int = 0


def load_providers(csv_path: str) -> list[dict]:
    """Load providers with a non-empty email, sorted by praxis_id ascending."""
    with open(csv_path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    rows = [r for r in rows if r.get("email", "").strip()]
    rows.sort(key=lambda r: int(r["praxis_id"]))
    return rows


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

    # --dry-run: simulate only, no DB or SMTP
    if dry_run:
        for i, provider in enumerate(providers, 1):
            from outreach.template import parse_salutation
            anrede = parse_salutation(provider["name"])
            print(f"[{i:03d}/{total:03d}] DRY-RUN → {provider['email']} ({provider['name']})")
            print(f"           Anrede: {anrede}")
            result.sent += 1
        return result

    # --test-email: send one real email to override address, no DB write
    if test_email is not None:
        provider = providers[0]
        body = render(template, provider["name"])
        smtp = connect(config)
        try:
            smtp = send_with_retry(smtp, config, test_email, body)
            print(f"[TEST] Sent to {test_email} using provider: {provider['name']}")
            result.sent = 1
        except Exception as e:
            print(f"[TEST] FAILED: {e}")
            result.failed = 1
        finally:
            try:
                smtp.quit()
            except Exception:
                pass
        return result

    # Normal run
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

            body = render(template, name)
            t0 = time.monotonic()

            try:
                smtp = send_with_retry(smtp, config, email, body)
                elapsed = time.monotonic() - t0
                record(conn, praxis_id, name, email, "sent")
                print(f"[{i:03d}/{total:03d}] Sending → {email} ({name}) ... OK ({elapsed:.1f}s)")
                result.sent += 1
            except Exception as e:
                record(conn, praxis_id, name, email, "failed", str(e))
                print(f"[{i:03d}/{total:03d}] FAILED → {email} — {e}")
                result.failed += 1

            # Sleep between sends, not after the last one
            is_last = i == total
            if not is_last:
                delay = random.uniform(config.delay_min_seconds, config.delay_max_seconds)
                if delay > 0:
                    time.sleep(delay)

    except KeyboardInterrupt:
        print("\nInterrupted.")

    finally:
        try:
            smtp.quit()
        except Exception:
            pass
        conn.close()

    return result
