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

## Progress
- **Step 1, grid bucketing: done** (2026-12-15, #1536-#1599, before this ADR). Every nearby-point join, `int_court_parent` and `int_venue_address` included, equi-joins on a pure-SQL lat/lon grid (`transform/macros/grid.sql`, no H3 extension, so ADR 0018 holds); output identical, 0 wrong merges. 10x went 158 min -> 1.7 min (`docs/scale.md` part 2).
- **Recheck 2026-12-17** (main at #1832, cloud container, `python ingestion/bench_scale.py 1 3`): 1x 0.7 min (14.8 M address rows), 3x 1.0 min (44.3 M), 5.0 GB peak; slowest `int_venue_address` 12 s at 3x. 3x data = 1.4x time: near-linear, the ADR's gate. `make eval-match`: 0 wrong merges.
- **Next (not started):** per-region incremental models with `build_changed.py --region`, and Geofabrik country extracts. Not needed for build time at today's size; worth it when Overpass per-state extracts or a full rebuild per region change become the cost.
