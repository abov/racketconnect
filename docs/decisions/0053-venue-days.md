# 0053. Venue days: which days of the week each venue is open

Date: 2026-12-14. Status: proposed (owner direction 2026-12-14: venue days first, exact hours stay gradual, ADR 0048; `docs/status.md` item 2a). Design only: nothing built, no data touched. Builds on ADR 0043 (hours, Open now / Open at a time) and 0047 (date picker, days only).

## Context
The date picker is days only, so for it "which days" is the useful fact and the exact hours are a bonus. Measured on the committed export (2026-12-14): 32,175 venues; 158 carry hours text (OSM or seed), 132 of them parse into a weekly table (`hs`), 44 come from `venue_hours.csv` (`hv`). The seed has 44 rows, not the 204 written in `docs/status.md` and ADR 0047; fix those numbers when item 2a is next edited. Everything else shows "Days not listed" (`listsDays` in `app/index.html`), and `dayKnown` already hides or keeps those.

## Decision
1. **Where days live: both, layered, one source of truth per venue.** Days are read in this order, the first that has an answer wins, and the basis is kept:
   - **Venue page**: a new `days` column on `transform/seeds/venue_hours.csv` (`Mo-Fr`, `Sa,Su`, `Mo-Su`; the same day syntax as the `hours` column). A row needs `hours` or `days`. A row with `hours` already implies its days (no extra typing; if both are given they must agree). A days-only row has a blank `hours`. Same `source` (https), quoted `evidence`, `verified_on`, same precedence over OSM. Reach today: the 44 existing rows (all have hours, so all have days), plus whatever the research passes add.
   - **OSM `opening_hours`**: derived at export with a days-only reading (new `parse_days` beside `parse` in `ingestion/opening_hours.py`): a venue whose text parses today already has its days in `hs`, so 132 venues need no new code; a looser reading (day selectors only, ignore time words such as `sunrise-sunset`, `dusk`, `PH closed`) may rescue part of the other 26. Ceiling today: 158 venues, about 0.5% of the map. A rule with no day selector means every day in OSM and is read that way.
   - **Unknown**: nothing else. No days from sport, court type or park hours of the city.
   Why a column, not a new seed: one place for "what the venue's page says about when", one evidence rule, one freshness test. Cost: a seed column change (`dbt build --full-refresh`). Neither option reaches many venues by itself; the reach comes from the research passes (one region per session, most-opened venues first, public pages only, ADR 0007 and 0005).
2. **Carrying it.** `mart_venue_finder`: `days_mask` (int, Mo = bit 0 .. Su = bit 6), `days_basis` (`venue_page` | `osm` | null) from the seed row, else from OSM text. Export: one new field, `dw` in `map.json` (same bit order as the series `dw`), written only for a venue that has days but no `hs`; venues with `hs` keep deriving days from the table, so existing rows add no bytes. `hv` keeps its meaning: "the venue's own page is the source of the days/hours shown"; a days-only row has `hv` and `dw` and no `oh`/`hs`. The app's `listsDays` becomes "has `hs`, has `dw`, or has open-play entries".
3. **How the pickers treat a days-only venue.**
   - **Date picker and Open at a time (day)**: picked day in the days: kept, "Open Tue-Sun, hours not listed". Picked day not in the days: out, as known closed that day (basis shown). Unknown: stays, "Days not listed", exactly as today. The picked time is ignored for a days-only venue, and the card says so.
   - **Open now**: stays "open per posted hours" only. A days-only venue open today appears below those, labelled "Open today, hours not listed" and counted apart ("12 open now, 5 more open today with no hours listed"), never as "Open now". Known closed today: out.
   - Holidays, seasons and bookings are not applied; wording stays "per listed days", never "courts free".
4. **Honesty labels, never mixed.** Popup: "Days from the venue's page, verified 2026-12-14" (linked) / "Days from OpenStreetMap, may be out of date" / "Days not listed: check the place's page". No guess is shown as confirmed; unknown is never shown as closed; a derived-from-OSM day never takes the venue-page wording. Rows follow the `venue_hours` skips: seasonal, "by appointment", 24/7 with reservations, stale pages; members-only or club-wide days say so in the evidence.
5. **Checks.**
   - `ci/check_venue_hours.py`: `days` column parses with the shared day reader; a row has `hours` or `days`; when both exist the days equal the parsed hours' open days; evidence still quotes the page and names the days; prints rows with hours vs days-only and the share of pins with days known per region. `ci/test_opening_hours.py` covers `parse_days` (ranges, wrap `Fr-Mo`, `PH off`, `sunrise-sunset`).
   - `assert_venue_hours_valid` (dbt): hours or days present; mask not 0. `assert_venue_hours_fresh` already covers the 90-day warning.
   - `ci/check_export_fresh.py` today requires `oh`, `hs` and `hv` on every seed row, which a days-only row would fail: split it. Rows with hours: as now. Days-only rows: the pin must carry `dw` equal to the row's days, `hv` set, no `oh`. The PR that adds rows re-exports `venues.json`.
   - `ci/test_date_pick.py`: a mask-only venue in the day filter.

## Slices (each one PR; research passes are separate sessions)
(a) seed column, `parse_days`, mart, export, app wording, checks above, with the 44 rows unchanged; (b) days research per region, most-opened venues first (usage dashboard), 10-30 venues a pass; (c) tune the Open now grouping after a week of use.

## Consequences
- Coverage stays thin (about 0.5% today); the unknown state keeps it honest. Days are cheaper to read from a page than hours, so passes should be faster than the hours effort.
- Exact hours remain welcome and win over a days-only row on the same venue (a row may be upgraded by filling `hours`).
