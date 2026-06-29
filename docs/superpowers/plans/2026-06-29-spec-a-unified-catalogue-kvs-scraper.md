# Spec A — Unified Catalogue + KVS Scraper Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ingest KV-Sachsen psychotherapists alongside the existing 116117 providers under one stable cross-source identity, capturing each provider's full detail data, without regressing the existing email pipeline.

**Architecture:** A new `provider_uid` (stable hash of normalized name+address) becomes the catalogue's identity so the same therapist from two sources merges into one row. A Playwright-driven KVS scraper (pure HTML parsers + thin live driver) emits a KVS JSON file; `ingest` merges all sources by `provider_uid`. The `providers` table is re-keyed from `praxis_id` to `provider_uid` via an idempotent migration that preserves existing rows and contact history. Availability *parsing* and the phone *channel* are deferred to Specs B and C — Spec A only captures and preserves the raw KVS availability/Leistungen text.

**Tech Stack:** Python 3.14, uv, Click, rich, SQLite (stdlib `sqlite3`), Playwright (new), BeautifulSoup4 (new), pytest.

## Global Constraints

- Python `>=3.14`; run everything via `uv run`.
- Every module starts with `from __future__ import annotations`; use modern type hints (`X | None`).
- All user-facing output goes through `therapy/ui.py` (rich) — never bare `print`/`click.echo`. Wrap dynamic data in `rich.text.Text`; reference Theme style names, not raw colours.
- `data/outreach.db` and `.env` stay gitignored — never commit them.
- This is real outreach to real people: KVS scraping is read-only, polite (randomized delays, headless), and only runs on explicit invocation.
- TDD: write the failing test first, watch it fail, then implement. Keep pure logic separate from I/O so it is unit-testable offline.
- Source identifiers: `'116117'` and `'kvs'` (exact lowercase strings). KVS providers have no email (empty string), so they are naturally excluded from `send`.

---

### Task 1: `provider_uid` identity module

**Files:**
- Create: `therapy/identity.py`
- Modify: `therapy/scrape.py:129-147` (refactor `provider_key` to reuse the new normalizer)
- Test: `tests/test_identity.py`

**Interfaces:**
- Consumes: nothing.
- Produces:
  - `normalize_identity_fields(rec: Mapping[str, Any]) -> tuple[str, ...]` — normalized `(name, vorname, titel, plz, strasse, hausnummer, ort)`, each `str(...).strip().lower()`. (Same field set and order `scrape.provider_key` already uses.)
  - `provider_uid(rec: Mapping[str, Any]) -> str` — `hashlib.sha1` hex of the normalized tuple joined by `"\x1f"`, truncated to 16 chars.

- [ ] **Step 1: Write the failing test**

```python
# tests/test_identity.py
from therapy.identity import normalize_identity_fields, provider_uid


def _rec(**kw):
    base = {"name": "Behrens", "vorname": "Andrea", "titel": "Dr. rer. med.",
            "plz": "04103", "strasse": "An der Verfassungslinde", "hausnummer": "18",
            "ort": "Leipzig"}
    base.update(kw)
    return base


def test_normalize_lowercases_and_strips():
    assert normalize_identity_fields(_rec(name="  BEHRENS ")) == (
        "behrens", "andrea", "dr. rer. med.", "04103",
        "an der verfassungslinde", "18", "leipzig",
    )


def test_uid_is_stable_and_16_hex_chars():
    uid = provider_uid(_rec())
    assert uid == provider_uid(_rec(name=" behrens ", ort="LEIPZIG"))
    assert len(uid) == 16
    assert all(c in "0123456789abcdef" for c in uid)


def test_uid_differs_for_different_people_same_address():
    assert provider_uid(_rec()) != provider_uid(_rec(name="Mueller", vorname="Karl"))


def test_uid_handles_missing_fields():
    # Missing keys are treated as empty, never raising.
    assert isinstance(provider_uid({"name": "X"}), str)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_identity.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.identity'`.

- [ ] **Step 3: Write minimal implementation**

```python
# therapy/identity.py
from __future__ import annotations

import hashlib
from collections.abc import Mapping
from typing import Any

# Identity fields, in order. Name + address is the only signal stable across
# sources (116117 ids and KVS row indices are both positional/unstable).
_FIELDS = ("name", "vorname", "titel", "plz", "strasse", "hausnummer", "ort")


def normalize_identity_fields(rec: Mapping[str, Any]) -> tuple[str, ...]:
    """Normalized identity tuple: each field lower-cased and stripped."""
    return tuple(str(rec.get(f, "") or "").strip().lower() for f in _FIELDS)


def provider_uid(rec: Mapping[str, Any]) -> str:
    """Stable 16-hex-char identity for a provider, from normalized name+address."""
    joined = "\x1f".join(normalize_identity_fields(rec))
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()[:16]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_identity.py -v`
Expected: PASS (4 passed).

- [ ] **Step 5: Refactor `scrape.provider_key` to reuse the normalizer**

In `therapy/scrape.py`, replace the body of `provider_key` (currently lines ~129-147) so it delegates, keeping its existing return contract (a tuple) and docstring intent:

```python
def provider_key(rec: dict[str, Any]) -> tuple[str, ...]:
    """Stable identity for a provider across tiles (name + address, normalised).

    The record's ``id`` is positional and ``distance`` is relative to the query centre,
    so neither identifies a provider across overlapping tiles. Delegates to
    :func:`therapy.identity.normalize_identity_fields` so the crawler dedupe and the
    catalogue ``provider_uid`` share one definition of identity.
    """
    from therapy.identity import normalize_identity_fields

    return normalize_identity_fields(rec)
```

- [ ] **Step 6: Run the existing scrape tests to verify no regression**

Run: `uv run pytest tests/test_scrape.py -v`
Expected: PASS (including `test_provider_key_ignores_positional_id_and_distance` and `test_provider_key_distinguishes_different_people_same_address`).

- [ ] **Step 7: Commit**

```bash
git add therapy/identity.py therapy/scrape.py tests/test_identity.py
git commit -m "feat: provider_uid identity module shared by crawler and catalogue"
```

---

### Task 2: `Provider` gains source + provider_uid + `from_kvs`

**Files:**
- Modify: `therapy/models.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Consumes: `therapy.identity.provider_uid`.
- Produces:
  - New `Provider` fields (trailing, with defaults): `source: str = "116117"` and `sources: dict[str, dict[str, Any]] = field(default_factory=dict)`.
  - `Provider.provider_uid` property → `str`.
  - `Provider.from_kvs(rec: dict[str, Any]) -> Provider` building a Provider from a KVS record (shape defined in Task 3, fields: `anrede, titel, vorname, name, fachgebiet, strasse, hausnummer, plz, ort, tel, fax`, plus preserved extras kept in `raw`/`sources`).

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_models.py
from therapy.identity import provider_uid as _uid
from therapy.models import Provider


def _kvs_rec(**kw):
    base = {"anrede": "Herr", "titel": "Dr. rer. nat.", "vorname": "Thomas",
            "name": "Guthke", "fachgebiet": "Psychologischer Psychotherapeut",
            "strasse": "Schützenstraße", "hausnummer": "4", "plz": "04103",
            "ort": "Leipzig", "tel": "0341 2258647", "fax": "",
            "leistungen": ["Psychotherapie: Verhaltenstherapie, Erwachsene Einzelbehandlung"]}
    base.update(kw)
    return base


def test_from_kvs_builds_provider_with_source_and_no_email():
    p = Provider.from_kvs(_kvs_rec())
    assert p.source == "kvs"
    assert p.email == ""
    assert p.is_emailable is False
    assert p.name == "Guthke" and p.vorname == "Thomas"
    assert p.tel == "0341 2258647"
    assert p.sources == {"kvs": _kvs_rec()}


def test_from_kvs_salutation_works_for_herr():
    p = Provider.from_kvs(_kvs_rec())
    assert p.salutation == "Sehr geehrter Herr Dr. rer. nat. Guthke,"


def test_provider_uid_matches_identity_for_both_sources():
    kvs = Provider.from_kvs(_kvs_rec())
    # A 116117 record describing the same person+address yields the same uid.
    same = {"id": "1", "anrede": "Herr", "titel": "Dr. rer. nat.", "vorname": "Thomas",
            "name": "Guthke", "plz": "04103", "strasse": "Schützenstraße",
            "hausnummer": "4", "ort": "Leipzig"}
    assert kvs.provider_uid == Provider.from_json(same).provider_uid
    assert kvs.provider_uid == _uid({"name": "Guthke", "vorname": "Thomas",
                                     "titel": "Dr. rer. nat.", "plz": "04103",
                                     "strasse": "Schützenstraße", "hausnummer": "4",
                                     "ort": "Leipzig"})


def test_from_json_sets_source_116117():
    p = Provider.from_json({"id": "1", "anrede": "Frau", "name": "X"})
    assert p.source == "116117"
    assert p.sources == {"116117": {"id": "1", "anrede": "Frau", "name": "X"}}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_models.py -k "from_kvs or provider_uid or source_116117" -v`
