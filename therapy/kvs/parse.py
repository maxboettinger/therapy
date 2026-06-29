# therapy/kvs/parse.py
from __future__ import annotations

import json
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
    # Fixtures (and scraped responses) may be stored as JSON-encoded strings.
    stripped = html.strip()
    if stripped.startswith('"') and stripped.endswith('"'):
        try:
            decoded = json.loads(stripped)
            if isinstance(decoded, str):
                html = decoded
        except (json.JSONDecodeError, ValueError):
            pass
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
    # The city is in the location column, inside a <span class="bold">
    cell = tr.find("td", class_="city") or tr.find("td", class_="location")
    if cell:
        bold = cell.find("span", class_="bold")
        if bold:
            return _text(bold)
        # Fallback: parse PLZ+city from the column text
        text = _text(cell)
        m = re.search(r"\b\d{5}\s+([A-ZÄÖÜ][\wäöüß .-]+)", text)
        return m.group(1).strip() if m else ""
    return ""


def _fachgebiet_from_row(tr: Tag) -> str:
    # Actual column class is "specialism" on the KVS datatable
    cell = (
        tr.find("td", class_="specialism")
        or tr.find("td", class_="specialField")
        or tr.find("td", class_="profession")
    )
    if cell:
        return _text(cell)
    cells = tr.find_all("td")
    return _text(cells[-1]) if cells else ""


def parse_detail(html: str) -> dict[str, Any]:
    """Parse a KVS detail.jsf page into a structured dict (raw availability kept verbatim)."""
    soup = _soup(html)
    grid = soup.select_one("table.detail-main-grid") or soup

    anrede = ""
    full_name = ""
    for c in grid.find_all("td", attrs={"role": "gridcell"}):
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
        # "nach Vereinbarung" is in a sub-table row; check lowercase for robustness
        "appointment_only": "nach vereinbarung" in consultation_raw.lower(),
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
    """Map each "Label:" left cell to the collapsed text of its right cell.

    Iterates all <tr> elements (including sub-grids) and captures rows where
    the first direct-child <td> looks like a label (non-empty, stripped text).
    """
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
    """"An der Verfassungslinde 18 04103 Leipzig Telefon: 0341 2535847"
    -> (strasse, hausnummer, plz, ort).

    The blob is the collapsed text of the Praxis sub-grid and may include
    contact lines (Telefon:, Fax:) after the PLZ+city — these are stripped.
    """
    plz_m = re.search(r"\b(\d{5})\b", blob)
    plz = plz_m.group(1) if plz_m else ""
    ort = ""
    street_part = blob
    if plz_m:
        street_part = blob[: plz_m.start()].strip()
        ort_raw = blob[plz_m.end():].strip()
        # Strip any trailing contact info like "Telefon: …", "Fax: …" from the city
        ort = re.split(r"\s+\w[\w-]*:", ort_raw)[0].strip()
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
