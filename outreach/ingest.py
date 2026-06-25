from __future__ import annotations

import json
import logging
from pathlib import Path

from outreach.models import Provider

logger = logging.getLogger(__name__)


def load_providers(*json_paths: str) -> list[Provider]:
    """Parse one or more saved 116117 JSON responses into a deduplicated provider list.

    Records are merged by ``praxis_id``; when the same id appears in several files the
    record from the *last* path wins, so paginated pages can be passed oldest-first and a
    re-scrape can be appended to refresh stale rows. The result is sorted by ``praxis_id``
    ascending for deterministic downstream ordering.

    Each file's ``moreResults`` flag is inspected: a truthy value means the response was
    truncated and further pages exist, which is logged as a warning so missing providers are
    noticed rather than silently dropped.
    """
    merged: dict[int, Provider] = {}
    for path in json_paths:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("moreResults"):
            logger.warning(
                "%s reports moreResults=true: this page is truncated, more results exist "
                "beyond the listed providers — capture further pages to ingest them.",
                path,
            )
        for record in payload.get("arztPraxisDatas", []):
            provider = Provider.from_json(record)
            merged[provider.praxis_id] = provider

    return sorted(merged.values(), key=lambda p: p.praxis_id)