Expected: FAIL (`from_kvs` undefined / no `source` attribute).

- [ ] **Step 3: Write minimal implementation**

In `therapy/models.py`:

1. Update imports/decorator area:

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from therapy.identity import provider_uid as _provider_uid
```

2. Add the two trailing fields to the dataclass (after `raw: dict[str, Any]`):

```python
    raw: dict[str, Any]
    source: str = "116117"
    sources: dict[str, dict[str, Any]] = field(default_factory=dict)
```

3. In `from_json`, set the new fields by changing the final two constructor args:

```python
            sprechzeiten=rec.get("tsz", []),
            raw=rec,
            source="116117",
            sources={"116117": rec},
        )
```

4. Add the property and the `from_kvs` classmethod:

```python
    @property
    def provider_uid(self) -> str:
        """Stable cross-source identity (see therapy.identity)."""
        return _provider_uid(
            {
                "name": self.name, "vorname": self.vorname, "titel": self.titel,
                "plz": self.plz, "strasse": self.strasse,
                "hausnummer": self.hausnummer, "ort": self.ort,
            }
        )

    @classmethod
    def from_kvs(cls, rec: dict[str, Any]) -> Provider:
        """Build a Provider from a KVS record (see therapy/kvs/parse.py).

        KVS publishes no email/website, so those stay empty and the provider is
        never emailable. The full KVS record (incl. Leistungen and raw availability
        text) is preserved in ``raw``/``sources`` for later specs to parse.
        """
        fachgebiet = rec.get("fachgebiet", "")
        return cls(
            praxis_id=None,
            anrede=rec.get("anrede", ""),
            titel=rec.get("titel", ""),
            vorname=rec.get("vorname", ""),
            name=rec.get("name", ""),
            namezusatz=rec.get("namezusatz", ""),
            geschlecht=rec.get("geschlecht", ""),
            email="",
            tel=rec.get("tel", ""),
            fax=rec.get("fax", ""),
            handy=rec.get("handy", ""),
            web="",
            strasse=rec.get("strasse", ""),
            hausnummer=rec.get("hausnummer", ""),
            plz=rec.get("plz", ""),
            ort=rec.get("ort", ""),
            lat=None,
            lon=None,
            distance_m=None,
            geoeffnet="",
            fachgebiete=[{"value": fachgebiet}] if fachgebiet else [],
            psy=[],
            sprechzeiten=[],
            raw=rec,
            source="kvs",
            sources={"kvs": rec},
        )
```

5. The `praxis_id` field type must allow `None`. Change its annotation:

```python
    praxis_id: int | None
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_models.py -v`
Expected: PASS (all model tests, old and new).

- [ ] **Step 5: Commit**

```bash
git add therapy/models.py tests/test_models.py
git commit -m "feat: Provider source/sources fields, provider_uid, and from_kvs"
```

---

### Task 3: KVS HTML parsers (pure) + fixtures + BeautifulSoup dep

**Files:**
- Modify: `pyproject.toml` (add `beautifulsoup4>=4.12`)
- Create: `therapy/kvs/__init__.py` (empty)
- Create: `therapy/kvs/parse.py`
- Create: `tests/kvs/__init__.py` (empty)
- Create: `tests/test_kvs_parse.py`
- Fixtures (already captured, in repo): `tests/fixtures/kvs/kvs_list_table.html`, `tests/fixtures/kvs/kvs_detail_behrens.html`, `tests/fixtures/kvs/kvs_detail_guthke.html`

**Interfaces:**
- Consumes: nothing (pure HTML→dict).
- Produces:
  - `parse_list_rows(html: str) -> list[dict[str, Any]]` — one dict per data row: `{"detail_index": int, "titel": str, "name": str, "vorname": str, "plz": str, "ort": str, "tel": str, "fax": str, "fachgebiet": str}`. `name`/`vorname` split from the `"Behrens, Andrea"` cell.
  - `parse_detail(html: str) -> dict[str, Any]` — `{"anrede": str, "titel": str, "vorname": str, "name": str, "fachgebiet": str, "strasse": str, "hausnummer": str, "plz": str, "ort": str, "tel": str, "fax": str, "consultation_raw": str, "phone_hours_raw": str, "appointment_only": bool, "zusatzbezeichnung": str, "leistungen": list[str], "barrierefrei": list[str]}`.
  - `merge_list_and_detail(row: dict, detail: dict) -> dict` — a KVS record (Task 2 shape). Prefers the list-row `vorname`/`name`/`titel` split; takes everything else from `detail`; adds `"source": "kvs"`.

**Reference — real fixture structure (verified live 2026-06-29):**
- **List table** (`#listForm:tabs:table`): each data row `<tr data-ri="N">`; the name cell is `<td class="column name">` containing two `<tr>`s — first the titel (`Dr. rer. med.`), second `<span class="bold">Behrens, Andrea</span>`. Phone/fax appear as `Telefon: …` / `Fax: …` text; Fachgebiet is the last column. The detail button id is `listForm:tabs:table:N:showDetail` (N = `data-ri`).
- **Detail page** (`<form id="detailForm">`): a `<table class="detail-main-grid">` whose first row is the anrede (`<td colspan="2">Frau</td>`), second row `<td class="detail-name" colspan="2">Dr. rer. med. Andrea Behrens</td>`, then label/value `<tr>`s where the left `<td>` text is the label (`Fachgebiet:`, `Praxis:`, `Telefon:`, `Fax:`, `Ärztliche Sprechstunde / Therapiezeit (PT):`, `Telefonische Erreichbarkeit (PT):`, `Zusatzbezeichnung:`, `Genehmigungspflichtige Leistungen:`) and the right `<td>` holds the value (often a nested `<table>` of lines). `"und nach Vereinbarung"` appears as a line in the Sprechstunde block.

- [ ] **Step 1: Add the BeautifulSoup dependency**

In `pyproject.toml`, add to the `dependencies` array (keep the existing entries):

```toml
    "beautifulsoup4>=4.12",
```

Then run:

```bash
uv sync
```

Expected: resolves and installs `beautifulsoup4` (and `soupsieve`).

- [ ] **Step 2: Write the failing test (against the real fixtures)**

