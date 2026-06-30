from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable

from therapy.config import TelegramConfig
from therapy.ets.client import EtsError
from therapy.ets.parse import Slot

Sender = Callable[[str, bytes], bytes]


def format_slots_message(slots: list[Slot], *, status: str, booking_url: str) -> str:
    lines = [f"🩺 {len(slots)} Therapie-Termin(e) verfügbar!", ""]
    for s in slots:
        when = s.slot_datetime or "Zeit unbekannt"
        lines.append(f"• {s.praxis_name} — {when}")
    lines += ["", status, "", f"Buchen: {booking_url}"]
    return "\n".join(lines)


def _default_sender(url: str, data: bytes) -> bytes:
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read()
    except urllib.error.URLError as e:
        raise EtsError(f"Telegram request failed: {e}") from e


def send_telegram(cfg: TelegramConfig, text: str, *, sender: Sender | None = None) -> None:
    sender = sender or _default_sender
    url = f"https://api.telegram.org/bot{cfg.bot_token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": cfg.chat_id, "text": text}).encode()
    raw = sender(url, data)
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as e:
        raise EtsError(f"Telegram returned non-JSON: {e}") from e
    if not payload.get("ok"):
        raise EtsError(f"Telegram error: {payload.get('description', 'unknown')}")
