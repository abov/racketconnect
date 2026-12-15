# 0055. Iceland: one region `IS`

Date: 2026-12-15. Status: in progress (data layer and outline only; research, extract, pins and parity open). Owner "go on Iceland as a full region" 2026-12-15; overrides the 2026-11-13 pause on new-state sessions for this country only. Extends ADR 0034 (Mexico) and ADR 0054 (Greenland); plan in `docs/greenland_iceland_plan.md`.

## Decision
- One region `IS` for the whole country, modelled on `MX` and `GL`: OSM relation 299133 (Ísland, admin_level 2, ISO3166-1 IS), verified 2026-12-15 on Overpass (openstreetmap.fr mirror; bounds 63.09 to 67.35 N, -25.01 to -12.80 E). `fips` blank, `country` IS, `home_shortcut` "country" (Country dropdown), `defer` true until the owner approves a scoped extract.
- Reykjavik sits inside Greenland's bounding box; `region_at` tells them apart by polygon (test points in `ci/check_regions.py`).
- Subregion key = ISO 3166-2 (IS-1 to IS-8, the eight landshlutar) in `venue_subregion.csv`.
- Outline: the country line goes into `state_outline.json`; the eight region lines leave `is_gl_outline.json`.
- Language of `rules` text: English, local names (Icelandic) kept, local units as written, as for Mexico, BC and Greenland.
- Sources: public pages only (federations TSÍ tennis, BSÍ badminton, SSÍ squash, PSÍ padel, BTÍ table tennis, club pages). Overture + OSM only; no Google data; operator is not venue. Iceland has about 380,000 people: expect a modest venue base and research it before promising coverage.

## Open
Scoped extract (`--area iceland`, Overture `--region IS`: the owner's go first), research passes, subregions, ZIP/postcode and places, region sentence, `region_parity.py --region IS --strict`. See the PR.

## Raw data and the padel guard (2026-12-15)
The Iceland raw files (`osm_courts_is.csv`, `osm_parents_is.csv`, the 5 Overture places) are loaded locally but not yet in the `raw-data` release CI reads (`make push-data ARGS=--push`, the owner's step after an extract). Until they are, CI sees only the hand-added IS rows. Once they are pushed, add this row to `place_sport_overrides.csv` (the padel guard needs it; CI rejects an override whose place it cannot see, so it cannot go in earlier): `09bd9b7f-e006-40c3-a5c8-30078005dd51,Padel,reject,<Overture name-only record Padel Iceland, Köllunarklettsvegur 1; only a SimplyBook booking page, no courts named; lead is-padel-iceland>,2026-12-15`.