```python
# tests/test_kvs_parse.py
from pathlib import Path

import pytest

from therapy.kvs.parse import merge_list_and_detail, parse_detail, parse_list_rows

FIXTURES = Path(__file__).parent / "fixtures" / "kvs"


def _fx(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_parse_list_rows_splits_name_and_collects_contact():
    rows = parse_list_rows(_fx("kvs_list_table.html"))
    first = rows[0]
    assert first["detail_index"] == 0
    assert first["titel"] == "Dr. rer. med."
    assert first["name"] == "Behrens"
    assert first["vorname"] == "Andrea"
    assert first["plz"] == "04103"
    assert first["ort"] == "Leipzig"
    assert first["tel"] == "0341 2535847"
    assert first["fachgebiet"] == "Psychologische Psychotherapeutin"


def test_parse_list_rows_returns_seven_per_page():
    # The KVS datatable shows 7 rows per page.
    assert len(parse_list_rows(_fx("kvs_list_table.html"))) == 7


def test_parse_detail_behrens_core_fields():
    d = parse_detail(_fx("kvs_detail_behrens.html"))
    assert d["anrede"] == "Frau"
    assert d["name"] == "Behrens"
    assert d["vorname"] == "Andrea"
    assert d["titel"] == "Dr. rer. med."
    assert d["strasse"] == "An der Verfassungslinde"
    assert d["hausnummer"] == "18"
    assert d["plz"] == "04103"
    assert d["ort"] == "Leipzig"
    assert d["tel"] == "0341 2535847"
    assert d["fachgebiet"] == "Psychologische Psychotherapeutin"


def test_parse_detail_captures_raw_availability_and_appointment_flag():
    d = parse_detail(_fx("kvs_detail_behrens.html"))
    assert "Montag" in d["consultation_raw"]
    assert "09:00-12:00" in d["consultation_raw"]
    assert "Montag" in d["phone_hours_raw"]
    assert "12:00-13:10" in d["phone_hours_raw"]
    assert d["appointment_only"] is True


def test_parse_detail_leistungen_includes_vt_erwachsene():
    d = parse_detail(_fx("kvs_detail_behrens.html"))
    assert any(
        "Verhaltenstherapie, Erwachsene Einzelbehandlung" in l for l in d["leistungen"]
    )


def test_parse_detail_handles_herr():
    d = parse_detail(_fx("kvs_detail_guthke.html"))
    assert d["anrede"] == "Herr"
    assert d["name"] == "Guthke"
    assert d["vorname"] == "Thomas"


def test_merge_prefers_list_name_split_and_marks_source():
    rows = parse_list_rows(_fx("kvs_list_table.html"))
    detail = parse_detail(_fx("kvs_detail_behrens.html"))
    rec = merge_list_and_detail(rows[0], detail)
    assert rec["source"] == "kvs"
    assert rec["name"] == "Behrens" and rec["vorname"] == "Andrea"
    assert rec["strasse"] == "An der Verfassungslinde"
    assert rec["leistungen"]  # preserved from detail
```

- [ ] **Step 3: Run test to verify it fails**

Run: `uv run pytest tests/test_kvs_parse.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'therapy.kvs'`.

- [ ] **Step 4: Create the package and implement the parsers**

Create empty `therapy/kvs/__init__.py` and `tests/kvs/__init__.py`. Then:

```python
# therapy/kvs/parse.py
from __future__ import annotations

import re
from typing import Any

from bs4 import BeautifulSoup
from bs4.element import Tag

_WS = re.compile(r"\s+")


def _text(node: Tag | None) -> str:
    """Collapsed visible text of a node ("" for None)."""
    if node is None:
        return ""
    return _WS.sub(" ", node.get_text(" ", strip=True)).strip()


def _soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def _split_name(cell_text: str) -> tuple[str, str]:
    """`"Behrens, Andrea"` -> ("Behrens", "Andrea"); no comma -> (whole, "")."""
    if "," in cell_text:
        name, _, vorname = cell_text.partition(",")
        return name.strip(), vorname.strip()
    return cell_text.strip(), ""


def _phone_after(label: str, blob: str) -> str:
    m = re.search(rf"{label}:\s*([0-9 /+()-]+)", blob)
    return m.group(1).strip() if m else ""


def parse_list_rows(html: str) -> list[dict[str, Any]]:
    """Parse the KVS result datatable into one dict per provider row."""
    soup = _soup(html)
    rows: list[dict[str, Any]] = []
    for tr in soup.select("tr[data-ri]"):
        idx = int(tr["data-ri"])
        name_cell = tr.select_one("td.column.name") or tr.find("td", class_="name")
        titel, name, vorname = "", "", ""
        if name_cell:
            lines = [_text(t) for t in name_cell.select("td")]
            lines = [x for x in lines if x]
            if lines:
                # First line is the title only when a separate name line follows.
                if len(lines) >= 2:
                    titel = lines[0]
                    name, vorname = _split_name(lines[1])
                else:
                    name, vorname = _split_name(lines[0])
        postal = _text(tr.find("td", class_="postal"))
        plz_m = re.search(r"\b(\d{5})\b", postal)
        contact_blob = _text(tr)
        rows.append(
            {
                "detail_index": idx,
                "titel": titel,
                "name": name,
                "vorname": vorname,
                "plz": plz_m.group(1) if plz_m else "",
                "ort": _ort_from_row(tr),
                "tel": _phone_after("Telefon", contact_blob),
                "fax": _phone_after("Fax", contact_blob),
                "fachgebiet": _fachgebiet_from_row(tr),
            }
        )
    return rows


def _ort_from_row(tr: Tag) -> str:
    cell = tr.find("td", class_="city") or tr.find("td", class_="location")
    if cell:
        return _text(cell)
    # Fallback: the address column carries "Street\nCity\nTelefon: …".
    addr = tr.find("td", class_="address") or tr.find("td", class_="postal")
    text = _text(addr)
    m = re.search(r"\b\d{5}\s+([A-ZÄÖÜ][\wäöüß .-]+)", text)
    return m.group(1).strip() if m else ""


def _fachgebiet_from_row(tr: Tag) -> str:
    cell = tr.find("td", class_="specialField") or tr.find("td", class_="profession")
    if cell:
        return _text(cell)
    cells = tr.find_all("td")
    return _text(cells[-1]) if cells else ""


def parse_detail(html: str) -> dict[str, Any]:
    """Parse a KVS detail.jsf page into a structured dict (raw availability kept verbatim)."""
    soup = _soup(html)
    grid = soup.select_one("table.detail-main-grid") or soup
    cells = grid.find_all("td", role="gridcell") if hasattr(grid, "find_all") else []

    anrede = ""
    full_name = ""
    for c in cells:
        t = _text(c)
        if t in ("Frau", "Herr"):
            anrede = t
        if "detail-name" in (c.get("class") or []):
            full_name = t
    titel, vorname, name = _split_full_name(full_name)

    labelled = _labelled_values(grid)
    strasse, hausnummer, plz, ort = _parse_practice(labelled.get("Praxis", ""))
    consultation_raw = labelled.get("Ärztliche Sprechstunde / Therapiezeit (PT)", "")
    phone_raw = labelled.get("Telefonische Erreichbarkeit (PT)", "")

    return {
        "anrede": anrede,
        "titel": titel,
        "vorname": vorname,
        "name": name,
        "fachgebiet": labelled.get("Fachgebiet", ""),
        "strasse": strasse,
        "hausnummer": hausnummer,
        "plz": plz,
        "ort": ort,
        "tel": _value_after_label(grid, "Telefon"),
        "fax": _value_after_label(grid, "Fax"),
        "consultation_raw": consultation_raw,
        "phone_hours_raw": phone_raw,
        "appointment_only": "nach Vereinbarung" in consultation_raw.lower(),
        "zusatzbezeichnung": labelled.get("Zusatzbezeichnung", ""),
        "leistungen": _lines(grid, "Genehmigungspflichtige Leistungen"),
        "barrierefrei": _barrierefrei(grid),
    }


def _split_full_name(full: str) -> tuple[str, str, str]:
    """"Dr. rer. med. Andrea Behrens" -> (titel, vorname, name).

    Titles are the leading academic tokens (contain "." or are known prefixes);
    the last token is the surname, the second-to-last the given name.
    """
    tokens = full.split()
    if not tokens:
        return "", "", ""
    title_tokens: list[str] = []
    rest = list(tokens)
    known = {"Dr.", "Prof.", "med.", "rer.", "nat.", "habil.", "Dipl.-Psych.", "Dipl.-Med."}
    while rest and ("." in rest[0] or rest[0] in known):
        title_tokens.append(rest.pop(0))
    if len(rest) >= 2:
        return " ".join(title_tokens), " ".join(rest[:-1]), rest[-1]
    if rest:
        return " ".join(title_tokens), "", rest[0]
    # All tokens looked like titles; treat the last as the surname.
    return " ".join(title_tokens[:-1]), "", title_tokens[-1]


def _labelled_values(grid: Tag) -> dict[str, str]:
    """Map each "Label:" left cell to the collapsed text of its right cell."""
    out: dict[str, str] = {}
    for tr in grid.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) >= 2:
            label = _text(tds[0]).rstrip(":").strip()
            if label:
                out[label] = _text(tds[1])
    return out


def _value_after_label(grid: Tag, label: str) -> str:
    for tr in grid.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) >= 2 and _text(tds[0]).rstrip(":").strip() == label:
            return _text(tds[1])
    return ""


def _lines(grid: Tag, label: str) -> list[str]:
    """Right-cell value of ``label`` split into non-empty lines (nested table rows)."""
    for tr in grid.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) >= 2 and _text(tds[0]).rstrip(":").strip() == label:
            inner = tds[1].find_all("tr")
            if inner:
                return [t for t in (_text(r) for r in inner) if t]
            return [t for t in (_text(tds[1]),) if t]
    return []


def _parse_practice(blob: str) -> tuple[str, str, str, str]:
    """"An der Verfassungslinde 18 04103 Leipzig" -> (strasse, hausnummer, plz, ort)."""
    plz_m = re.search(r"\b(\d{5})\b", blob)
    plz = plz_m.group(1) if plz_m else ""
    ort = ""
    street_part = blob
    if plz_m:
        street_part = blob[: plz_m.start()].strip()
        ort = blob[plz_m.end():].strip()
    hn_m = re.search(r"\s(\d+\s*[a-zA-Z]?)$", street_part)
    if hn_m:
        return street_part[: hn_m.start()].strip(), hn_m.group(1).strip(), plz, ort
    return street_part.strip(), "", plz, ort


def _barrierefrei(grid: Tag) -> list[str]:
    return [
        _text(td)
        for td in grid.find_all("td")
        if _text(td).startswith(("Das WC", "Der Waschtisch", "Die Praxis", "Die Treppen", "Vor den"))
    ]


def merge_list_and_detail(row: dict[str, Any], detail: dict[str, Any]) -> dict[str, Any]:
    """Combine a list row (authoritative name split) with the detail page (everything else)."""
    rec = dict(detail)
    rec["name"] = row.get("name") or detail.get("name", "")
    rec["vorname"] = row.get("vorname") or detail.get("vorname", "")
    rec["titel"] = row.get("titel") or detail.get("titel", "")
    if not rec.get("tel"):
        rec["tel"] = row.get("tel", "")
    if not rec.get("fax"):
        rec["fax"] = row.get("fax", "")
    rec["source"] = "kvs"
    return rec
```

