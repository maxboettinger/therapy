# automations/ — eTerminservice auto-booker (launchd)

`autobook.sh` is the scheduler entrypoint. It cd's to the project root, adds `uv`/`pi` to
PATH, takes a single-instance lock, and runs `uv run therapy autobook`, appending to
`logs/autobook-YYYY-MM-DD.log`. Quiet runs (no new slots, or already booked) send no
Telegram message; only a found slot pings — 🤖 when booking starts, then ✅/❌ with the result.

## Install (macOS — launchd LaunchAgent)

```bash
automations/install.sh
```

This is the supported path. It generates `~/Library/LaunchAgents/com.therapy.autobook.plist`
(runs every 30 min via `StartInterval`, `RunAtLoad` fires one run immediately), ensures the
`logs/` dir exists, removes any legacy cron entry, and loads the agent with the modern
`launchctl bootstrap` API. Re-run it any time to pick up changes. Override the interval with
`AUTOBOOK_INTERVAL_SECONDS=900 automations/install.sh`.

### Why launchd, not cron

On modern macOS cron is deprecated and sandboxed: it needs Full Disk Access manually granted
to `/usr/sbin/cron` just to read this repo, and it runs with a minimal `PATH` that can't find
`uv` (`~/.local/bin`) or `pi` (`~/.bun/bin`). A per-user LaunchAgent runs inside your
logged-in session with your own TCC/Full Disk Access grants, sets `PATH` explicitly, and
writes its logs to a directory the installer guarantees exists.

> The old cron setup silently never ran: it redirected output to `logs/cron.log`, but cron
> opens that redirect *before* the script's own `mkdir -p logs`, so a missing `logs/` dir
> made every invocation fail before doing anything. Committing `logs/.gitkeep` and moving to
> launchd removes that failure mode.

## Enable / disable

- Pause without touching launchd: `touch automations/.disabled` (wrapper exits immediately).
- Resume: `rm automations/.disabled`.
- Or set `AUTOBOOK_ENABLED=false` in `.env`.
- Remove the agent entirely: `automations/uninstall.sh`.

## Verify it's working

```bash
launchctl print gui/$(id -u)/com.therapy.autobook | grep -E 'state|last exit'
tail -f automations/logs/autobook-$(date +%F).log     # per-run app log
cat automations/logs/launchd.err.log                  # launchd-level errors
```

Runs are silent on Telegram unless a slot is found, so check the log file (a new dated log
entry appears within a minute of install via `RunAtLoad`, then every 30 min).

## After a booking

A successful booking is recorded in the `ets_bookings` table, which permanently disarms the
booker (the single-use Vermittlungscode is spent). To re-arm for a new code, delete that row.

## Logs & artifacts (gitignored)

`logs/` holds per-day run logs, the launchd stdout/stderr, the rendered pi prompt, pi's
transcript and result JSON, and the confirmation screenshot. These may contain personal data
— never commit them (only the empty `.gitkeep` is tracked).

## Stale lock

If a run is killed uncleanly the lock dir may remain. Clear it with `rmdir automations/.lock`.

## Try it safely

```bash
uv run therapy autobook --dry-run   # detect + show the would-be slot; no pi, no DB write
```
