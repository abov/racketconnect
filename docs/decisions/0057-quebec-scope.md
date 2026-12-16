# 0057. Quebec: one region `QC` (Canada's second province)

Date: 2026-12-16. Status: in progress (groundwork only; extract, research, pins and parity open). Owner asked for the next Canadian province and chose Quebec 2026-12-16; overrides the 2026-11-13 pause on new-state sessions for this province only. Extends ADR 0042 (British Columbia) and ADR 0034 (Mexico).

## Decision
- One region `QC` for the province: OSM relation 61549 (Québec, CA-QC, admin_level 4), bounds checked 2026-12-16 on Nominatim (44.99 to 62.58 N, -79.76 to -57.11 E). `fips` blank, `country` CA, `home_shortcut` "country" (Country dropdown, shared with BC), `defer` true until the owner approves the extract.
- The box overlaps Ontario, New Brunswick, Vermont, New York and Maine; `region_at` tells them apart by polygon (test points in `ci/check_regions.py`: Montreal, Quebec City, Gatineau QC; Ottawa and Burlington not).
- Border polygon: `ingestion/osm_border.py --region QC` (cache `qc_border.wkt`; push it to the raw-data release with the add-border workflow). Outline added to `state_outline.json`.
- Language of `rules` text: English, French place and venue names kept as written, local units as written (as BC and Mexico). Sources: public pages only (Tennis Quebec, Pickleball Quebec, Badminton Quebec, Squash Quebec, padel clubs, city and borough rec pages); Overture + OSM only, no Google data, operator is not venue.

## Open
Scoped extract (`--area quebec`, Overture `--region QC` with `extract_overture_boundaries.py --country CA`, its filter is BC-only now): the owner's go first; subregions (ISO 3166-2 CA-QC regions), places lookup (`build_places_lookup.py --ca` is BC-only), research passes (Montreal first), walls, events, social series, doc sections, `region_parity.py --region QC --strict`. Padel guard: #1763 exempted QC from `assert_padel_has_supporting_signal` (2026-12-16) because 5 name-only padel rows from the first Overture places run blocked the export; the same day four clubs were confirmed on their own pages and one duplicate rejected in `place_sport_overrides.csv`, so the rows pass without the exemption. Open for the owner: remove the exemption (same rule as California).

## Hidden until approved
Owner 2026-12-16: the automatic Quebec pins (202 Overture places from the first `add-region-raw QC` run) stay off the map until the owner approves the extract. `QC` is listed in `hide_unverified_regions` (`transform/dbt_project.yml`), so only hand-added Quebec venues would show; remove it from the list when the owner approves. This is the owner's ruling that ADR 0034's one-rule-for-every-region requires.
