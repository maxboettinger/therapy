import json
import logging

import pytest

from outreach.ingest import load_providers
from outreach.models import Provider


def _rec(id, **overrides):
    rec = {
        "id": str(id),
        "anrede": "Frau",
        "titel": "",
        "vorname": "A",
        "name": f"Name{id}",
        "namezusatz": "",
        "geschlecht": "F",
        "email": f"p{id}@example.de",
        "tel": "",
        "fax": "",
        "handy": "",
        "web": "",
        "strasse": "",
        "hausnummer": "",
        "plz": "",
        "ort": "",
        "lat": None,
        "lon": None,
        "distance": int(id),
        "geoeffnet": "OPEN",
        "fg": [],
        "psy": [],
        "tsz": [],
    }
    rec.update(overrides)
    return rec


def _write(path, records, more_results=False):
    payload = {"arztPraxisDatas": records, "suggestions": [], "moreResults": more_results}
    path.write_text(json.dumps(payload), encoding="utf-8")
    return str(path)


def test_load_single_file_returns_providers(tmp_path):
    path = _write(tmp_path / "a.json", [_rec(1), _rec(2)])
    providers = load_providers(path)
    assert len(providers) == 2
    assert all(isinstance(p, Provider) for p in providers)
    assert {p.praxis_id for p in providers} == {1, 2}


def test_load_sorted_by_praxis_id(tmp_path):
    path = _write(tmp_path / "a.json", [_rec(5), _rec(2), _rec(9)])
    ids = [p.praxis_id for p in load_providers(path)]
    assert ids == [2, 5, 9]


def test_merge_multiple_files_dedupes_by_praxis_id(tmp_path):
    a = _write(tmp_path / "a.json", [_rec(1), _rec(2)])
    b = _write(tmp_path / "b.json", [_rec(2), _rec(3)])
    providers = load_providers(a, b)
    assert [p.praxis_id for p in providers] == [1, 2, 3]


def test_later_file_wins_on_conflict(tmp_path):
    a = _write(tmp_path / "a.json", [_rec(1, email="old@example.de")])
    b = _write(tmp_path / "b.json", [_rec(1, email="new@example.de")])
    providers = load_providers(a, b)
    assert len(providers) == 1
    assert providers[0].email == "new@example.de"


def test_warns_when_more_results_present(tmp_path, caplog):
    path = _write(tmp_path / "a.json", [_rec(1)], more_results=True)
    with caplog.at_level(logging.WARNING):
        load_providers(path)
    assert any("moreResults" in r.message or "more results" in r.message.lower()
               for r in caplog.records)


def test_no_warning_when_more_results_false(tmp_path, caplog):
    path = _write(tmp_path / "a.json", [_rec(1)], more_results=False)
    with caplog.at_level(logging.WARNING):
        load_providers(path)
    assert caplog.records == []
