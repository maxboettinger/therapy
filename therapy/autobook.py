from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

from therapy import store
from therapy.config import EtsConfig, TelegramConfig
from therapy.ets import client as _client
from therapy.ets.check import booking_url, run_check
from therapy.ets.parse import Slot, slot_identity

if TYPE_CHECKING:
    from therapy.ets.check import CheckResult


@dataclass(frozen=True)
class PiResult:
    status: str                  # "SUCCESS" | "FAILED" | "ABORTED"
    detail: str
    practice: str | None
    slot: str | None
    screenshot: str | None


@dataclass(frozen=True)
class AutobookResult:
    checked: "CheckResult"
    already_booked: bool
    attempted_slot: Slot | None
    pi_result: PiResult | None
    booked: bool
    notified: bool


PiRunner = Callable[[Slot, str], PiResult]
Notifier = Callable[[TelegramConfig, str], None]


def _safe_notify(notifier: Notifier, cfg: TelegramConfig, text: str) -> bool:
    """Best-effort notify: a Telegram failure must not crash a recorded booking."""
    try:
        notifier(cfg, text)
        return True
    except Exception:
        return False


def run_autobook(
    ets_cfg: EtsConfig,
    telegram_cfg: TelegramConfig,
    conn,
    *,
    dry_run: bool,
    client=_client,
    pi_runner: PiRunner,
    notifier: Notifier,
) -> AutobookResult:
    # 1. Detect + record open/new slots (no generic "new slot" ping — we send our own).
    checked = run_check(ets_cfg, None, conn, dry_run=dry_run, notify=False, client=client)

    # 2. Book-once guard: local record OR portal /status.
    if store.is_already_booked(conn, checked.status):
        notified = False
        if not dry_run:
            notified = _safe_notify(
                notifier, telegram_cfg,
                f"ℹ️ Autobook geprüft: bereits gebucht — nichts zu tun. {checked.status}",
            )
        return AutobookResult(checked, True, None, None, False, notified)

    # 3. Nothing new -> heartbeat only, so every check reports in.
    if not checked.new_slots:
        notified = False
        if not dry_run:
            notified = _safe_notify(
                notifier, telegram_cfg,
                f"🔍 Autobook geprüft: keine neuen Termine "
                f"({len(checked.open_slots)} offen). {checked.status}",
            )
        return AutobookResult(checked, False, None, None, False, notified)

    slot = checked.new_slots[0]

    # 4. dry-run: report the would-be slot; invoke neither pi nor Telegram; write nothing.
    if dry_run:
        return AutobookResult(checked, False, slot, None, False, False)

    url = booking_url(ets_cfg)
    _safe_notify(notifier, telegram_cfg,
                 f"🤖 Termin gefunden bei {slot.praxis_name} ({slot.slot_datetime or '?'}) "
                 f"— buche automatisch…")

    try:
        pi_result = pi_runner(slot, url)
    except Exception as e:
        pi_result = PiResult("FAILED", f"pi runner crashed: {e}", None, None, None)

    if pi_result.status == "SUCCESS":
        store.record_ets_booking(
            conn, slot_uid=slot_identity(slot), praxis_name=slot.praxis_name,
            slot_datetime=slot.slot_datetime, detail=pi_result.detail,
            screenshot_path=pi_result.screenshot,
            raw_json=json.dumps(slot.raw, ensure_ascii=False),
        )
        notified = _safe_notify(notifier, telegram_cfg,
                                f"✅ Termin gebucht: {pi_result.practice or slot.praxis_name} "
                                f"— {pi_result.slot or slot.slot_datetime or '?'}")
        return AutobookResult(checked, False, slot, pi_result, True, notified)

    notified = _safe_notify(notifier, telegram_cfg,
                            f"❌ Auto-Buchung fehlgeschlagen ({pi_result.status}: {pi_result.detail}). "
                            f"Bitte manuell buchen: {url}")
    return AutobookResult(checked, False, slot, pi_result, False, notified)
