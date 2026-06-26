---
name: therapy-cli-send-guard
description: The send-safety invariant in therapy/runner.py — how live sends are gated and why confirm=None must stay behaviorally inert
metadata:
  type: project
---

`therapy send` is the only command that can email real people; its safety rests on an invariant that any future change must preserve.

**The invariant:** in `therapy/runner.py::_run_live`, the confirmation gate is purely additive — `if confirm is not None:` wraps the pending-preview + abort. When `confirm is None`, the live loop is byte-identical to the pre-CLI-branch `outreach/runner.py`. Verified by diff during the feat/therapy-cli final review: the only runner changes were the `Callable` import, threading `confirm` through, and that one additive block.

**How the CLI wires it (`therapy/cli/send.py`):** `confirm = None if (dry_run or test_email or assume_yes) else _make_confirm()`. So a live send without `--yes` always gets a prompt callback that defaults to N (`click.confirm(..., default=False)`); `--dry-run`/`--test-email` route through `run()` branches that never open SMTP and never touch the DB; `--yes` is the only non-interactive live path.

**Why:** real outreach to real people (see CLAUDE.md). A declined prompt must send nothing and write nothing.

**How to apply:** if you touch `run()`/`_run_live`/`send.py`, re-verify that `confirm=None` leaves behavior unchanged and that no new code path can send on dry-run/test-email. The CLI-layer tests assert the kwargs handed to `run()` (confirm None vs callable), not the send itself — keep those load-bearing.
