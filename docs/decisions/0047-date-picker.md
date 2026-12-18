# 0047. Date picker for every path: what a date can honestly promise

Date: 2026-12-09. Status: built and closed out (slice 2 landed 2026-12-11: "Nothing listed for this date" with nearest listed days as separate buttons; wider time window is moot while the picker is days only, wider area stays the existing distance control); open questions decided (rulings below, 2026-12-09); experiences decided (owner 2026-12-09: no dates, contact the operator), then overruled (owner 2026-12-10: "yes, show the camp dates"; camps with stated session dates are filtered by day, see Experiences below). Ruling 6 overruled (owner 2026-12-10: "add the day picker to the start page"): `start.html` asks the same day choice, days only, see ruling 6. Split out of 0046 (owner 2026-12-09): the first page asks where; dates are asked here. Experience dates are an open question (below) because the data has none today.

## Context
ADR 0046 puts "where" on the first page and moves "when" out. Visitors travelling need to ask "what is open on these dates at this place", for every path: Play, Watch, Experiences, Find people, Practice and the group court. Today the map has only "Open now" and "Open at a time" (ADR 0043), with no date.

What the data can support today (`app/data-dictionary.md`):
- **Venues**: posted weekly hours in `hours` (ADR 0043, `venue_hours`): 44 seed rows from venue pages plus OSM hours, 158 venues with hours text in all (2026-12-14), with a time zone per row. Most venues have no hours listed.
- **Events** (181): start and end dates `s`/`e` and a date status `d`. Some have no dates.
- **Social series** (170): recurring; weekdays `dw` and clear start-end times `hs` only where the wording states them.
- **Experiences** (14): no date field at all (ADR 0036). A trip cannot be filtered by date.

Nothing in the data says which courts are free on a date. Bookings stay with the venue and link out.

## Decision (proposed)
A date picker on every path, with these rules:
1. **Input**: one date, or a date range (for a trip). Quick choices "Today" and "This weekend". Any date can be picked, as far ahead as needed (owner ruling 2026-12-09).
2. **Nothing listed for that date**: the page says "Nothing listed for this date" and shows no results from other dates. No silent fallback. It then offers alternatives as separate choices, never as results for the picked date:
   - **Nearest listed dates**: "Next listed: Sun 13 Dec, 3 places" (and the previous one), each a button that changes the date.
   - **Wider time window**: the same date with the time window removed, where that finds listings.
   - **Wider area**: the same date and sport with the distance raised one step, where that finds listings.
   - **Any other date**: the picker stays open.
   Each alternative is labelled with what it changes, so the visitor always knows which date and area the results are for.
