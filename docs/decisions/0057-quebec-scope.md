# 0057. Quebec: one region `QC` (Canada's second province)

Date: 2026-12-16. Status: in progress (extract approved by the owner 2026-12-16 and running; research, parity open). Owner asked for the next Canadian province and chose Quebec 2026-12-16; overrides the 2026-11-13 pause on new-state sessions for this province only. Extends ADR 0042 (British Columbia) and ADR 0034 (Mexico).

## Decision
- One region `QC` for the province: OSM relation 61549 (Québec, CA-QC, admin_level 4), bounds checked 2026-12-16 on Nominatim (44.99 to 62.58 N, -79.76 to -57.11 E). `fips` blank, `country` CA, `home_shortcut` "country" (Country dropdown, shared with BC), `defer` dropped 2026-12-16 when the owner approved the extract (QC is in the default all-region extracts, as BC).
- The box overlaps Ontario, New Brunswick, Vermont, New York and Maine; `region_at` tells them apart by polygon (test points in `ci/check_regions.py`: Montreal, Quebec City, Gatineau QC; Ottawa and Burlington not).
- Border polygon: `ingestion/osm_border.py --region QC` (cache `qc_border.wkt`; push it to the raw-data release with the add-border workflow). Outline added to `state_outline.json`.
- Language of `rules` text: English, French place and venue names kept as written, local units as written (as BC and Mexico). Sources: public pages only (Tennis Quebec, Pickleball Quebec, Badminton Quebec, Squash Quebec, padel clubs, city and borough rec pages); Overture + OSM only, no Google data, operator is not venue.

## Open
Scoped extract (`--area quebec`, Overture `--region QC` with `extract_overture_boundaries.py --country CA`, its filter is BC-only now): approved by the owner 2026-12-16, `add-region-raw QC` workflow running that day; subregions (ISO 3166-2 CA-QC regions), places lookup (`build_places_lookup.py --ca` is BC-only), research passes (Montreal first), walls, events, social series, doc sections, `region_parity.py --region QC --strict`. Padel guard: same rule as California, no Quebec exemption (owner 2026-12-16). #1763 exempted QC for a few hours because 5 name-only padel rows from the first Overture places run blocked the export; four clubs were then confirmed on their own pages and one duplicate rejected in `place_sport_overrides.csv`, and the exemption was removed.

## Pins shown (extract approved)
Owner 2026-12-16: the automatic Quebec pins were hidden for a few hours (`QC` in `hide_unverified_regions`, `transform/dbt_project.yml`) until the owner approved the extract the same day. `QC` is off that list again: Quebec follows ADR 0034's one rule, automatic pins show labelled inferred.
