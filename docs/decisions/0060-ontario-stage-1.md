# 0060. Ontario: region `ON`, stage 1 (Canada's third province)

Date: 2026-12-17. Status: in progress (stage 1 only: config plus hand-checked Toronto seed rows; no extract). Owner asked for a scoped Toronto pass 2026-12-17 and approved adding the region; overrides the 2026-11-13 pause on new-state sessions for this province only. Extends ADR 0042 (British Columbia), ADR 0050 (stage 1) and ADR 0057 (Quebec).

## Decision
- One region `ON` for the province: OSM relation 68841 (Ontario, CA-ON, admin_level 4), bounds from Nominatim 2026-12-17 (41.68 to 56.86 N, -95.16 to -74.32 E). `fips` blank, `country` CA, `home_shortcut` "country", `defer` true: Ontario stays out of the default extracts until the owner approves the extract.
- The box overlaps Quebec, Manitoba, Michigan, Ohio, Pennsylvania and New York; `region_at` tells them apart by polygon (test points in `ci/check_regions.py`: Toronto, Ottawa, Hamilton, Thunder Bay, Kenora). Border cache `on_border.wkt` (`ingestion/osm_border.py --region ON`; push it to the raw-data release with the add-border workflow). Outline added to `state_outline.json`, dropped from `us_ca_outline.json`.
- Opening-hours zone: Eastern, Central (Winnipeg) west of 90 W.
- Seed rows (public pages read 2026-12-17): The Pad Toronto (padel), The Jar Pickleball Club, U of T Athletic Centre squash, and the National Bank Open 2027 in `watch_events`.

## Open
Extract (`--area ontario`, Overture `--region ON` with a CA-ON filter in `extract_overture_boundaries.py`), subregions, research passes (Toronto first: public parks and rec courts, padel and pickleball clubs, social events), walls, parity (`python ci/region_parity.py --region ON --strict`).


Places lookup (2026-12-17): `build_places_lookup.py --ca-divisions` added 2,142 Ontario and 2,401 Quebec localities from the Overture divisions (Toronto, Ottawa, Montréal ...), so the start page and map search find them; Quebec had none.