3. **Play (venues)**: a venue matches when its posted hours cover the picked weekday and time window (ADR 0043, read in the venue's own time zone). Venues with no posted hours are shown by default, labelled "Hours not listed" and counted apart ("14 places match. 40 more have no hours listed"). A toggle hides them (owner ruling 2026-12-09: show by default).
4. **Watch (events)**: an event matches when the date falls between its start and end dates. Events with no dates show only with "Dates not listed". Recurring social series match when the picked weekday is in `dw`, and the time window matches `hs` where stated; otherwise "Time not listed".
5. **Experiences**: a camp matches when any of its stated sessions overlaps the picked days; trips with no stated dates stay, marked "Dates not listed: contact the organiser" (owner 2026-12-10, see Experiences below).
6. **Every result says what it is based on**: "Posted hours: Sat 8am-9pm", "Event dates from the organiser". Camps show the session dates from their own page (see Experiences below). No result implies a court is free or a booking is possible. Booking links go to the venue.
7. **Privacy**: dates are kept in the link and in the existing device store (`cc.start`), like the place. Nothing is sent to a server. Analytics record only the kind of date (`start-date/today|weekend|date|range`), never the date or the place.
8. **Time zone**: each venue or series uses its own zone (`z`, inferred; ADR 0043). The picker shows the zone when it differs from the visitor's.

## Experiences: camp session dates are shown (owner ruling 2026-12-10)
Owner 2026-12-10, in their words: "yes, show the camp dates". This overrides the 2026-12-09 ruling below and cancels the planned `price_note` trim (slice 3, ruling 7).
- Session dates stay in the camp rows' `price_note`, untouched.
- Structured dates live in a new seed, `transform/seeds/experience_sessions.csv`: one start-end pair per session, only for camps whose own page states them, each with `evidence` + `verified_on`. Resorts and "dates not posted" camps get no rows; nothing is guessed. `stg_experience_sessions` -> `mart_experience_sessions` -> `vacations[].ss` in the export; `assert_experience_sessions_valid` checks the keys, kinds and dates.
- With a day picked, the Experiences tab keeps a camp when any session overlaps the picked days (`DatePick.tripStatus`, tested in `ci/test_date_pick.py`). Trips with no stated dates stay, marked "Dates not listed: contact the organiser". The trip popup lists the upcoming sessions and says availability is not known.

### Superseded: no dates, the operator is the contact (owner ruling 2026-12-09)
Experiences carry no dates in our data, and we do not add any (no new seed, no date columns on `experiences.csv`, ADR 0036). The date picker does not filter experiences, and the page states nothing about a trip's dates or availability. Each trip shows its operator's link with a friendly line such as:

> For dates and availability, please contact this trip's organiser directly. Their details are on their page.

This is the honest answer and costs no data work. A later ADR can revisit it if a traveller need shows up often enough to justify verified rows.

## Consequences
- The picker works for Play, Watch and the group court with data that already exists. Coverage is thin where posted hours are thin (44 `venue_hours` rows, 158 venues with any hours text; most venues have none), so the page says so and counts the gap.
- Camps carry the session dates their own page states (owner 2026-12-10); resorts and undated camps carry none, and the organiser stays the source for availability.
- Nothing new is stored or sent. Dates stay on the device and in the link.

## Phases (for the later build, not now)
1. No-hours venues: decided, shown by default with a hide toggle (owner 2026-12-09). Experiences are decided (no dates; contact the operator).
2. Build the picker on Play and Watch from existing hours, events and series data, with the "based on" labels and the "Nothing listed" rule.
3. Add the operator contact line to experience results. No seed work.
4. Add `start-date` events to the usage dashboard (`dashboard` skill).

## Build plan (scoped 2026-12-09, owner approved the scoping; nothing built)
No new data or export fields are needed: venue `hs/oh/hv/op`, event `s/e/d/z` and series `dw/hs/z` already carry what the rules use. Pure date logic goes in a new `app/date-pick.js` so node can test it (`ci/test_date_pick.py`, wired into `ci.yml` beside `test_open_play.py`). Four PRs, in order; each is one theme.

**Data gaps the picker must label** (export of 2026-12-09):
- Events, 181: 2 have no dates ("Dates to be confirmed"); 11 are `dates_not_confirmed`, 9 of them with placeholder dates that would match silently (the map never reads `ev.d` today); 94 have ended and are hidden (`isUpcoming`); 87 are upcoming, the furthest ending 2027-12-05.
- Series, 170: 99 have days (`dw`), 82 have times (`hs`), 17 have days but no times, 71 are unreadable (27 of them season or month wording).
- Venues, 29,795: 123 have parseable hours and 10 have open-play windows, so about 133 (0.4%) can be evaluated; the rest show "Hours not listed" and a count.
- Experiences, 14: no dates; 7 camp rows carry session dates in `price_note`.

**Slice 1: one picker on a calendar-date model** (merges the two pickers, ADR 0043 next slice b; Decision items 1, 3, 4, 8).
- Replaces `#whenDay/#whenTime/#whenZone` and `#wDay/#wTime/#wZone` (`app/index.html`) with one control for Play and Watch: Now, Today, This weekend, a date, a range, plus the time window and zone. Adds `date=` to the link; old `at=`, `today=` and `now=` links keep working.
- Files: `app/index.html`, `app/open-play.js` (export a date-to-instant function), `app/date-pick.js`, `ci/test_date_pick.py`, `docs/tools_and_strategies.md` row, hub. No `venues.json`. Size M-L; risk high (shared hash and state in a 2.7k-line file with no browser tests; verify by reading page text).

**Slice 2: the honesty layer** (Decision items 2, 3, 4, 6).
- "Based on" label on every result; venues with no hours shown by default with a hide toggle and a separate count (today "Open now" and "At a time" drop them); "Nothing listed for this date" with no fallback; alternatives as separate buttons (nearest listed dates, wider time window, wider area); events with unconfirmed or missing dates shown apart with "Dates not listed".
- Files: `app/index.html`, `app/date-pick.js`, tests for the alternatives. No `venues.json`. Size M; risk: the nearest-date scan stays cheap and is never shown as results for the picked date.

**Slice 3: experiences** (phase 3, Decision item 5). Replaced 2026-12-10: the owner chose to show camp dates (see Experiences above); built as the `experience_sessions` seed and the camp day filter, no `price_note` trim. The plan below is kept for the record.
- Operator contact line in `tripNode` and the trip list rows; trim the session dates from the 7 camp rows' `price_note` in `transform/seeds/experiences.csv` (owner 2026-12-09, ADR 0036); update the 0036 and 0047 headers.
- `venues.json` must be committed: full `make build`, `make app-data`, `ci/check_export_fresh.py`. Size S; risk: camp dates are what a camp visitor wants, so the contact line has to carry it. Can ship before slice 2.

**Slice 4: remember and measure** (phase 4, Decision item 7).
- The date goes into `cc.start`, the map's `cc.hash` and the link, with past dates expired. Analytics send `start-date/today|weekend|date|range` only; add the event to `dashboard/pages/usage.md` and `docs/goat_analysis.md`.
- Files: `app/index.html`, `app/start.html` (only if dates belong there), the two docs above. No `venues.json`. Size S.

Out of scope: 0043 slice (c), the unparseable series wording, is a separate data PR.

**Rulings (owner delegated to Claude's suggestions, 2026-12-09)**: rulings 1, 3, 6, 7 and 8 were Claude defaults the owner delegated, so the owner can overrule them. Rulings 2, 4 and 5 are Claude's suggestions too; 4's "no limit ahead" is the owner's own (2026-12-09).
1. "Nothing listed for this date" fires when no posted-hours venue, dated event or day-matched series matches. Venues with no hours are still shown below as "N more have no hours listed" (hide toggle as decided) but do not count as listed.
2. A range matches a venue if it is open on any day in the range at the chosen time window; the result says which days.
3. "This weekend" = the next Saturday and Sunday in each place's own time zone; if today is Saturday or Sunday, the current weekend from today on.
4. Earliest pickable date is today; no limit ahead (owner 2026-12-09). The map keeps hiding ended events.
5. The 9 placeholder-date events with `d = dates_not_confirmed`, and the 2 with no dates, are listed apart as "Dates not confirmed" and never counted as matches.
6. ~~The picker lives on the map only.~~ Overruled (owner 2026-12-10): `start.html` step 2 also asks "Which day?" (Any day default / Today / This weekend / A date / A date range, days only, earliest today; `app/date-pick.js` reused). A pick goes into the map link as `date=` (`DatePick.serialize(DatePick.dayOnly(...))`) and is remembered in `cc.start` like the place; a saved date in the past expires to Any day. Analytics: `start-date/<today|weekend|date|range>` only, never the date or the place (item 7). ADR 0046's "dates off the first page" no longer holds for this one question.
7. The experience contact line is always shown on every trip. ~~The `price_note` trim removes session dates and the "almost full" availability note; times of day stay.~~ Cancelled by the owner 2026-12-10 ("yes, show the camp dates"): the dates stay.
8. Keep the "My time / Each place's time" select; show the zone label when a place's zone differs from the visitor's.
