from __future__ import annotations

import json
from urllib.parse import parse_qs, urlparse

import pytest

from therapy.config import TelegramConfig
from therapy.ets import notify
from therapy.ets.client import EtsError
from therapy.ets.parse import Slot

CFG = TelegramConfig(bot_token="123:abc", chat_id="999")
SLOTS = [
    Slot("Praxis Mueller", "722211100", "2026-07-02T10:00:00", "PRAESENZTERMIN", {}),
    Slot("Praxis Schmidt", "722211200", "2026-07-04T09:00:00", "PRAESENZTERMIN", {}),
]


def test_message_lists_count_practices_and_url():
    msg = notify.format_slots_message(
        SLOTS, status="Bis zum 06.07.2026 ...", booking_url="https://book/here"
    )
    assert "2" in msg
    assert "Praxis Mueller" in msg
    assert "2026-07-02" in msg
    assert "https://book/here" in msg
    assert "Bis zum 06.07.2026" in msg


def test_send_telegram_posts_to_api_and_succeeds():
    captured = {}

    def fake_sender(url, data):
        captured["url"] = url
        captured["data"] = data
        return json.dumps({"ok": True, "result": {}}).encode()

    notify.send_telegram(CFG, "hello", sender=fake_sender)
    assert captured["url"] == "https://api.telegram.org/bot123:abc/sendMessage"
    fields = parse_qs(captured["data"].decode())
    assert fields["chat_id"] == ["999"]
    assert fields["text"] == ["hello"]


def test_send_telegram_raises_on_api_error():
    def fake_sender(url, data):
        return json.dumps({"ok": False, "description": "chat not found"}).encode()

    with pytest.raises(EtsError, match="chat not found"):
        notify.send_telegram(CFG, "hello", sender=fake_sender)
