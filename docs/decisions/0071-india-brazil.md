# 0071. India and Brazil: one region each, pins first

Date: 2026-12-18. Status: accepted for Brazil (owner 2026-12-18: Brazil first, English UI for v1, OSM borders, "go ahead"); stage 1 config built, extract queued. India is deferred and needs its own region code (see Decision). Localization is ADR 0072. Extends ADR 0034 (Mexico), ADR 0050 (pins first) and ADR 0068 (country-neutral regions); the "no new countries without a go" rule (ADR 0054 precedent) applies.

## Context
The owner asked to add India and Brazil (2026-12-18). The pipeline is now country-neutral: Overture divisions give city fill outside the US (ADR 0068, 2026-12-17), a country is one `regions.json` entry (`defer` true, ISO subdivision as sub-region), and `ci/region_parity.py --tiers` reports T1 automatic pins, T2 hand-checked metros, T3 full parity. Mexico's Phase 1 cost is mostly paid.

Demand check (GoatCounter, 2026-09-01 to 2026-12-18): 707 visits, 695 from the US, none from India, Brazil or Mexico. There is no demand signal for either country yet.

## Decision (proposed)
- **Brazil first: region `BR`**, the whole country. **India later: `IN` is Indiana**, so India needs another two-letter code (the pipeline assumes two letters and `region_code` is unique); pick it when India starts. India OSM relation 304716 (admin_level 2, bounds 6.55-35.67 N, 67.92-97.40 E, checked 2026-12-18 on Nominatim); Brazil relation 59470 (from memory, to verify on the OSM API before use). `fips` blank, `country` set, `defer` true, `home_shortcut` "country". Sub-region = ISO 3166-2 (`BR-SP`, `IN-MH`, ...).
- **Scope by tier (as ADR 0034):** T1 automatic OSM + Overture pins labelled inferred for each country, then T2 hand-checked metros one at a time, demand-gated. T3 is not planned; parity is per chosen metro.
- **Language:** English UI with local-language search aliases for v1 (owner 2026-12-18); place and venue names stay as written. Portuguese (and later Spanish, Hindi) UI so people in their own country can use the map: ADR 0072.
- **Sports:** no new sports needed. Brazil's beach tennis is in the sheet; frescobol maps to "Frescoball". Cricket and futevolei are not racket sports and stay out. Padel guard applies.
- **Sources:** Overture + OSM for the base; public pages only for research; no Google Places, no logins, no partnership emails. Booking-app listings (Playtomic and local apps) are leads until the venue's own page confirms.
- **One rule for every region (ADR 0034):** automatic pins show labelled inferred, nothing hidden by country. Expect noisy pins at first (Mexico's automatic precision was about 1 in 5) and say "automatic data only" in the app.

## Effort (estimates, not measured)
- **Shared setup, 2 sessions:** two Country dropdown entries, region sentence and About copy (only once pins are live), half-hour time zone (India, UTC+5:30) in "Open now", Brazil's four time zones, postcode note (CEP 8 digits and PIN 6 digits do not collide with US ZIPs; v1 has no postal-code search).
- **Per country, 4-5 sessions:** `regions.json` and `dbt_project.yml` entries, `ci/check_regions.py` border test points (India: Nepal, Bangladesh, Pakistan, Sri Lanka neighbours; Brazil: Foz do Iguacu vs Ciudad del Este, Corumba), outline, places, fixtures; search terms and aliases (India: English club names such as gymkhana and sports complex; Brazil: quadra, arena, tenis de mesa); metro trial; full extract, load, build; reverse geocoding; export.
- **Total for T1:** about 10-12 sessions.
- **T2 metros (optional):** about 1-2 sessions each (Mexico's took about one). Candidates: India Bengaluru, Mumbai, Delhi NCR, Hyderabad; Brazil Sao Paulo, Rio, Florianopolis (beach tennis), Porto Alegre.
- **Waiting time:** extracts need the owner's go; Overpass mirrors failed from the cloud for Greenland, so prefer the Geofabrik country file (`geofabrik` key, `osm_pbf.py`); Nominatim blanks run at 1 request a second (hours per country); an Overture address source's licence is checked before any address ships (Mexico's was proprietary and dropped).
- **Money:** hosting and data $0. Routine source lists for two more countries could add about $8-10 a month against the $20 agent cap (ADR 0019); extend routines only to metros that get research.

## Risks
- **Payload and build time:** `venues.json` is 13 MB for 56.8k pins; two large countries could add 5+ MB and a build-time jump (`docs/scale.md`: 3x data = 7x time). Check ADR 0066 and 0067 status before the full extract.
- **India's borders are disputed.** The outline follows OSM's admin_level 2 relation unless the owner rules otherwise.
- **Low OSM and Overture tagging** for racket venues means thin T1 coverage; cricket grounds and gyms add noise.

## Owner rulings (2026-12-18, in chat)
1. Brazil first; India after.
2. English UI for v1, but plan when and how to localize for people outside the US (ADR 0072).
3. Borders from OSM (India's outline included, when it starts).
4. "Go ahead": build Brazil stage 1 and run its extract (border via `add-border.yml`, then `add-region-raw.yml`).
5. Metros stay demand-gated and unscheduled (ADR 0034 rule), unless the owner names one.

## Built so far (Brazil stage 1, 2026-12-18)
- `BR` in `ingestion/regions.json` (relation 59470 verified on the OSM REST API and Nominatim; border built in 6 s, bounds equal Nominatim's) and the dbt `regions` var; `defer` true.
- Outline in `state_outline.json`, 5,594 Overture localities of 1,000+ people in `places.json` (`build_places_lookup.py --br`; Overture has no `county` subtype for Brazil, municipios are localities; Brasilia is only a macrohood there), Brazil country pick in the app (appears once BR pins exist), `start.html` country list.
- Border test points (Sao Paulo, Rio, Brasilia, Manaus, Florianopolis, Noronha, Foz do Iguacu vs Ciudad del Este, Tabatinga vs Leticia, Santana do Livramento vs Rivera, Asuncion), CI fixture rows, Portuguese search terms (`tenis de praia`, `quadra de tenis`, `raquetebol` ...), five-zone time lookup in `ingestion/opening_hours.py` and `app/opening-hours.js` (approximate lines; replace with a state lookup once BR sub-regions exist).
- Region sentence and About copy stay US/Canada/Mexico-only until BR pins are live (as ADR 0034 and 0070).

## Open
- `add-border.yml` for BR (uploads `br_border.wkt` to the `raw-data` release), then `add-region-raw.yml` for BR (OSM courts, parents, walls, Overture places and addresses; an Overture BR address source's licence is checked before any address ships).
- Load, build, `make app-data`, reverse geocoding and city fill (Overture `locality` polygons; no counties, so a pin outside every locality has no city), venue sub-regions (ISO 3166-2, `BR-SP` ...), pin accuracy check, then the region sentence.
- `venues.json` size and build time after the extract (ADR 0066/0067).
- India: region code, border, Hindi/English search terms, half-hour time zone.
