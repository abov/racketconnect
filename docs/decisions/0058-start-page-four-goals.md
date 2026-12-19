# 0058. Start page: four goals, then one screen per goal

Date: 2026-12-16. Status: accepted and built 2026-12-16 (owner: "Use the sheet's Growing sports, no numbers, and go build it"). Supersedes ADR 0051 (Welcome, Play or Spectate, one narrowing choice at a time). The map, `#scope=` links, dates (0047), social focus (0048) and the "no bookings, no accounts" rules stand; `app/index.html` is unchanged.

## Context
ADR 0051 asked up to three questions in a row (Play or Spectate, a card, a dropdown) before a visitor saw the sport and place questions. The owner wants the front door to match the mission (ADR 0015): pick what you came for, answer on one screen, see the map.

## Decision
1. **Screen 1: "What are you up for?"** Four cards, each a scope in `app/scope.js` (`Scope.GOALS`): **Find a court** (`set.book`), **Find people to play with** (`set.players`), **Watch a match** (`spectate`), **Join in** (new scope `join`). The Find a court line "Tennis, padel, pickleball and 80 more" is the owner's wording.
2. **`join` scope:** open play, clinics and lessons, leagues and tournaments, social nights. Its "kind" chips (`Scope.JOIN_KINDS`) stand for offer letters the map already reads; no new data.
3. **Two panels under the cards.** "Most places to play": the five sports with the most places of their own, counted from the map data on load. "On the rise": `Scope.RISING`, the sports whose `popularity_class` is Growing in `transform/seeds/all_racquet.csv`, shown without numbers. The list is generated from the seed and `ci/test_scope.py` fails when the two differ (after `make sync-sports`, copy the list the test prints). Exporting the class through `ingestion/export_app_data.py` was skipped: it needs a full re-export. A tap on an "On the rise" sport opens that sport's row of the sports list (Learn more, Closest venue).
4. **Also on screen 1:** "Just show me the map", a folded "More" row (hitting walls, lessons, court sizes, experiences, all sports) and the one-line "Or ask in your own words" box.
5. **Screen 2: one screen per goal.** Sport chips (Tennis, Padel, Pickleball, Table Tennis, Badminton, Squash, Racquetball, two rotating "New to you?" sports, Any sport, More sports), one sport at a time; place; day chips where the goal has dates; the rest folded under "More options"; one sticky button with the count.
6. **Removed:** the Welcome and Play / Spectate pages, the stepper, the page-3 dropdown, the side notes ("Did you know?") and the "What can I play near me?" view. Find a court + Any sport + a place replaces it. Old `start.html` links and saved `cc.start` answers still map onto a scope.

## Note 2026-12-16: 25 miles by default once a place is set
Owner 2026-12-16 ("yes, build it with the 25-mile default"). With Use my location, a city or a ZIP set and no distance chosen, the page assumes 25 miles: the count uses it, the link writes `mi=25`, the 25 mi chip shows pressed. Why: a count that ignores the typed place (Fresno + Padel showed the all-regions number) reads as wrong. "Any" switches the limit off and stays off (`ms` in `cc.start` marks a chosen distance; an older saved `mi: 0` without it counts as not chosen). A venue name or unmatched text adds no radius, and neither does the "closest venue" view. `app/index.html` is unchanged.

## Note 2026-12-16: zero within the limit shows the closest place
Owner 2026-12-16 ("when the count is zero, show the closest place instead"). When the count is 0 and a distance limit is in force, the button no longer reads "Show 0 ...". Venue counts: "None within 25 miles. Open the closest: <name>, about N mi", the closest named, non-members place that passes the same filters (sport, offer, indoor/outdoor, lights, free, solo walls), straight-line from the place centre, opened with `sport` + `venue` (no `mi`). Events, experiences and series have no "open this one" link key, so: "None within 25 miles. Show all N ..." and the link drops `mi` but keeps the place. Nothing matching anywhere: "No <sport> places listed yet. Show the map", without the dead filters. The far place is never presented as nearby. GoatCounter: `start-finish-via/closest-venue`, no new event names. `app/index.html` is unchanged. Same day (owner: "shorten the closest-place button so it fits two lines"): the zero-case button is two lines, "None within 25 miles" over "Closest: <name>, about N mi"; only the venue or sport name truncates, the distance never does, and the full sentence is the link's `aria-label` and `title`.

