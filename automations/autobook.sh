#!/usr/bin/env bash
# Scheduler entrypoint for the eTerminservice auto-booker. Driven by the launchd
# LaunchAgent installed via automations/install.sh (every 30 min). Also safe to run by hand.
set -euo pipefail

# Resolve project root (this script lives in automations/).
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Cron has a minimal PATH: add uv and pi (bun) locations.
export PATH="$HOME/.bun/bin:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

# Kill-switch: create automations/.disabled to pause without editing crontab.
[ -f automations/.disabled ] && exit 0

mkdir -p automations/logs
LOG="automations/logs/autobook-$(date +%F).log"

# Portable single-instance lock (macOS has no flock): mkdir is atomic.
LOCK="automations/.lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  echo "$(date '+%F %T') another run holds the lock; skipping" >> "$LOG"
  exit 0
fi
trap 'rmdir "$LOCK"' EXIT

echo "$(date '+%F %T') autobook start" >> "$LOG"
uv run therapy autobook >> "$LOG" 2>&1
echo "$(date '+%F %T') autobook end" >> "$LOG"