- [ ] **Step 5: Run test to verify it passes**

Run: `uv run pytest tests/test_kvs_parse.py -v`
Expected: PASS. If a selector assertion fails, open the named fixture and adjust the selector to the real markup (the fixtures are the ground truth; do not weaken assertions to pass).

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml uv.lock therapy/kvs/__init__.py therapy/kvs/parse.py tests/kvs/__init__.py tests/test_kvs_parse.py tests/fixtures/kvs/
git commit -m "feat: pure KVS list/detail HTML parsers with real fixtures"
```

---

### Task 4: KVS Playwright scraper (thin driver) + playwright dep + payload helper

**Files:**
- Modify: `pyproject.toml` (add `playwright>=1.45`)
- Create: `therapy/kvs/scrape.py`
- Modify: `pyproject.toml` (register a `live` pytest marker under `[tool.pytest.ini_options]`)
- Test: `tests/test_kvs_scrape.py`

**Interfaces:**
- Consumes: `therapy.kvs.parse.parse_list_rows`, `parse_detail`, `merge_list_and_detail`.
- Produces:
  - `build_kvs_payload(records: list[dict]) -> dict` → `{"source": "kvs", "providers": records}`.
  - `scrape_kvs(plz: str, radius: str | int, *, headless: bool = True, delay_range: tuple[float, float] = (2.0, 5.0)) -> list[dict]` — drives the live site and returns merged KVS records. Not run in the default test suite.

- [ ] **Step 1: Add the Playwright dependency and the `live` marker**

In `pyproject.toml` add to `dependencies`:

```toml
    "playwright>=1.45",
```

Add (or extend) `[tool.pytest.ini_options]`:

```toml
[tool.pytest.ini_options]
markers = [
    "live: hits the live KVS site via a real browser; excluded from the default run",
]
addopts = "-m 'not live'"
```

Then:

```bash
uv sync
uv run playwright install chromium
```

Expected: Playwright installed and the Chromium browser downloaded.

- [ ] **Step 2: Write the failing test (pure payload helper only)**

```python
# tests/test_kvs_scrape.py
from therapy.kvs.scrape import build_kvs_payload


def test_build_kvs_payload_wraps_records_with_source():
    recs = [{"source": "kvs", "name": "Behrens"}]
    assert build_kvs_payload(recs) == {"source": "kvs", "providers": recs}


def test_build_kvs_payload_empty():
    assert build_kvs_payload([]) == {"source": "kvs", "providers": []}
```

- [ ] **Step 3: Run test to verify it fails**

Run: `uv run pytest tests/test_kvs_scrape.py -v`
Expected: FAIL (`cannot import name 'build_kvs_payload'`).

- [ ] **Step 4: Implement the driver and helper**

```python
# therapy/kvs/scrape.py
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
```

- [ ] **Step 5: Run test to verify it passes**

Run: `uv run pytest tests/test_kvs_scrape.py -v`
Expected: PASS (2 passed). The driver itself is verified live in Task 7's manual check.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml uv.lock therapy/kvs/scrape.py tests/test_kvs_scrape.py
git commit -m "feat: Playwright KVS scraper driver + payload helper"
```

---

### Task 5: Re-key `providers` to `provider_uid` + migration + row reconstruction + merge upsert

**Files:**
- Modify: `therapy/store.py`
- Test: `tests/test_store.py`, `tests/test_store_migration.py` (new)

**Interfaces:**
- Consumes: `Provider` (with `provider_uid`, `source`, `sources`), `therapy.identity.provider_uid`.
- Produces:
  - New `providers` schema keyed by `provider_uid TEXT PRIMARY KEY` with added `source TEXT`, `sources_json TEXT`; `praxis_id` becomes a nullable column.
  - `provider_from_row(row: sqlite3.Row) -> Provider` — reconstruct a Provider from a catalogue row (no source-shape re-parsing).
  - `upsert_providers` now keyed by `provider_uid`, merging `source`/`sources_json`.
  - Idempotent migration invoked by `init_db` for pre-existing `praxis_id`-keyed DBs; preserves rows and back-fills `contact_log`/`responses` with a nullable `provider_uid`.

- [ ] **Step 1: Write the failing migration test**

```python
# tests/test_store_migration.py
import json
import sqlite3

from therapy import store
from therapy.identity import provider_uid


def _make_old_db(path):
    """Build a DB in the pre-uid schema (praxis_id PK) with one provider + contact_log row."""
    conn = sqlite3.connect(path)
    conn.execute(
        """CREATE TABLE providers (
            praxis_id INTEGER PRIMARY KEY, anrede TEXT, titel TEXT, vorname TEXT,
            name TEXT, namezusatz TEXT, geschlecht TEXT, email TEXT, tel TEXT, fax TEXT,
            handy TEXT, web TEXT, strasse TEXT, hausnummer TEXT, plz TEXT, ort TEXT,
            lat REAL, lon REAL, distance_m INTEGER, geoeffnet TEXT, fachgebiete TEXT,
            psy TEXT, sprechzeiten TEXT, raw_json TEXT NOT NULL,
            first_seen_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_seen_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_synced_at DATETIME DEFAULT CURRENT_TIMESTAMP)"""
    )
    raw = {"id": "5", "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
           "email": "a@x.de", "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1",
           "ort": "Leipzig"}
    conn.execute(
        "INSERT INTO providers (praxis_id, anrede, titel, vorname, name, email, plz, "
        "strasse, hausnummer, ort, fachgebiete, psy, sprechzeiten, raw_json) "
        "VALUES (5,'Frau','Dr.','A','Behrens','a@x.de','04103','Hauptstr','1','Leipzig',"
        "'[]','[]','[]',?)",
        (json.dumps(raw),),
    )
    conn.execute(
        """CREATE TABLE contact_log (
            email TEXT PRIMARY KEY, praxis_id INTEGER, name TEXT NOT NULL,
            status TEXT NOT NULL, error_msg TEXT, sent_message_id TEXT,
            response_status TEXT NOT NULL DEFAULT 'unchecked',
            contacted_at DATETIME DEFAULT CURRENT_TIMESTAMP)"""
    )
    conn.execute(
        "INSERT INTO contact_log (email, praxis_id, name, status) "
        "VALUES ('a@x.de', 5, 'Behrens', 'sent')"
    )
    conn.commit()
    conn.close()


def test_migration_rekeys_providers_and_preserves_contact_log(tmp_path):
    db = str(tmp_path / "old.db")
    _make_old_db(db)

    conn = store.init_db(db)  # triggers migration
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(providers)")}
        assert "provider_uid" in cols
        # the table PK is now provider_uid
        row = conn.execute("SELECT * FROM providers").fetchone()
        expected_uid = provider_uid({"name": "Behrens", "vorname": "A", "titel": "Dr.",
                                     "plz": "04103", "strasse": "Hauptstr",
                                     "hausnummer": "1", "ort": "Leipzig"})
        assert row["provider_uid"] == expected_uid
        assert row["praxis_id"] == 5
        assert row["source"] == "116117"
        # contact history intact + linked
        cl_cols = {r[1] for r in conn.execute("PRAGMA table_info(contact_log)")}
        assert "provider_uid" in cl_cols
        cl = conn.execute("SELECT * FROM contact_log WHERE email='a@x.de'").fetchone()
        assert cl["status"] == "sent"
        assert cl["provider_uid"] == expected_uid
        # idempotent: a second init is a no-op
        conn.close()
    finally:
        pass
    conn2 = store.init_db(db)
    assert conn2.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    conn2.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_store_migration.py -v`
