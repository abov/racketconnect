# Architecture

![Architecture diagram](architecture.svg)

The diagram is the picture; this is the same flow in words. Checked against the repo on 2026-12-08.

## Layers (one dbt project on DuckDB)

Data moves left to right through five layers in one dbt project (`transform/`). DuckDB is the only warehouse (ADR 0018).

1. **RAW**: one table per source, loaded by `ingestion/load_raw.py` and declared in `transform/models/sources.yml`. Untouched.
2. **STAGING** (`stg_*`): typed, standardised, de-duplicated. The hand-edited seeds join here.
3. **INTERMEDIATE**: court pairs and clusters, place-to-venue matching, wall links.
4. **CORE**: `dim_venue`, `dim_court`, `dim_place`, `dim_sport`, `dim_wall` and bridge tables.
5. **MARTS**: what the export and the reports read, such as `mart_venue_finder`, `mart_court_finder` and `mart_venue_confidence`.

Hand edits are 54 seed CSVs in `transform/seeds/` (count as of 2026-12-08). Each fact carries `evidence` and `verified_on`. dbt tests and model contracts run on every build, CI included.

Venues merge OSM courts, Overture places and manual pins. Names are confirmed or labelled inferred, never guessed.

## Sources and ingestion

- **Regions**: `ingestion/regions.json` covers CA, NV, OR, WA, ID, UT, HI, AZ, NM and TX. MX and BC are deferred pilots (`defer: true`).
- **Python ingestion**: `sync_sports_sheet.py` writes the sports sheet into seed CSVs. `extract_osm_*.py` pulls courts, walls, parents and buildings from OpenStreetMap in tiles clipped per region. `extract_overture_*.py` reads places, addresses and boundaries from Overture (S3). `extract_census_boundaries.py` reads Census areas.
- **Between runs**: raw files move through the GitHub Releases raw-data bundle (`fetch_data_bundle.py`, `push_data_bundle.py`).
- **Not used**: Google Places (ADR 0005). The Google place-ID layer (`google_place_ids.py`, `stg_google_place_ids.sql`) is dormant: it is not run, and it stays in the repo.

## Export and publish

- `make app-data` runs `export_app_data.py`, which writes `app/data/venues.json` (committed). It then runs `split_app_data.py`, which writes `pins.json` (pin positions, status and sport: the first file), `map.json` (list, search, filters) and `details.json` (popup fields). Those three split files are not committed.
- `export-venues.yml` runs twice a day when a data change (seeds, models, macros, the export script) has merged to main since the last export. It opens a PR with the refreshed `venues.json`.
- `pages.yml` deploys `app/` and the dbt docs to GitHub Pages on pushes that touch its listed paths, once a day, and by hand.
- Phone numbers are never exported. Home-like pins show no street.

## Readers

- **Static map** (`app/`, MapLibre) loads `pins.json` and `map.json` together (an unfiltered map draws its pins from `pins.json` before `map.json` arrives), then `details.json`. The Ask box (`app/ask.js`) is rule-based: it answers only from `venues.json`, with no model and no database in the browser.
- **`dashboard/`** (Evidence): quality, usage and ops pages.
- **`chatbot/`**: a prototype that calls the Claude API with tools over `venues.json`.

## CI gates (`ci.yml`)

Every PR, push and daily run (plus by hand) runs `dbt build` on the fixtures in `ci/fixtures`, never on live sources. Then the gate scripts in `ci/check_*.py` run: export freshness, seed evidence, regions, sport names, docs hub and scorecard no-regression. A PR that changes only Markdown runs just the docs gates (`ci/docs_only.py`).

## Scheduled watchers and agents

- **Scheduled**: `refresh-checks`, `venue-recheck`, `event-source-watch`, `live-events-watch`, `usage-refresh`, `ask-issues`, `weekly-audit` (also the twice-monthly chain watchdog).
- **Agents**: `issue-to-pr` turns an approved issue into a seed-edit PR. `pr-unstick` labels PRs that conflict with `main` and clears the label once they merge cleanly.
- Claude Code opens PRs and merges them when `dbt-build` is green (rules in `CLAUDE.md`).

Decisions are in `docs/decisions/`.
