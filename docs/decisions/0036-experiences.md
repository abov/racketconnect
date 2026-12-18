# 0036. Experiences chip (first named Racket sport vacations)

Date: 2026-11-05. Status: accepted and built (owner asked for the chip and chose the scope in chat 2026-11-05). ADR and plan #589, seed, models, tests, export and the `#mode=trips` chip #593 (both 2026-11-05); day camps added #1003 and #1006 (2026-11-26). 14 verified experiences in the 2026-12-09 export; `experiences.csv` has 28 rows, the other 14 stay leads. Camp session dates are shown and filter by day (owner 2026-12-10, ADR 0047, below). Extends ADR 0015 (one map for every racket sport) and 0028/0034 (resort rule).

## Context
Visitors plan trips around a sport (pickleball resorts in Los Cabos, padel at Riviera Maya resorts, Hawaii tennis ranches). The map shows courts and events but has no trip framing. Resorts' courts can already be venue pins (`docs/hawaii_resorts.md`).

## Decision
1. A third top-level mode ("Experiences", `#mode=experiences`, first `#mode=trips`) with its own seed `experiences.csv`, exported as the `experiences` list (first `vacations`) in `app/data/venues.json`; link-out only, no bookings.
2. **Scope: regions already on the map** (Los Cabos, Riviera Maya, Puerto Vallarta, Hawaii, Palm Springs, Scottsdale and the like). No worldwide destinations; revisit after the December beta.
3. Only rows with `evidence` + `verified_on` show; unverified leads stay in the seed. The case-by-case resort rule applies, with `who_can_play` stating guests-only versus bookable by non-guests.

## Consequences
Plan, columns, leads and build order: `docs/experiences_plan.md`. Built as planned, in fewer PRs than the four proposed: ADR (#589), then seed, models, tests, export, chip and layer together (#593), then verified batches (Mexico resorts in #593 and the Quintana Roo/Baja passes #750, #889; day camps #1003, #1006).

## What is built (checked 2026-12-09)
1. **Third mode**: built. `#modeExperiences` (first `#modeTrips`; label "Experiences", title "Experiences: camps, academies, resorts and tours"; renamed from "Vacations" by the owner 2026-12-18 because day camps have no lodging; internal names renamed to `experiences` on 2026-12-18 (seeds, models, tests, the `experiences` list in `venues.json`); the mode is `#mode=experiences` (old `#mode=trips` links and saved start-page picks still open it); ids are md5 of `experience/` + key, used only inside the build) and `#mode=trips` in `app/index.html`, pins and list that follow the sport menu, search and map view; the chip stays hidden while no verified row exists. The first page (`app/start.html`) also offers a "Experiences" path (ADR 0045/0046). Export: the `vacations` list in `app/data/venues.json` (`ingestion/export_app_data.py`, from `mart_experiences`); there is no separate `vacations.json`, and `ci/check_export_fresh.py` fails if a verified row is missing from it.
2. **Scope**: held. All 28 rows are in regions already on the map (Mexico, Hawaii, California, Texas, Arizona). No worldwide destinations.
3. **Verified only**: enforced. The mart keeps `status = verified`; `assert_experiences_valid` fails a verified row without `evidence`, `verified_on` and an https `info_url`, plus bad coordinates and unknown sports; `assert_experiences_no_duplicates` and `ci/check_seed_evidence.py` cover the seed. `who_can_play` is `guests`, `anyone` or `booking` and is shown on each pin.
4. **Link-out only**: held. Each popup has one "Official page" button and no booking or payment.

**Changed since the proposal**: the seed also holds `kind = camp` (day camps, operator is the contact, the pin is the host venue; added 2026-11-26); `kind` is `resort`, `camp` or `academy` so far (`tour` is allowed but unused). **Not built**: the proposed Palm Springs, Scottsdale and Hawaii resort rows (Hawaii has two camps and no resort), and "revisit scope after the December beta".

## Camp dates are shown (owner 2026-12-10, ADR 0047)
Owner 2026-12-10: "yes, show the camp dates". This replaces the 2026-12-09 ruling below. The camp rows keep their session dates in `price_note` (no trim), and `transform/seeds/experience_sessions.csv` holds one start-end pair per session for camps whose own page states them (evidence + `verified_on`; resorts and undated camps have none). The day picker keeps a camp when a session overlaps the picked days; trips with no dates stay, marked "Dates not listed: contact the organiser" ([ADR 0047](0047-date-picker.md)).

### Superseded: dates are out of scope (ADR 0047, owner 2026-12-09)
Experiences carry no dates in our data and we add none: no date columns on `experiences.csv`. The date picker does not filter experiences, and the operator is the contact for dates and availability ([ADR 0047](0047-date-picker.md)). Decided (owner 2026-12-09): the camp rows' `price_note` text still names session dates (for example "Jun 7-11 and Jun 14-18, 2027") and the popup shows it, which 0047's "states nothing about dates" would no longer allow, so the session dates are trimmed from `price_note` when the 0047 date picker is built (phase 3). Not changed yet; the data stays as is until then.