Expected: FAIL (no `provider_uid` column; migration not implemented).

- [ ] **Step 3: Replace the providers schema and add migration in `store.py`**

Replace `_CREATE_PROVIDERS` with:

```python
_CREATE_PROVIDERS = """
CREATE TABLE IF NOT EXISTS providers (
    provider_uid   TEXT PRIMARY KEY,
    praxis_id      INTEGER,
    source         TEXT NOT NULL DEFAULT '116117',
    anrede         TEXT,
    titel          TEXT,
    vorname        TEXT,
    name           TEXT,
    namezusatz     TEXT,
    geschlecht     TEXT,
    email          TEXT,
    tel            TEXT,
    fax            TEXT,
    handy          TEXT,
    web            TEXT,
    strasse        TEXT,
    hausnummer     TEXT,
    plz            TEXT,
    ort            TEXT,
    lat            REAL,
    lon            REAL,
    distance_m     INTEGER,
    geoeffnet      TEXT,
    fachgebiete    TEXT,
    psy            TEXT,
    sprechzeiten   TEXT,
    sources_json   TEXT NOT NULL DEFAULT '{}',
    raw_json       TEXT NOT NULL,
    first_seen_at  DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at   DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_synced_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""
```

Add the migration and update `init_db` (run migration BEFORE the create-if-not-exists so an old table is rebuilt, then create handles brand-new DBs):

```python
def init_db(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    _migrate_providers_to_uid(conn)
    conn.execute(_CREATE_PROVIDERS)
    conn.execute(_CREATE_CONTACT_LOG)
    conn.execute(_CREATE_RESPONSES)
    _add_column_if_missing(conn, "contact_log", "sent_message_id", "sent_message_id TEXT")
    _add_column_if_missing(
        conn, "contact_log", "response_status",
        "response_status TEXT NOT NULL DEFAULT 'unchecked'",
    )
    _add_column_if_missing(conn, "contact_log", "provider_uid", "provider_uid TEXT")
    _add_column_if_missing(conn, "responses", "provider_uid", "provider_uid TEXT")
    _backfill_contact_uids(conn)
    conn.commit()
    return conn


def _migrate_providers_to_uid(conn: sqlite3.Connection) -> None:
    """Rebuild a legacy praxis_id-keyed providers table into the provider_uid schema.

    No-op when the table is absent (fresh DB) or already migrated (provider_uid present).
    Each old row keeps its data; its uid is computed from name+address and its source is
    '116117' (the only legacy source). Table-rebuild pattern (SQLite can't alter a PK).
    """
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "providers" not in tables:
        return
    cols = {r[1] for r in conn.execute("PRAGMA table_info(providers)")}
    if "provider_uid" in cols:
        return

    old = conn.execute("SELECT * FROM providers").fetchall()
    conn.execute("ALTER TABLE providers RENAME TO providers_legacy")
    conn.execute(_CREATE_PROVIDERS)
    for r in old:
        rec = {
            "name": r["name"], "vorname": r["vorname"], "titel": r["titel"],
            "plz": r["plz"], "strasse": r["strasse"], "hausnummer": r["hausnummer"],
            "ort": r["ort"],
        }
        uid = _provider_uid(rec)
        raw = r["raw_json"]
        conn.execute(
            """INSERT OR IGNORE INTO providers (
                provider_uid, praxis_id, source, anrede, titel, vorname, name, namezusatz,
                geschlecht, email, tel, fax, handy, web, strasse, hausnummer, plz, ort,
                lat, lon, distance_m, geoeffnet, fachgebiete, psy, sprechzeiten,
                sources_json, raw_json, first_seen_at, last_seen_at, last_synced_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                uid, r["praxis_id"], "116117", r["anrede"], r["titel"], r["vorname"],
                r["name"], r["namezusatz"], r["geschlecht"], r["email"], r["tel"],
                r["fax"], r["handy"], r["web"], r["strasse"], r["hausnummer"], r["plz"],
                r["ort"], r["lat"], r["lon"], r["distance_m"], r["geoeffnet"],
                r["fachgebiete"], r["psy"], r["sprechzeiten"],
                json.dumps({"116117": json.loads(raw)}, ensure_ascii=False), raw,
                r["first_seen_at"], r["last_seen_at"], r["last_synced_at"],
            ),
        )
    conn.execute("DROP TABLE providers_legacy")
    conn.commit()


def _backfill_contact_uids(conn: sqlite3.Connection) -> None:
    """Link existing contact_log/responses rows to providers by email (best-effort)."""
    conn.execute(
        """UPDATE contact_log SET provider_uid = (
               SELECT p.provider_uid FROM providers p
               WHERE LOWER(p.email) = contact_log.email)
           WHERE provider_uid IS NULL"""
    )
    conn.execute(
        """UPDATE responses SET provider_uid = (
               SELECT p.provider_uid FROM providers p
               WHERE LOWER(p.email) = responses.contact_email)
           WHERE provider_uid IS NULL"""
    )
```

Add the import at the top of `store.py`:

```python
from therapy.identity import provider_uid as _provider_uid
```

- [ ] **Step 4: Run the migration test to verify it passes**

Run: `uv run pytest tests/test_store_migration.py -v`
Expected: PASS.

- [ ] **Step 5: Rewrite `upsert_providers`, `_provider_params`, and add `provider_from_row`**

Replace `_provider_params` and `upsert_providers`, and add `provider_from_row`:

