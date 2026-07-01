# automations/ — eTerminservice auto-booker cron

`autobook.sh` is the cron entrypoint. It cd's to the project root, adds `uv`/`pi` to PATH,
takes a single-instance lock, and runs `uv run therapy autobook`, appending to
`logs/autobook-YYYY-MM-DD.log`.

## Install the cron job (macOS)

```bash
crontab -e
# add:
*/30 * * * * /Users/max/github/therapy/automations/autobook.sh
```

macOS note: cron needs Full Disk Access (System Settings → Privacy & Security) to run under
launchd, and `pi`'s provider credentials must be reachable from cron — put them in pi's own
config (`~/.pi`) or export them in `autobook.sh`, since cron does not load your shell profile.

## Enable / disable

- Pause without touching crontab: `touch automations/.disabled` (wrapper exits immediately).
- Resume: `rm automations/.disabled`.
- Or set `AUTOBOOK_ENABLED=false` in `.env`.

## After a booking

A successful booking is recorded in the `ets_bookings` table, which permanently disarms the
booker (it will skip on every future run). To re-arm for a new code, delete that row.

## Logs & artifacts (gitignored)

`logs/` holds per-day run logs, the rendered pi prompt, pi's transcript, its result JSON, and
the confirmation screenshot. These may contain personal data — never commit them.

## Stale lock

If a run is killed uncleanly the lock dir may remain. Clear it with `rmdir automations/.lock`.

## Try it safely

```bash
uv run therapy autobook --dry-run   # detect + show the would-be slot; no pi, no DB write
```
