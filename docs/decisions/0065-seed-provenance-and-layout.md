# 0065. Seed provenance fields and per-region seed layout

Date: 2026-12-17. Status: proposed. Part of `docs/global_scale_plan.md`.

## Context
Fact seeds (`manual_venues.csv` 3.5k rows, `nominatim_addresses.csv` 7k, `venue_place_boundary.csv` 6k) are single files edited by parallel sessions; conflicts are routine. Provenance columns differ per seed.

## Decision (proposed)
- Common columns on fact seeds: `source_id` (ADR 0064), `evidence`, `verified_on`, `confidence`, `added_by` (agent name or `owner`/`community`).
- Split the largest seeds by region (`seeds/manual_venues/<region>.csv`, unioned in staging) so agents in different regions never touch the same file.
- Stable venue ID with a crosswalk table to source IDs (OSM id, Overture id, platform slug) so a recheck updates a row instead of adding one.
- Stay in git + DuckDB (ADR 0018); revisit a hosted DB only if split files still conflict.

## Consequences
One-time migration with `--full-refresh`; seed docs in `docs/working_practices.md` updated; CI test that every fact row has a `source_id`.
