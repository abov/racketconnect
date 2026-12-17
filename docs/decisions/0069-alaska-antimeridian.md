# 0069. Alaska: a region with two boxes across the antimeridian

Date: 2026-12-18. Status: accepted (owner 2026-12-18: "Multi-box (recommended)"). Extends ADR 0049 (Alaska in scope) and ADR 0050 (stage 1 data layer).

## Context
Alaska's OSM polygon has parts on both sides of 180 degrees: the Aleutians reach past the antimeridian (Attu at about 173 E, Amchitka at about 179 W). A single `[south, west, north, east]` box is either wrong or covers the whole globe between 51 and 72 degrees north, which would pull Chukotka, Siberia and Greenland into every Overture query.

## Decision
- `ingestion/regions.json` gets `extra_bboxes`: a list of further boxes for a region. AK: `bbox` [51.0, -180.0, 71.6, -129.9] (mainland, panhandle, Amchitka) and `extra_bboxes` [[51.0, 172.0, 53.5, 180.0]] (Attu to Semisopochnoi). Every part of the OSM polygon (relation 1116270) lies in one of the two.
- `bbox` stays the main box (home view, metro checks). `overpass.REGIONS[code]["bboxes"]` holds all boxes; the SQL pre-filter, the area tiles, `region_at` and the border check use all of them. `overpass.region_dbt_var` writes the dbt `regions` var entry, with `extra_bboxes` only where a region has more than one box; `ci/check_regions.py` and `ci/region_parity.py` compare the var through it.
- dbt macros `outside_region_bbox` and `outside_all_region_bboxes` loop over the main box and `extra_bboxes`.
- Alaska's home view cannot frame the state (HOME_BOUNDS ends at 62 N, -170 W), so `home_shortcut: "state"`: the state picker (`STATE_BOUNDS`) does it. The Aleutians past 180 are outside that picker view and the About note says so.
- Time zone: the Aleutians west of 169 W and Attu past 170 E keep America/Adak; the rest of Alaska is America/Anchorage (`ingestion/opening_hours.py`, `app/opening-hours.js`).

## Not decided here
Stage 2 (research, walls, events, social, parity) and the extract stay with the owner's go (`defer: true`).
