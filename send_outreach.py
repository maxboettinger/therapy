#!/usr/bin/env python3
"""
Entry point for the therapist outreach email sender.

Usage:
    python send_outreach.py                        # Send to all unsent providers
    python send_outreach.py --dry-run              # Preview without sending
    python send_outreach.py --test-email you@x.de  # Send first provider to your address
    python send_outreach.py --limit 3              # Send to first 3 providers only

Requires a .env file in the project root. See .env.example.
"""

import argparse
import sys

from outreach.config import load_config
from outreach.runner import run


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Send personalised outreach emails to therapist providers."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate the full run without sending any emails or writing to the DB.",
    )
    parser.add_argument(
        "--test-email",
        metavar="ADDRESS",
        help="Send the first provider's email to this address only (no DB write).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        metavar="N",
        help="Process only the first N providers (by praxis_id order).",
    )
    parser.add_argument(
        "--json",
        nargs="+",
        metavar="PATH",
        help="Provider JSON file(s) to ingest, overriding SEARCH_JSON. Pass several "
        "paginated pages to merge them (later files win on conflicting praxis_id).",
    )
    args = parser.parse_args()

    try:
        config = load_config()
    except ValueError as e:
        print(f"Configuration error: {e}", file=sys.stderr)
        print("Did you copy .env.example to .env and fill in your credentials?", file=sys.stderr)
        sys.exit(1)

    result = run(
        config,
        dry_run=args.dry_run,
        test_email=args.test_email,
        limit=args.limit,
        json_paths=args.json,
    )

    mode = "DRY RUN — " if args.dry_run else ""
    print(
        f"\n{mode}Run complete: "
        f"{result.sent} sent, {result.failed} failed, {result.skipped} skipped (already sent)"
    )

    if result.failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