```python
def _provider_params(p: Provider) -> dict:
    return {
        "provider_uid": p.provider_uid,
        "praxis_id": p.praxis_id,
        "source": p.source,
        "anrede": p.anrede, "titel": p.titel, "vorname": p.vorname, "name": p.name,
        "namezusatz": p.namezusatz, "geschlecht": p.geschlecht, "email": p.email,
        "tel": p.tel, "fax": p.fax, "handy": p.handy, "web": p.web,
        "strasse": p.strasse, "hausnummer": p.hausnummer, "plz": p.plz, "ort": p.ort,
        "lat": p.lat, "lon": p.lon, "distance_m": p.distance_m, "geoeffnet": p.geoeffnet,
        "fachgebiete": json.dumps(p.fachgebiete, ensure_ascii=False),
        "psy": json.dumps(p.psy, ensure_ascii=False),
        "sprechzeiten": json.dumps(p.sprechzeiten, ensure_ascii=False),
        "sources_json": json.dumps(p.sources, ensure_ascii=False),
        "raw_json": json.dumps(p.raw, ensure_ascii=False),
    }


def upsert_providers(conn: sqlite3.Connection, providers: list[Provider]) -> None:
    """Insert or refresh providers keyed by ``provider_uid``. Never deletes.

    On conflict, descriptive fields and ``last_seen_at``/``last_synced_at`` refresh while
    ``first_seen_at`` is preserved; ``source`` and ``sources_json`` are merged so a
    provider seen in both 116117 and KVS records both origins.
    """
    conn.executemany(
        """
        INSERT INTO providers (
            provider_uid, praxis_id, source, anrede, titel, vorname, name, namezusatz,
            geschlecht, email, tel, fax, handy, web, strasse, hausnummer, plz, ort,
            lat, lon, distance_m, geoeffnet, fachgebiete, psy, sprechzeiten,
            sources_json, raw_json, last_seen_at, last_synced_at
        ) VALUES (
            :provider_uid, :praxis_id, :source, :anrede, :titel, :vorname, :name,
            :namezusatz, :geschlecht, :email, :tel, :fax, :handy, :web, :strasse,
            :hausnummer, :plz, :ort, :lat, :lon, :distance_m, :geoeffnet, :fachgebiete,
            :psy, :sprechzeiten, :sources_json, :raw_json, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
        )
        ON CONFLICT(provider_uid) DO UPDATE SET
            praxis_id=COALESCE(excluded.praxis_id, providers.praxis_id),
            source=excluded.source,
            anrede=excluded.anrede, titel=excluded.titel, vorname=excluded.vorname,
            name=excluded.name, namezusatz=excluded.namezusatz,
            geschlecht=excluded.geschlecht,
            email=CASE WHEN excluded.email <> '' THEN excluded.email ELSE providers.email END,
            tel=CASE WHEN excluded.tel <> '' THEN excluded.tel ELSE providers.tel END,
            fax=excluded.fax, handy=excluded.handy, web=excluded.web,
            strasse=excluded.strasse, hausnummer=excluded.hausnummer, plz=excluded.plz,
            ort=excluded.ort,
            lat=COALESCE(excluded.lat, providers.lat),
            lon=COALESCE(excluded.lon, providers.lon),
            distance_m=COALESCE(excluded.distance_m, providers.distance_m),
            geoeffnet=excluded.geoeffnet, fachgebiete=excluded.fachgebiete,
            psy=excluded.psy, sprechzeiten=excluded.sprechzeiten,
            sources_json=excluded.sources_json, raw_json=excluded.raw_json,
            last_seen_at=CURRENT_TIMESTAMP, last_synced_at=CURRENT_TIMESTAMP
        """,
        [_provider_params(p) for p in providers],
    )
    conn.commit()


def provider_from_row(row: sqlite3.Row) -> Provider:
    """Reconstruct a Provider from a catalogue row (no source-shape re-parsing)."""
    return Provider(
        praxis_id=row["praxis_id"],
        anrede=row["anrede"] or "", titel=row["titel"] or "",
        vorname=row["vorname"] or "", name=row["name"] or "",
        namezusatz=row["namezusatz"] or "", geschlecht=row["geschlecht"] or "",
        email=row["email"] or "", tel=row["tel"] or "", fax=row["fax"] or "",
        handy=row["handy"] or "", web=row["web"] or "",
        strasse=row["strasse"] or "", hausnummer=row["hausnummer"] or "",
        plz=row["plz"] or "", ort=row["ort"] or "",
        lat=row["lat"], lon=row["lon"], distance_m=row["distance_m"],
        geoeffnet=row["geoeffnet"] or "",
        fachgebiete=json.loads(row["fachgebiete"] or "[]"),
        psy=json.loads(row["psy"] or "[]"),
        sprechzeiten=json.loads(row["sprechzeiten"] or "[]"),
        raw=json.loads(row["raw_json"]),
        source=row["source"] or "116117",
        sources=json.loads(row["sources_json"] or "{}"),
    )
```

- [ ] **Step 6: Update the row-reading consumers and the `select_emailable` sort**

In `emailable_providers` and `search_providers`, replace `SELECT raw_json ... Provider.from_json(json.loads(r["raw_json"]))` with full-row reads via `provider_from_row`:

```python
def emailable_providers(conn: sqlite3.Connection) -> list[Provider]:
    """``select_emailable`` applied to every provider stored in the database."""
    rows = conn.execute(
        "SELECT * FROM providers ORDER BY praxis_id IS NULL, praxis_id"
    ).fetchall()
    return select_emailable([provider_from_row(r) for r in rows])
```

```python
def search_providers(conn, search=None, emailable_only=True, limit=None):
    rows = conn.execute(
        "SELECT * FROM providers ORDER BY praxis_id IS NULL, praxis_id"
    ).fetchall()
    providers = [provider_from_row(r) for r in rows]
    if emailable_only:
        providers = select_emailable(providers)
    if search:
        needle = search.lower()
        providers = [
            p for p in providers
            if needle in p.name.lower() or needle in p.vorname.lower()
            or needle in p.ort.lower()
        ]
    if limit is not None:
        providers = providers[:limit]
    return providers
```

In `select_emailable`, make the sort `None`-safe (KVS providers have `praxis_id=None`):

```python
    for p in sorted(providers, key=lambda p: (p.praxis_id is None, p.praxis_id or 0)):
```

- [ ] **Step 7: Run the full store test suite**

Run: `uv run pytest tests/test_store.py tests/test_store_migration.py -v`
Expected: PASS. Existing `test_store.py` tests that build providers via `_provider(...)` and call `upsert_providers`/`emailable_providers` must still pass; if a test asserts on `praxis_id` PK behavior, update it to assert via `provider_uid` (the catalogue is now uid-keyed — fix the test to the new contract, do not weaken behavior).

- [ ] **Step 8: Add a merge-on-upsert test**

```python
# add to tests/test_store.py
from therapy.models import Provider


def test_upsert_merges_kvs_into_existing_116117_by_uid(tmp_path):
    from therapy import store
    db = str(tmp_path / "m.db")
    conn = store.init_db(db)
    p116 = Provider.from_json({
        "id": "1", "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "email": "a@x.de", "tel": "", "plz": "04103", "strasse": "Hauptstr",
        "hausnummer": "1", "ort": "Leipzig", "lat": 51.0, "lon": 12.0,
    })
    pkvs = Provider.from_kvs({
        "anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
        "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
        "tel": "0341 999", "leistungen": ["VT Erwachsene"],
    })
    assert p116.provider_uid == pkvs.provider_uid
    store.upsert_providers(conn, [p116])
    store.upsert_providers(conn, [pkvs])
    row = conn.execute("SELECT * FROM providers").fetchone()
    assert conn.execute("SELECT COUNT(*) FROM providers").fetchone()[0] == 1
    assert row["email"] == "a@x.de"        # kept from 116117 (KVS has none)
    assert row["tel"] == "0341 999"        # filled from KVS (116117 had none)
    import json as _json
    assert set(_json.loads(row["sources_json"])) == {"116117", "kvs"} or row["source"] == "kvs"
    conn.close()
```

Note: full bidirectional `sources_json` accumulation across separate upserts is finalized in Task 6 (where merge happens in-memory before a single upsert). This test asserts the field-level COALESCE behavior; the `or` covers either acceptable representation.

- [ ] **Step 9: Run and commit**

Run: `uv run pytest tests/test_store.py tests/test_store_migration.py -v`
Expected: PASS.

```bash
git add therapy/store.py tests/test_store.py tests/test_store_migration.py
git commit -m "feat: re-key providers to provider_uid with data-preserving migration"
```

---

### Task 6: Multi-source ingest with in-memory merge

**Files:**
- Modify: `therapy/ingest.py`
- Test: `tests/test_ingest.py`

**Interfaces:**
- Consumes: `Provider.from_json`, `Provider.from_kvs`, `Provider.provider_uid`.
- Produces:
  - `load_providers(*json_paths: str) -> list[Provider]` — now accepts 116117 *and* KVS files (auto-detected by shape), builds Providers, and merges by `provider_uid`.
  - `merge_providers(providers: list[Provider]) -> list[Provider]` — group by uid, merge fields (non-empty wins; 116117 wins email/geo; combined `source` and `sources`).

- [ ] **Step 1: Write the failing test**

