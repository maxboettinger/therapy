#!/usr/bin/env bash
# Unload and remove the auto-booker LaunchAgent. Leaves logs and the DB untouched.
set -euo pipefail

LABEL="com.therapy.autobook"
UID_NUM="$(id -u)"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"

launchctl bootout "gui/$UID_NUM/$LABEL" 2>/dev/null || true
rm -f "$PLIST"
echo "• removed $LABEL (plist deleted, service booted out)"
echo "  logs, DB and .env are left in place."
