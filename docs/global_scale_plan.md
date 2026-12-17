# Global scale plan

Date: 2026-12-17. Status: draft for the owner to rank. Goal: grow from western US + TX + BC + MX pilot to worldwide, with many more sources (booking platforms, city rec pages, clubs, social groups), while keeping human review low (ADR 0015, ADR 0019). Each workstream has an ADR draft (proposed); nothing is built yet.

## Where it strains today
- **Sources:** OSM and Overture have extract scripts; every other source is hand research written into seeds and scan docs. `docs/event_sources.csv` (~100 rows) and `docs/recheck_queue.csv` (~100) are the only source lists. The recheck pause (to 2027-01-15) shows rechecks cost too much human time already.
- **Seeds:** `manual_venues.csv` 3.5k rows, `nominatim_addresses.csv` 7k, `venue_place_boundary.csv` 6k, all edited by sessions in git; `venues.json` conflicts are frequent enough to need `docs/merge_conflicts.md`.
- **Build:** `docs/scale.md` part 2: 3x data = 7x time, 10x = 72x (2.6 h); `int_court_parent` and `int_venue_address` do near-all-pairs spatial work.
- **US-shaped geography:** Census boundaries for city fill, states as regions, full CA parity before a region is "done", public Nominatim at 1 req/s.
- **App payload:** `app/data/venues.json` is 11 MB and loads whole (split into pins/map/details).
- **Matching:** the gold set is 127 California pairs.

## Workstreams (suggested order)
1. **Source registry + page reader** (ADR 0064): one registry for every source with type, cadence and yield; a common fetch -> change-detect -> extract -> propose interface; turn on the page reader's Claude engine under the spend cap. Social platforms stay link-outs only.
2. **Seed provenance and layout** (ADR 0065): every fact row carries `source_id`, `evidence`, `verified_on`, `confidence`, `added_by`; split large seeds by region to stop conflicts; revisit a small DB only if git still hurts.
3. **Per-region, spatially bucketed build** (ADR 0066): H3/geohash bucket keys on the expensive spatial joins; build and export per region; Geofabrik country extracts or OSM replication instead of per-state Overpass.
4. **Vector tiles for the map** (ADR 0067): PMTiles on static Pages for pins; details fetched per venue or per tile.
5. **Country-neutral regions + tiered coverage** (ADR 0068): Overture divisions / OSM admin boundaries instead of Census; region = country + subdivision with language and units; "done" tiers (automatic pins live -> researched -> parity), so worldwide pins ship before research; geocode from Overture addresses first, self-hosted Photon/Nominatim if needed.
6. **Matching per country**: small gold set per new country; stable venue IDs mapped to source IDs (OSM, Overture, platform slugs) so rechecks update rather than duplicate. Folded into ADR 0065/0066; no own ADR.

## Measures of success
- Rechecks per human hour (target: rechecks need no human unless escalated).
- Build time per region stays flat as regions are added; full build under 30 min at 10x.
- First map paint under 2 s on phone regardless of total venue count.
- Share of venues whose facts trace to a registered source.

## Not changing
Online public sources only, no logins, no Google Places, no partner data, operator-is-not-venue, inferred stays labelled inferred (CLAUDE.md rules).