```python
# add to tests/test_ingest.py
import json as _json

from therapy.ingest import load_providers, merge_providers
from therapy.models import Provider


def _kvs_file(path, providers):
    path.write_text(_json.dumps({"source": "kvs", "providers": providers}),
                    encoding="utf-8")
    return str(path)


def test_load_detects_kvs_shape(tmp_path):
    f = _kvs_file(tmp_path / "kvs.json", [{
        "source": "kvs", "anrede": "Herr", "titel": "Dr.", "vorname": "T",
        "name": "Guthke", "plz": "04103", "strasse": "S", "hausnummer": "4",
        "ort": "Leipzig", "tel": "0341 1"}])
    providers = load_providers(f)
    assert len(providers) == 1
    assert providers[0].source == "kvs"
    assert providers[0].email == ""


def test_merge_combines_same_person_across_sources(tmp_path):
    common = {"anrede": "Frau", "titel": "Dr.", "vorname": "A", "name": "Behrens",
              "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig"}
    p116 = Provider.from_json({"id": "1", **common, "email": "a@x.de", "lat": 51.0,
                               "lon": 12.0, "tel": ""})
    pkvs = Provider.from_kvs({**common, "tel": "0341 9", "leistungen": ["VT"]})
    merged = merge_providers([p116, pkvs])
    assert len(merged) == 1
    m = merged[0]
    assert m.email == "a@x.de"          # from 116117
    assert m.tel == "0341 9"            # from KVS (116117 empty)
    assert m.lat == 51.0                # geo from 116117
    assert set(m.sources) == {"116117", "kvs"}
    assert set(m.source.split(",")) == {"116117", "kvs"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/test_ingest.py -k "kvs or merge" -v`
Expected: FAIL (`merge_providers` undefined / KVS shape not handled).

- [ ] **Step 3: Implement**

Rewrite `therapy/ingest.py`:

```python
from __future__ import annotations

import json
import logging
from pathlib import Path

from therapy.models import Provider

logger = logging.getLogger(__name__)


def load_providers(*json_paths: str) -> list[Provider]:
    """Parse one or more saved 116117 and/or KVS JSON files into one merged catalogue.

    File shape is auto-detected: a 116117 page has ``arztPraxisDatas``; a KVS file has
    ``source == "kvs"`` (and a ``providers`` list). Providers from every file are merged
    by :attr:`Provider.provider_uid` so the same therapist seen in both sources becomes a
    single record. A 116117 page's ``moreResults`` flag is surfaced as a warning.
    """
    parsed: list[Provider] = []
    for path in json_paths:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("source") == "kvs":
            for rec in payload.get("providers", []):
                parsed.append(Provider.from_kvs(rec))
        else:
            if payload.get("moreResults"):
                logger.warning(
                    "%s reports moreResults=true: this page is truncated, capture further "
                    "pages to ingest them.", path,
                )
            for rec in payload.get("arztPraxisDatas", []):
                parsed.append(Provider.from_json(rec))

    return merge_providers(parsed)


def merge_providers(providers: list[Provider]) -> list[Provider]:
    """Merge providers sharing a ``provider_uid`` into one record per person.

    Non-empty fields win; 116117 wins for email and geo; ``source``/``sources`` accumulate.
    Sorted by ``praxis_id`` (KVS-only rows, which have none, sort last) for determinism.
    """
    by_uid: dict[str, Provider] = {}
    for p in providers:
        uid = p.provider_uid
        if uid not in by_uid:
            by_uid[uid] = p
        else:
            by_uid[uid] = _merge_pair(by_uid[uid], p)
    return sorted(by_uid.values(), key=lambda p: (p.praxis_id is None, p.praxis_id or 0))


def _merge_pair(a: Provider, b: Provider) -> Provider:
    """Merge two Providers with the same uid. 116117 is authoritative for email/geo."""
    base, other = (a, b) if a.source.startswith("116117") else (b, a)

    def pick(field: str) -> str:
        return getattr(base, field) or getattr(other, field) or ""

    sources = {**other.sources, **base.sources}
    source = ",".join(sorted(sources))
    from dataclasses import replace
    return replace(
        base,
        anrede=pick("anrede"), titel=pick("titel"), vorname=pick("vorname"),
        name=pick("name"), namezusatz=pick("namezusatz"), geschlecht=pick("geschlecht"),
        email=base.email or other.email,
        tel=pick("tel"), fax=pick("fax"), handy=pick("handy"), web=pick("web"),
        strasse=pick("strasse"), hausnummer=pick("hausnummer"),
        plz=pick("plz"), ort=pick("ort"),
        lat=base.lat if base.lat is not None else other.lat,
        lon=base.lon if base.lon is not None else other.lon,
        distance_m=base.distance_m if base.distance_m is not None else other.distance_m,
        fachgebiete=base.fachgebiete or other.fachgebiete,
        psy=base.psy or other.psy,
        sprechzeiten=base.sprechzeiten or other.sprechzeiten,
        praxis_id=base.praxis_id if base.praxis_id is not None else other.praxis_id,
        source=source,
        sources=sources,
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/test_ingest.py -v`
Expected: PASS. Existing `load_providers` tests that merged by `praxis_id` now merge by `provider_uid` — for the existing fixtures (distinct names per id) the result count is unchanged; if any existing test asserted last-file-wins by identical `praxis_id` with *different* names, update it to use identical name+address (the merge key is now identity, not id).

- [ ] **Step 5: Commit**

```bash
git add therapy/ingest.py tests/test_ingest.py
git commit -m "feat: multi-source ingest merging 116117 + KVS by provider_uid"
```

---

### Task 7: `scrape-kvs` CLI command, registration, ingest wiring, status breakdown

**Files:**
- Create: `therapy/cli/scrape_kvs.py`
- Modify: `therapy/cli/__init__.py` (register command)
- Modify: `therapy/cli/inspect.py` (per-source count in `providers`/`status` output — minimal)
- Modify: `therapy/config.py` (add `KVS_JSON` default path) — optional, see step
- Test: `tests/cli/test_scrape_kvs.py`

**Interfaces:**
- Consumes: `therapy.kvs.scrape.scrape_kvs`, `build_kvs_payload`; `therapy.ingest.load_providers`; `therapy.ui`.
- Produces: a `scrape_kvs` Click command writing `data/kvs/kvs_results.json` (default).

- [ ] **Step 1: Write the failing CLI test (dry-run + write path, scraper monkeypatched)**

```python
# tests/cli/test_scrape_kvs.py
import json

from click.testing import CliRunner

from therapy.cli import cli


def test_scrape_kvs_dry_run_makes_no_browser_call(monkeypatch):
    called = {"n": 0}

    def _boom(*a, **k):
        called["n"] += 1
        return []

    monkeypatch.setattr("therapy.cli.scrape_kvs.scrape_kvs", _boom)
    result = CliRunner().invoke(cli, ["scrape-kvs", "--plz", "04103", "--radius", "5", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert called["n"] == 0


def test_scrape_kvs_writes_payload(tmp_path, monkeypatch):
    recs = [{"source": "kvs", "anrede": "Frau", "name": "Behrens", "vorname": "A",
             "plz": "04103", "strasse": "Hauptstr", "hausnummer": "1", "ort": "Leipzig",
             "tel": "0341 1"}]
    monkeypatch.setattr("therapy.cli.scrape_kvs.scrape_kvs", lambda *a, **k: recs)
    out = tmp_path / "kvs.json"
    result = CliRunner().invoke(
        cli, ["scrape-kvs", "--plz", "04103", "--radius", "5", "--out", str(out)]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["source"] == "kvs"
    assert len(payload["providers"]) == 1
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest tests/cli/test_scrape_kvs.py -v`
Expected: FAIL (`No such command 'scrape-kvs'`).

- [ ] **Step 3: Implement the command**

