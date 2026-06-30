from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

from therapy import store
from therapy.config import EtsConfig, TelegramConfig
from therapy.ets import client
from therapy.ets import notify as _notify
from therapy.ets.notify import format_slots_message as _format
from therapy.ets.parse import Slot, extract_slots, slot_identity

Notifier = Callable[[TelegramConfig, str], None]


@dataclass(frozen=True)
class CheckResult:
    open_slots: list[Slot]
    new_slots: list[Slot]
    gone_count: int
    status: str
    notified: bool


def booking_url(cfg: EtsConfig) -> str:
    return (
        "https://www.eterminservice.de/terminservice/suche/"
        f"{cfg.code}/{cfg.plz}/{cfg.leistungen}"
    )


def run_check(
    ets_cfg: EtsConfig,
    telegram_cfg: TelegramConfig,
    conn,
    *,
    dry_run: bool,
    notify: bool,
    client=client,
    notifier: Notifier | None = None,
) -> CheckResult:
    notifier = notifier or _notify.send_telegram
    client.login(ets_cfg)  # validate the code; raises EtsError on rejection
    response = client.search(ets_cfg)
    status_text = client.status(ets_cfg)

    slots = extract_slots(response)
    open_uids = {slot_identity(s) for s in slots}

    if dry_run:
        # Report what we found; touch neither the DB nor Telegram.
        return CheckResult(open_slots=slots, new_slots=slots, gone_count=0,
                           status=status_text, notified=False)

    new_slots: list[Slot] = []
    for s in slots:
        uid = slot_identity(s)
        is_new = store.upsert_ets_slot(
            conn, slot_uid=uid, praxis_name=s.praxis_name, bsnr=s.bsnr,
            slot_datetime=s.slot_datetime, termin_typ=s.termin_typ,
            raw_json=json.dumps(s.raw, ensure_ascii=False),
        )
        if is_new:
            new_slots.append(s)
    gone_count = store.mark_ets_slots_gone(conn, open_uids)

    unnotified_uids = {r["slot_uid"] for r in store.select_unnotified_open_ets_slots(conn)}
    to_notify = [s for s in slots if slot_identity(s) in unnotified_uids]

    did_notify = False
    if notify and to_notify:
        text = _format(to_notify, status=status_text, booking_url=booking_url(ets_cfg))
        notifier(telegram_cfg, text)   # may raise EtsError; slots already stored, notified_at stays NULL
        for s in to_notify:
            store.mark_ets_slot_notified(conn, slot_identity(s))
        did_notify = True

    return CheckResult(open_slots=slots, new_slots=new_slots, gone_count=gone_count,
                       status=status_text, notified=did_notify)
