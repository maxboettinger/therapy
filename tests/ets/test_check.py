from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from therapy import store
from therapy.config import EtsConfig, TelegramConfig
from therapy.ets import check

FIX = Path(__file__).parent / "fixtures"
ETS = EtsConfig(code="ZS75-CLYJ-M75F", plz="04103", leistungen="G601", radius=5)
TG = TelegramConfig(bot_token="t", chat_id="c")


def _populated():
    return json.loads((FIX / "search_populated.json").read_text())


def _empty():
    return json.loads((FIX / "search_empty.json").read_text())


def _fake_client(search_response):
    return SimpleNamespace(
        login=lambda cfg: {"kv": "98"},
        search=lambda cfg: search_response,
        status=lambda cfg: "Bis zum 06.07.2026 ...",
        EtsError=check.client.EtsError,
    )


def test_first_run_records_and_notifies(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    sent = []
    res = check.run_check(
        ETS, TG, conn, dry_run=False, notify=True,
        client=_fake_client(_populated()),
        notifier=lambda cfg, text: sent.append(text),
    )
    assert len(res.new_slots) == 3
    assert res.notified is True
    assert len(sent) == 1 and "verfügbar" in sent[0]
    assert len(store.select_open_ets_slots(conn)) == 3


def test_second_identical_run_records_no_new_and_does_not_notify(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    common = dict(dry_run=False, notify=True, client=_fake_client(_populated()))
    check.run_check(ETS, TG, conn, notifier=lambda c, t: None, **common)
    sent = []
    res = check.run_check(ETS, TG, conn, notifier=lambda c, t: sent.append(t), **common)
    assert res.new_slots == []
    assert res.notified is False
    assert sent == []


def test_vanished_slots_are_marked_gone(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    check.run_check(ETS, TG, conn, dry_run=False, notify=True,
                    client=_fake_client(_populated()), notifier=lambda c, t: None)
    res = check.run_check(ETS, TG, conn, dry_run=False, notify=True,
                          client=_fake_client(_empty()), notifier=lambda c, t: None)
    assert res.gone_count == 3
    assert store.select_open_ets_slots(conn) == []


def test_dry_run_writes_nothing_and_sends_nothing(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    sent = []
    res = check.run_check(ETS, TG, conn, dry_run=True, notify=True,
                          client=_fake_client(_populated()),
                          notifier=lambda c, t: sent.append(t))
    assert len(res.new_slots) == 3      # reported…
    assert sent == []                   # …but not sent
    assert store.select_open_ets_slots(conn) == []  # …and not stored


def test_notify_false_records_but_does_not_send(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))
    sent = []
    res = check.run_check(ETS, TG, conn, dry_run=False, notify=False,
                          client=_fake_client(_populated()),
                          notifier=lambda c, t: sent.append(t))
    assert len(store.select_open_ets_slots(conn)) == 3   # recorded
    assert sent == []                                    # not notified
    assert res.notified is False


def test_telegram_failure_keeps_slots_unnotified_for_retry(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))

    def boom(cfg, text):
        raise check.client.EtsError("telegram down")

    # First run: slots recorded, notify raises -> notified_at stays NULL.
    try:
        check.run_check(ETS, TG, conn, dry_run=False, notify=True,
                        client=_fake_client(_populated()), notifier=boom)
    except check.client.EtsError:
        pass
    rows = store.select_open_ets_slots(conn)
    assert len(rows) == 3
    assert all(r["notified_at"] is None for r in rows)


def test_failed_notify_retries_and_sends_on_next_run(tmp_path):
    conn = store.init_db(str(tmp_path / "db"))

    def boom(cfg, text):
        raise check.client.EtsError("telegram down")

    # Run 1: slots recorded, notifier raises -> notified_at stays NULL.
    try:
        check.run_check(ETS, TG, conn, dry_run=False, notify=True,
                        client=_fake_client(_populated()), notifier=boom)
    except check.client.EtsError:
        pass
    assert all(r["notified_at"] is None for r in store.select_open_ets_slots(conn))

    # Run 2: same slots still open, working notifier -> previously-failed slots are re-sent.
    sent = []
    res = check.run_check(
        ETS, TG, conn, dry_run=False, notify=True,
        client=_fake_client(_populated()),
        notifier=lambda cfg, text: sent.append(text),
    )
    assert len(sent) > 0, "previously-failed notification should be retried"
    assert res.notified is True
