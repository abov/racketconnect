# 0066. Per-region, spatially bucketed build

Date: 2026-12-17. Status: proposed. Part of `docs/global_scale_plan.md`.

## Context
`docs/scale.md`: build time grows about quadratically (10x data = 72x time); `int_court_parent` and `int_venue_address` dominate. Extracts query Overpass per state.

## Decision (proposed)
- Add an H3 (or geohash) cell key to courts, parents, places and addresses; spatial joins match on cell + neighbours before the distance test.
- Make heavy models incremental per region and let `build_changed.py` select by region.
- Worldwide OSM from Geofabrik country extracts (the `geofabrik` key in `regions.json`), later minutely/daily replication diffs; Overture stays bbox-filtered parquet reads.
- Re-run `ingestion/bench_scale.py 1 3 10` as the gate: target near-linear growth.

## Consequences
Needs the DuckDB H3 extension (check `adapter.dispatch` fit per ADR 0018). `make eval-match` must show no new wrong merges.
