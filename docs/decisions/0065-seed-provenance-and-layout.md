# 0065. Seed provenance fields and per-region seed layout

Date: 2026-12-17. Status: proposed. Part of `docs/global_scale_plan.md`.

## Context
Fact seeds (`manual_venues.csv` 3.5k rows, `nominatim_addresses.csv` 7k, `venue_place_boundary.csv` 6k) are single files edited by parallel sessions; conflicts are routine. Provenance columns differ per seed.

## Decision (proposed)
- Common columns on fact seeds: `source_id` (ADR 0064), `evidence`, `verified_on`, `confidence`, `added_by` (agent name or `owner`/`community`).
- Split the largest seeds by region (`seeds/manual_venues/<region>.csv`, unioned in staging) so agents in different regions never touch the same file.
- Stable venue ID with a crosswalk table to source IDs (OSM id, Overture id, platform slug) so a recheck updates a row instead of adding one.
- Stay in git + DuckDB (ADR 0018); revisit a hosted DB only if split files still conflict.

## Progress
- Step 1 (2026-12-17): `ci/provenance_audit.py` measures every fact seed (`docs/provenance_audit.csv`): 39 seeds, 18,756 rows; 38% carry a URL in some column, so their `source_id` can be DERIVED from the host (`docs/source_registry.csv`) with no new column; 0 seeds have `added_by`; 8 have a confidence-like column. The rest are script-generated rows (`venue_place_boundary` 6k, `venue_subregion` 3k: a `source` text names the dataset), owner/community/imagery reports (`manual_walls`, `osm_wall_overrides`, `place_sport_overrides`), and rows pointing at another seed's evidence (`venue_address_official`).
- Revised proposal from that: no `source_id` column where a URL exists (derive it); add only `source_kind` (`page | dataset | owner | community | imagery | derived`) to seeds without URLs, and `added_by` going forward via the edit tools, not by backfill.
- Owner 2026-12-17: yes to `source_kind` (no blanket `source_id`).
- Step 2 (2026-12-17): `source_kind` added to `manual_walls.csv` (dataset 637, page 143, owner 11) and `place_sport_overrides.csv` (page 244, unknown 28, derived 18, owner 7, dataset 5), filled from the evidence text by `ingestion/oneoff/add_source_kind.py` (rules: owner > hold-out > named page > community > imagery > dataset; no match = derived). dbt `accepted_values` + `not_null` tests and `ci/check_seed_evidence.py` require it on every row; new rows set it by hand.
- Step 3 (2026-12-17): extended to `osm_wall_overrides` (imagery 269, owner 1), `venue_address_official` (page 262), `venue_court_counts` (page 41, owner 3) and `venue_setting_reports` (empty; new rows from `ci/aggregate_setting_reports.py` must set it, normally `community`).
- The writers set it: `ci/aggregate_setting_reports.py` (community), `ingestion/apply_reader_candidates.py` (page).
- Step 4 (2026-12-17): `added_by` column on `manual_venues`, `venue_actions`, `venue_confirmations`, `venue_setting_reports`, `venue_court_counts` and `venue_setting`; old rows blank (no backfill). The edit tools write their own name: `issue_to_pr` (also via `ci/sync_reports.py`), `aggregate_setting_reports`, `apply_reader_candidates`. `ci/check_seed_evidence.py` allows blank, `owner`, `community` or a tool name; hand edits may leave it blank or write `owner`.
- Owner 2026-12-17: split `manual_venues` only; `nominatim_addresses` and `venue_place_boundary` stay whole (script-written, rarely edited).
- Step 5 (2026-12-17): `transform/seeds/manual_venues/manual_venues_<region>.csv`, 25 files, rows copied byte for byte (`ingestion/oneoff/split_manual_venues.py`). One dbt seed per region; `stg_manual_venues` unions the regions listed in macro `manual_venue_regions()`, and the former seed tests run on it. Scripts read and append through `ingestion/manual_venues_io.py` (seed walkers count the folder as one seed). `ci/check_seed_evidence.py` fails when the files, the macro list, the shared header or a row's region disagree.

## Consequences
One-time migration with `--full-refresh`; seed docs in `docs/working_practices.md` updated; CI test that every fact row has a `source_id`.
