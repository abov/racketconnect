# 0067. Vector tiles for map pins

Date: 2026-12-17. Status: proposed. Part of `docs/global_scale_plan.md`.

## Context
`app/data/venues.json` is 11 MB and grows with every region; the phone downloads it whole.

## Decision (proposed)
- Export pins as a PMTiles archive (tippecanoe or DuckDB spatial), served from Pages with HTTP range requests; MapLibre reads it natively.
- Popup details fetched per venue (sharded JSON by id prefix) instead of a global `details.json`.
- Search and filters move to a small per-region index loaded on demand.
- Keep `venues.json` as the data product for `llms.txt`/data dictionary and CI freshness checks.

## Consequences
Rework of filters/search that assume all venues in memory; check offline/Near-me flows. Pages file-size limits must be confirmed before choosing one archive vs per-region archives.