## Honesty rules
- The button says "Show N places to play tennis", not "tennis courts": the number counts places. A picked day drops the number, because the preview count does not apply days.
- "On the rise" is the sheet's label, not measured growth, and the page says so. No availability, player-count or growth claims.
- Find people asks no skill or age questions: "We link to partner apps and local groups. They match you by level and age; we don't list individual players."

## Usage counting
GoatCounter event names are unchanged. Steps are now step 1 (the goals) and step 2 (a goal's screen); `start-intent` gains `join` and no longer sends `near-me`.

## Later map ideas (not built)
Who's playing filter; level filter and free-to-watch flag on watch events; Opening soon filter; list view for watch and join; sourced yearly participation figures.

## Note 2026-12-16 (later): find people and join in widen instead; numbers match the map
Owner-approved phone walk (390x844, Fresno and Los Angeles). Changes to the zero rule above and to the count (start page only; `app/index.html` unchanged):
- Find people and Join in (every `lead=games` pick) no longer fall back to one far venue. With nothing in range the link keeps every key (sport, offer, lead, open, date) and widens to the map's next distance with anything in it (up to 50 mi), then drops `mi`: "None within 25 miles. Show all 175 pickleball places to join in"; find people: "No tennis groups within 25 miles. Partner apps and the nearest groups" (partner apps are not tied to a place). Rules in `Scope.zeroRule` / `widen` / `zeroParams`, tested in `ci/test_scope.py`.
- Courts, lessons and walls still open the closest place, and that link now keeps the filters (offer, on, sport); only `mi`, `near` and `q` go.
- The button's number and noun are what the map's "Your picks" line shows for the link: Watch counts tournaments only, by the picked day ("Show 7 tournaments"); Join in counts places ("Show 16 places to join in"), with the map's league-to-venue link mirrored. Series alone in range: no number.
- The distance in force shows under the place ("Within 25 mi of you · change"); a 50 mi chip is added (the map already reads `mi=50`).
- "Most places to play" leaves out hitting-wall sports (`ws`) as well as sports played on another sport's court. Panel rows are 40 px tall, not 44: at 44 screen 1 no longer fits 390x844 without scrolling.
- 2026-12-17: a drop-down under the place search lists the covered countries, US states and Canadian provinces (built from the regions in the data). It only zooms the map, like the map's own country and state picks: link key `area` (`US`, `CA`, `MX`, `GL`, `IS`, or `US-TX`, `CA-BC`), no filter, no distance limit, count unchanged. The map frames a state or province with no hand-drawn box (the newer states, BC, QC, ON) from its pins.
- 2026-12-17: the drop-down also lists Mexico's 32 federal entities (key `MX-BCN`, `MX-YUC`...). Venues carry no Mexican state, so the list is the outline file's (`mx_state_outline.json`), not built from the pins, and the map frames the entity's outline.
- 2026-12-17: the city lookup (`places.json`) now holds every city of every covered region: Census places (US), Overture localities (Canada, Iceland, Greenland), Mexican localities of 1,000+ people and all municipios, plus any city name a venue carries (`build_places_lookup.py`, `--mx-divisions`, `--gl`, `--fill`; every write ends with the venue-city fill), so every pin's city is searchable. Owner ruling 2026-12-17; lifts the 'pilot cities only' limit of ADR 0034 for the search.
- 2026-12-17: the typed search also offers the drop-down's countries, states and provinces (Yucatán, Texas, Ontario ...), first in the list and labelled by kind; picking one sets the drop-down, same as choosing it there.

## Note 2026-12-17: find people leads to player apps first
Owner 2026-12-17 ("players are looking for individual players, not leagues or groups... each selection needs to make sense with the next option"). Find people (`set.players`) now leads to the apps that match individual players, then groups:
- Screen 2 asks "Which sport do you want to find a player for?" and shows only sports with a player app or a current group behind them (a picked one stays); the button counts the apps the map's players box will list ("Show 9 apps that match tennis players"). No app for the sport: the old group fallback, with honest wording ("Show the nearest groups", or "No racquetball player apps or groups listed yet").
- The country/state drop-down and the typed state picks are gone from this screen (the link writes no `area`): the apps are not tied to a place, and the players box only narrows groups once the map is zoomed to city level, so a state did nothing. "Where?" reads "Where do you play? (for groups near you)"; city, ZIP and Use my location stay.
- The map behind the box: `offer=OD` (open play, drop-in), no leagues. The map's players box lists apps first, then "Or meet people at a group or open play", and re-renders when the map moves, so a city, ZIP or Near me from the start page (which lands after the box opened) narrows and sorts the groups.

## Note 2026-12-17: find people asks no place
Owner 2026-12-17 ("when someone selects find player, remove this from the next page"). Screen 2 of Find people (`set.players`) shows only the sport chips: the "Where do you play?" block (use my location, city/ZIP box) and the distance under "More options" are gone (`filters: ["sport"]` in `app/scope.js`), so the link carries no `near`, `q` or `mi`. The apps are not tied to a place; the map's players box still sorts groups once the visitor zooms to a city there.

## Note 2026-12-17: find people lists the apps on the start page
Owner 2026-12-17 ("when they select show apps, no need to show the map page"). With at least one player app behind the pick, "Show N apps that match ... players" opens an in-page list (`view.k === "apps"` in `app/start.html`): app name (link out, https only), what it does, sports, price note, when we read it. Back returns to the sport screen. A line under the list ("Also see groups and open play on the map") keeps the old map link, shown only when groups exist for the pick. No app for the sport: the button still opens the map's groups. Events: `start-finish-via/show-apps` and `app-link` (the app tapped, no app name).

## Note 2026-12-18: no filters on the start page
Owner 2026-12-18 ("should we remove the filters section from the start page? We only want to get the user to start where they want to begin"; then "yes, build it and ship"). Screen 2 asks only the sport, the place and, for Watch and Join in, the day:
- "More options" is gone: indoor/outdoor, surface, lights and free leave the start page (`filters` in `app/scope.js` now hold only sport, where, date, kind), so its links carry no `on`. The map has all of them. Hitting walls and court sizes ask only the place.
- The distance stays as before (25 mi by default once a place is set, the zero rules above); "change" under the place opens the distance chips in place of the fold.
- The "Pick a country or state" drop-down is gone; typing a country, state or province in the place box offers the same pick (`area` link key unchanged).
- Saved answers for the removed filters (`st`, `sf`, `lit`, `fr` in `cc.start`) are ignored and no longer stored. `app/index.html` is unchanged.


## Note 2026-12-18 (later): screen 1 is the four goals
Owner 2026-12-18 ("simplify screen 1 goal cards to reduce drop-off"; GoatCounter Dec 16-18, directional: about half of start-page opens left screen 1 without a pick, none left screen 2). Screen 1 now shows the four cards, "Just show me the map", the "More" fold and the ask box. "Most places to play" and "On the rise" (with their note) moved into the "More" fold, unchanged; the card lines are shorter ("Apps that match you with players", "Tournaments and games", "Open play, clinics, leagues, socials"; Find a court keeps the owner's wording). No event names change. Recheck the drop-off 2027-01-04.

## Note 2026-12-18 (later): find people is one tap
Owner 2026-12-18 ("simplify screen 2 for find people"). On Find people (`set.players`) a tap on a sport chip, "Any sport" or a typed sport opens that pick's app list at once (same `show-apps` event); the "Show N apps" button is no longer needed for it. A sport with no player app still only gets picked, and the button opens the map's groups as before. The "Which sport?" line is hidden there (the heading asks), and the note is shorter: "Tap a sport to see the apps that match players. We list the apps, not the players." Back from the list returns to the sport chips.

## Note 2026-12-18 (later): join in asks what, which sport and where
Owner 2026-12-18 ("simplify screen 2 for join in"). Join in (`join`) drops the "Which day?" question (`filters: ["kind", "sport", "where"]`): the map's own date picker does it, and without a day the button keeps its number. The rotating "New to you?" sports are not shown there either; "More sports" still finds any sport.

## Note 2026-12-18 (later): watch shows only sports with something to watch
Owner 2026-12-18 ("simplify screen 2 for watch a match"). Watch (`spectate`) drops the rotating "New to you?" sports and shows a sport chip only when that sport has an upcoming event (a picked one stays visible; "More sports" still finds any sport). Sport, place and day stay: the day is the one filter the Watch count applies.

## Note 2026-12-18 (later): find a court is the seven sports and a place
Owner 2026-12-18 ("simplify screen 2 for find a court"). Find a court (`set.book`) hides the "Which sport?" line (the heading "Which sport, and where?" asks it) and, like the other goals, no longer shows the two rotating "New to you?" sports; that row is removed from the page (decision 5's "two rotating 'New to you?' sports" no longer holds). New sports are reached through "On the rise" under More, "More sports" and the ask box.

## Note 2026-12-18 (later): "Just show me the map" lands on the simple map view
Owner 2026-12-18 ("simplify the map page for first-time visitors"). A first visit with no link already starts on the questions; the visitors who skip them ("Just show me the map", or a button with nothing picked) used to land on the full map with every control. Those links now carry `from=start` (`./#all&from=start`), so the map opens its simpler results view (ADR 0045 phase 3): the sport-type chips, Play/Events/Experiences tabs, the sport picker and the filters row stay folded under "More options". With nothing picked the box reads "The whole map", its link "Narrow it down" (back to the questions), and the "Show everything" switch is hidden. The logo link and shared map links are unchanged; `from=start` is never written back.

## Note 2026-12-19: the four cards are named for what you get, and find a court asks the court size
Owner 2026-12-19 ("this should be find a court, find games, find players, and watch games", "court size should show up in addition after the find a court screen"). Screen 1 now reads, in this order: **Find a court** (`set.book`), **Find games** (`join`), **Find players** (`set.players`), **Watch games** (`spectate`). Only the wording and the order change; `Scope.GOALS` and every scope id, link key and saved answer are untouched, so old links and `cc.start` still map on. "Join in" is gone from every visitor-facing string: `scope.join.label` is "Find games", `scope.join.short` is "games", and the result sentences say "places with games" rather than "places to join in" (`ci/fixtures/start_sentences_old.js` moves with them, since this is a deliberate English change, not an i18n conversion). The map's players dialog title follows `start.people` and now reads "Find players". Spanish and pt-BR catalogs move with English.

Find a court gains a third question between the sport and the place: **"Any particular court size?"** with "Any size" (default) and "Pick a court size". Picking it writes `open=court` into the map link, so the map opens its own "Find by court size" picker with the sport and place already set; `set.book` gains a `size` filter in `app/scope.js` and the answer is saved as `sz` in `cc.start`. No new data and no new picker: the sizes, the "fits inside" logic and the honesty caveat are the map's existing ones (ADR 0058 decision 4 put court sizes in the "More" row, which PR #1998 removed, leaving the feature reachable only from the map's Filters popover). `app/index.html` is otherwise unchanged.
