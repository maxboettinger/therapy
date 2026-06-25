# Noridoc: notebooks

Path: @/notebooks

### Overview

Holds the Jupyter notebook that forms Stage 1 of the therapy-placement data pipeline. The single notebook parses a saved 116117.de "Arzt- und Psychotherapeutensuche" HTML results page into a structured list of psychotherapy providers and exports it to `data/providers.{csv,json,xlsx}`.

### How it fits into the larger codebase

This is the producer end of a two-stage pipeline. Stage 1 (this notebook) turns scraped HTML into structured data; Stage 2 (the `outreach/` email package) consumes that data to drive contact and follow-up. The hand-off contract is `data/providers.csv`: the notebook reads from [@/data/arztsuche_scraped](../data/arztsuche_scraped) and writes the export files into [@/data](../data), and downstream code reads `providers.csv` back.

Two invariants make the contract durable across re-runs:

- **`praxis_id` is the stable primary key.** Each search result is a `<div id="praxis{N}">`; `N` becomes `praxis_id`. Downstream outreach (its contact log) keys on this ID, so it must remain stable for a given scraped page.
- **`utf-8-sig` encoding on the CSV.** The export writes the CSV with a UTF-8 BOM so Excel opens German characters correctly, and the outreach side reads it back with the same `utf-8-sig` encoding. This must be preserved on both ends.

The CSV columns and their order are part of the contract: `praxis_id, name, specialty, distance_km, street, postal_code, city, phone, email, opening_status, opening_hours`.

### Core Implementation

The notebook runs top-to-bottom as a linear ETL flow:

```
HTML file ──> BeautifulSoup(lxml) ──> discover praxis IDs ──> per-ID extraction loop
   ──> records[] ──> pandas DataFrame (sorted by distance) ──> CSV / XLSX / JSON
```

- **Path convention.** All paths are relative to the `notebooks/` directory (`../data/...`). Re-run with: `uv run jupyter nbconvert --to notebook --execute --inplace notebooks/01_parse_arztsuche.ipynb`.
- **ID discovery first.** It finds every `div` whose id matches `^praxis\d+$`, collecting the full ID set up front. The extraction loop then iterates that set, so the expected row count is known before parsing.
- **Field extraction** is driven by per-ID element IDs (`name_praxis{N}`, `arztgruppen_praxis{N}`, `dist_praxis{N}`, `adresse_praxis{N}`, `tel_praxis{N}`, `email_praxis{N}`, `oeffnungsstatus_praxis{N}`). Phone and email come from `href` attributes (`tel:` / `mailto:` prefixes stripped) and are `None` when absent — yielding `null` in JSON and an empty cell in CSV.
- **`distance_km`** is normalized by `parse_distance_km`, which handles both metres (`33 m entfernt` → `0.033`) and kilometres (`1,37 km entfernt` → `1.37`), converting German decimal commas to dots. Has inline smoke-test assertions.
- **`opening_hours`** is parsed by `parse_opening_hours` into a list of `{day, date, sprechstunde, ohne_termin}` dicts from the `#sprechzeiten` table, then serialised to a **JSON string** for the flat CSV/XLSX. On JSON export it is deserialised back to nested objects.
- **Export shapes differ by format.** CSV is the lossless interchange file. XLSX has two sheets: a human-review sheet (`Providers`, opening-hours column dropped) and `Providers_Full`. JSON re-nests `opening_hours` and converts pandas `NaN` to JSON `null`.

### Things to Know

- **Loud-failure design.** After extraction, the notebook asserts the row count equals the discovered praxis-ID count, so a parsing regression that silently drops providers fails the run rather than producing a short export. Further assertions check that names are non-empty, distances are all parseable, and `praxis_id` values are unique. A final cell re-reads the CSV and JSON to verify the exported counts and columns round-trip.
- **Postal-code leading-zero gotcha (handled).** Leipzig PLZs like `04103` would lose their leading zero if treated as integers. Address splitting keeps the PLZ as a string and applies `.zfill(5)`, so codes are stored as 5-digit strings (`04103`, not `4103`). The verified CSV/JSON outputs preserve this.
- **Optional contact fields.** `phone` and `email` are genuinely optional — many providers publish neither. The quality checks only assert that *at least one* of each exists across the whole set, not that every row has them.
- **Sort order.** The DataFrame is sorted ascending by `distance_km` before export, so the export is nearest-first; the original page order is recoverable only via `praxis_id`.

Created and maintained by Nori.