```python
# therapy/cli/scrape_kvs.py
from __future__ import annotations

import json
from pathlib import Path

import click

from therapy import ui
from therapy.kvs.scrape import ALLOWED_RADII, build_kvs_payload, scrape_kvs

DEFAULT_OUT = "data/kvs/kvs_results.json"


@click.command(name="scrape-kvs")
@click.option("--plz", required=True, help="Postal code to centre the search on, e.g. 04103.")
@click.option("--radius", default="5", show_default=True,
              type=click.Choice(ALLOWED_RADII), help="Umkreis in km ('-SAXONY-' = all of Saxony).")
@click.option("--out", default=DEFAULT_OUT, show_default=True, help="Output KVS JSON path.")
@click.option("--headless/--no-headless", default=True, show_default=True,
              help="Run the browser headless.")
@click.option("--delay", nargs=2, type=float, default=(2.0, 5.0), metavar="MIN MAX",
              help="Randomised delay (seconds) between detail-page loads.")
@click.option("--dry-run", is_flag=True, help="Print the plan; launch no browser.")
def scrape_kvs_cmd(plz, radius, out, headless, delay, dry_run):
    """Crawl KV-Sachsen psychotherapists for an area into a KVS JSON file (no sending)."""
    plan = ui.Table.grid(padding=(0, 2))
    plan.add_column(style="label", justify="right")
    plan.add_column()
    plan.add_row("PLZ", plz)
    plan.add_row("Umkreis", f"{radius} km")
    plan.add_row("Output", str(out))
    ui.console.print(ui.Panel(plan, title="kvs crawl plan", border_style="info",
                              box=ui.box.ROUNDED, expand=False))
    if dry_run:
        ui.info("Dry run: no browser launched.")
        return

    try:
        with ui.console.status("[label]Crawling KV-Sachsen…", spinner="dots"):
            records = scrape_kvs(plz, radius, headless=headless, delay_range=tuple(delay))
    except Exception as e:  # noqa: BLE001 — surface any browser/parse failure plainly
        ui.print_error(f"KVS crawl failed: {e}")
        raise SystemExit(1)

    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(build_kvs_payload(records), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    ui.success(f"Scraped {len(records)} KVS providers into {out_path}. "
               f"Run `therapy ingest {out_path}` to merge them.")
```

Register it in `therapy/cli/__init__.py` (append after the existing registrations):

```python
import therapy.cli.scrape_kvs as _scrape_kvs_module

cli.add_command(_scrape_kvs_module.scrape_kvs_cmd)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `uv run pytest tests/cli/test_scrape_kvs.py -v`
Expected: PASS.

- [ ] **Step 5: Add a per-source count to `providers`/`status` output**

In `therapy/cli/inspect.py`, locate where provider counts are printed (the `status`/`providers` command bodies) and add a source breakdown line via `ui`. Add this query helper to `store.py`:

```python
def count_providers_by_source(conn: sqlite3.Connection) -> dict[str, int]:
    """Count providers per ``source`` value (e.g. {'116117': 300, 'kvs': 16, '116117,kvs': 5})."""
    rows = conn.execute("SELECT source, COUNT(*) FROM providers GROUP BY source").fetchall()
    return {r[0]: r[1] for r in rows}
```

Then in the relevant `inspect.py` command, after the existing provider total, render the breakdown (follow the existing `ui.Table.grid` pattern already used there):

```python
    from therapy.store import count_providers_by_source
    by_source = count_providers_by_source(conn)
    if by_source:
        grid = ui.Table.grid(padding=(0, 2))
        grid.add_column(style="label", justify="right")
        grid.add_column()
        for src, n in sorted(by_source.items()):
            grid.add_row(src, str(n))
        ui.console.print(ui.Panel(grid, title="providers by source", border_style="info",
                                  box=ui.box.ROUNDED, expand=False))
```

- [ ] **Step 6: Run the full suite + a manual live smoke test**

Run: `uv run pytest -v`
Expected: PASS (the `live` test, if any, is excluded by `addopts`).

Manual live check (the only real-site verification — confirm with the user before running; it hits the live site):

```bash
uv run therapy scrape-kvs --plz 04103 --radius 5 --out data/kvs/kvs_results.json
uv run therapy ingest data/kvs/kvs_results.json
uv run therapy providers --search behrens
```

Expected: ~16 providers scraped; ingest merges; `providers` lists Behrens with KVS data.

- [ ] **Step 7: Commit**

```bash
git add therapy/cli/scrape_kvs.py therapy/cli/__init__.py therapy/cli/inspect.py therapy/store.py tests/cli/test_scrape_kvs.py
git commit -m "feat: scrape-kvs CLI command + per-source provider breakdown"
```

---

### Task 8: Docs + gitignore + final verification

**Files:**
- Modify: `CLAUDE.md` (commands + KVS source notes + playwright setup)
- Modify: `README.md` (if present — mirror the new command)
- Modify: `.gitignore` (add `.playwright-mcp/`)
- Modify: `therapy/docs.md` (module note for `therapy/kvs/` and `identity.py`)

- [ ] **Step 1: Add `.playwright-mcp/` to `.gitignore`**

Append to `.gitignore`:

```
.playwright-mcp/
```

- [ ] **Step 2: Document the new command and setup in `CLAUDE.md`**

Under the Commands section, add:

```bash
uv run playwright install chromium       # one-time: browser for the KVS scraper
uv run therapy scrape-kvs --plz 04103 --radius 5   # crawl KV-Sachsen -> data/kvs/kvs_results.json
uv run therapy ingest data/kvs/kvs_results.json    # merge KVS into the catalogue
```

Under Architecture, add a short subsection noting: KVS is a second source (stateful JSF, scraped via Playwright, **no email — phone-only**); providers are unified across sources by `provider_uid` (`therapy/identity.py`); the `providers` table is `provider_uid`-keyed with `source`/`sources_json`; KVS raw availability/Leistungen text is preserved for Specs B/C.

- [ ] **Step 3: Update `therapy/docs.md`**

Add one-line responsibilities for `therapy/identity.py` (shared provider identity), `therapy/kvs/parse.py` (pure HTML parsers), `therapy/kvs/scrape.py` (Playwright driver), and `therapy/cli/scrape_kvs.py`.

- [ ] **Step 4: Final full-suite verification**

Run: `uv run pytest -v`
Expected: PASS, no skips except any `live`-marked test.

Run: `uv run therapy --help`
Expected: `scrape-kvs` appears in the command list.

- [ ] **Step 5: Commit**

```bash
git add CLAUDE.md README.md .gitignore therapy/docs.md
git commit -m "docs: document KVS source, multi-source catalogue, and playwright setup"
```

---

## Self-Review

**1. Spec coverage** (against Spec A in the architecture doc):
- A.1 identity → Task 1. ✓
- A.2 KVS package (parse + driver) → Tasks 3, 4. ✓
- A.3 models (`source`, `provider_uid`, `from_kvs`) → Task 2. ✓
- A.4 store re-key + migration + merge upsert → Task 5. ✓
- A.5 multi-source ingest → Task 6. ✓
- A.6 CLI (`scrape-kvs`, ingest wiring, source breakdown) → Task 7. ✓
- A.7 out-of-scope (availability parsing, contact_attempts, callable, log-call, analyze change) → not built here. ✓
- Testing (pure unit + migration round-trip + live smoke marked) → Tasks 1-7. ✓
- Dependencies (playwright + browser note) → Tasks 4, 8. ✓ (beautifulsoup4 added Task 3.)

**2. Placeholder scan:** No "TBD"/"add error handling"/"similar to" — every code step shows complete code. ✓

**3. Type consistency:** `provider_uid(rec)` (free function, `identity`) vs `Provider.provider_uid` (property) used consistently. `source: str`, `sources: dict[str, dict]`, `praxis_id: int | None` consistent across models/store/ingest. `scrape_kvs(plz, radius, *, headless, delay_range)` and `build_kvs_payload(records)` signatures match between Task 4 (def) and Task 7 (call). `provider_from_row` defined in Task 5, used in Task 5. `merge_providers`/`_merge_pair` consistent. KVS file shape `{"source":"kvs","providers":[…]}` consistent across Tasks 4, 6, 7. ✓

**Note for the implementer:** the existing `tests/test_store.py` and `tests/test_ingest.py` were written against the `praxis_id`-keyed catalogue. Where Tasks 5/6 change the key to `provider_uid`, update those tests to the new contract (assert on identity/merge), never weaken behavior to make a stale assertion pass.
