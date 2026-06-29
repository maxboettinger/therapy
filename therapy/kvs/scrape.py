from __future__ import annotations

import logging
import random
import time
from typing import Any

from therapy.kvs.parse import merge_list_and_detail, parse_detail, parse_list_rows

logger = logging.getLogger(__name__)

SEARCH_URL = "https://asu.kvs-sachsen.de/arztsuche/pages/search.jsf"
LIST_URL = "https://asu.kvs-sachsen.de/arztsuche/pages/list.jsf"
# The KVS "Umkreis" dropdown only accepts these values ("-SAXONY-" = whole state).
ALLOWED_RADII = ("-SAXONY-", "1", "3", "5", "10", "15", "20", "25", "30", "50")


def build_kvs_payload(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Shape merged KVS records into the JSON file `ingest` consumes."""
    return {"source": "kvs", "providers": records}


def scrape_kvs(
    plz: str,
    radius: str | int,
    *,
    headless: bool = True,
    delay_range: tuple[float, float] = (2.0, 5.0),
) -> list[dict[str, Any]]:
    """Drive the KVS JSF site for one psychotherapist search and return KVS records.

    Flow (reverse-engineered 2026-06-29): search.jsf — type PLZ, pick the autocomplete
    suggestion, set the Umkreis, select the "Psychotherapeut" radio, submit — then
    list.jsf — switch to the "Liste" tab, and for every row on every page open the
    detail page, parse it, and go back. Polite randomized delays between detail loads.
    """
    from playwright.sync_api import sync_playwright

    radius = str(radius)
    if radius not in ALLOWED_RADII:
        raise ValueError(f"radius must be one of {ALLOWED_RADII}, got {radius!r}")

    records: list[dict[str, Any]] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=headless)
        page = browser.new_page()
        try:
            page.goto(SEARCH_URL)
            page.locator("input#searchForm\\:plz_input").press_sequentially(plz)
            page.locator(".ui-autocomplete-item").first.click()
            page.evaluate(
                """(radius) => {
                    const r = document.querySelector('#searchForm\\\\:specialismRoot\\\\:2');
                    if (r) { r.checked = true; r.dispatchEvent(new Event('change', {bubbles:true})); }
                    const s = document.querySelector('select#searchForm\\\\:distance_input');
                    if (s) { s.value = radius; s.dispatchEvent(new Event('change', {bubbles:true})); }
                }""",
                radius,
            )
            page.get_by_role("button", name="Arztsuche starten").click()
            page.wait_for_url("**/list.jsf")
            _switch_to_list_tab(page)

            page_index = 0
            while True:
                list_html = page.locator("#listForm\\:tabs\\:table").inner_html()
                rows = parse_list_rows(f"<table>{list_html}</table>")
                for row in rows:
                    detail = _open_detail(page, row["detail_index"])
                    records.append(merge_list_and_detail(row, detail))
                    time.sleep(random.uniform(*delay_range))
                    page.go_back()
                    _switch_to_list_tab(page)
                if not _go_to_next_page(page):
                    break
                page_index += 1
                logger.info("KVS: advanced to result page %d", page_index + 1)
        finally:
            browser.close()
    return records


def _switch_to_list_tab(page: Any) -> None:
    page.evaluate(
        """() => {
            const t = [...document.querySelectorAll('a,span,li')]
                .find(e => e.innerText.trim() === 'Liste');
            if (t) t.click();
        }"""
    )


def _open_detail(page: Any, index: int) -> dict[str, Any]:
    page.locator(f"#listForm\\:tabs\\:table\\:{index}\\:showDetail").click()
    page.wait_for_url("**/detail.jsf")
    html = page.locator("form#detailForm").inner_html()
    return parse_detail(f"<form>{html}</form>")


def _go_to_next_page(page: Any) -> bool:
    """Click the paginator 'next' arrow; return False when already on the last page."""
    nxt = page.locator(".ui-paginator-next")
    if nxt.count() == 0:
        return False
    classes = nxt.first.get_attribute("class") or ""
    if "ui-state-disabled" in classes:
        return False
    nxt.first.click()
    page.wait_for_timeout(800)
    _switch_to_list_tab(page)
    return True
