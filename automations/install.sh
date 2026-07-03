#!/usr/bin/env bash
# Install the eTerminservice auto-booker as a macOS launchd LaunchAgent.
#
# Why launchd instead of cron: on modern macOS (Ventura+) cron is deprecated and
# sandboxed — it needs Full Disk Access manually granted to /usr/sbin/cron just to
# read this repo, and it runs with a minimal PATH. A per-user LaunchAgent runs inside
# your logged-in GUI session with your own TCC/Full Disk Access grants, sets PATH
# explicitly, and writes logs to a directory we guarantee exists. Idempotent: safe to
# re-run to pick up path or schedule changes.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LABEL="com.therapy.autobook"
UID_NUM="$(id -u)"
AGENTS_DIR="$HOME/Library/LaunchAgents"
PLIST="$AGENTS_DIR/$LABEL.plist"
INTERVAL="${AUTOBOOK_INTERVAL_SECONDS:-1800}"   # default: every 30 min

# launchd opens StandardOutPath/StandardErrorPath BEFORE the job runs and will NOT
# create the parent dir — the exact gotcha that silently broke the old cron redirect.
# Guarantee it exists here.
mkdir -p "$ROOT/automations/logs"
mkdir -p "$AGENTS_DIR"

# Migrate away from the old (broken) cron entry so we don't double-run.
# Note: grep exits 1 when it filters out the only line, so guard with `|| true`
# to avoid tripping `set -e`/`pipefail` when autobook.sh was the sole crontab entry.
existing_cron="$(crontab -l 2>/dev/null || true)"
if printf '%s\n' "$existing_cron" | grep -q 'automations/autobook.sh'; then
  printf '%s\n' "$existing_cron" | grep -v 'automations/autobook.sh' | crontab - || true
  echo "• removed legacy cron entry for autobook.sh"
fi

cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>$LABEL</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>$ROOT/automations/autobook.sh</string>
  </array>
  <key>StartInterval</key>
  <integer>$INTERVAL</integer>
  <key>RunAtLoad</key>
  <true/>
  <key>ProcessType</key>
  <string>Background</string>
  <key>StandardOutPath</key>
  <string>$ROOT/automations/logs/launchd.out.log</string>
  <key>StandardErrorPath</key>
  <string>$ROOT/automations/logs/launchd.err.log</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>PATH</key>
    <string>$HOME/.bun/bin:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string>
  </dict>
</dict>
</plist>
PLIST
echo "• wrote $PLIST"

# Reload cleanly with the modern launchctl API (load/unload are deprecated).
launchctl bootout "gui/$UID_NUM/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$UID_NUM" "$PLIST"
launchctl enable "gui/$UID_NUM/$LABEL"
echo "• bootstrapped gui/$UID_NUM/$LABEL (RunAtLoad fires one run now; then every ${INTERVAL}s)"
echo
echo "Verify:   launchctl print gui/$UID_NUM/$LABEL | grep -E 'state|last exit'"
echo "Logs:     tail -f $ROOT/automations/logs/autobook-\$(date +%F).log"
echo "Pause:    touch $ROOT/automations/.disabled   (wrapper exits immediately)"
echo "Remove:   $ROOT/automations/uninstall.sh"
