# 0046. "Find my court" first question: what are you here for?

Date: 2026-12-08. Status: accepted (owner 2026-12-10: "finish up the wizard updates"; open questions taken as the recommended defaults below, which the owner can overrule); built 2026-12-10 and closed out (its step 1 is superseded by ADR 0051; the open questions below were settled as the recommended defaults) (#1369 plan, then the start page, map radius, ask.html and dashboard work; dates came in via ADR 0047). Amends step 1 of 0045; the rest of 0045 stands. Step 1's five cards are replaced by ADR 0051 (Play or Spectate, then one narrowing choice). Dates are moved to a separate ADR (owner 2026-12-09).

## Context
Step 1 of the question flow (0045) asks "what" on one screen with five cards: Play ("Find a court near me"), Watch, Try something new, Find people, Experiences. The owner's review on 2026-12-08:
- "Play" covers two needs: joining a game or event that is already on, and finding a court to play on with a group the visitor already has. The flow treats both the same, so a visitor with a group gets open-play results they did not ask for.
- "Find people" is the other side of the first need: someone who has a game and needs players. Today it only switches on open play, drop-in and leagues.
- Practice (hitting against a wall, lessons) has no card, although walls are venues (ADR 0032) and lessons are offered at some venues (ADR 0044).
- Travelling visitors want to know what is open to them at a place on specific dates. Dates are not on the map today, and are handled in a separate ADR (see below).

The owner's proposed first question is "What are you here for?", with the answers below.

## Decision (proposed)
Step 1 opens with one single-choice question, "What are you here for?", one card per answer:

1. **Join a game or event that's on**: open play, drop-ins, leagues and tournaments to join. Opens Play with open play, drop-in and leagues on for step 3.
2. **I need players for my game or event**: the venues and series that run open play, drop-ins and leagues. Labelled "Venues and series that run open play. We don't list individual games or players."
3. **Practice**: somewhere to hit a wall or take lessons or clinics. Walls (ADR 0032) and venues with lessons (ADR 0044; "only what's listed").
4. **Watch a match or event**: the existing Watch & Social results.
5. **Find a court for my group**: courts to book or play on with a group the visitor already has. Court venues sorted by distance; bookings link out (`venue_actions.csv`). We have no live availability.

The first page also asks **where**, so the answer is known before any results show. It applies to **every path** (Play, Watch, Experiences, Find people, Practice and the group court), not only Play:
- **Where**: "Use my location", or a city, ZIP or venue name. A place name sets the map's centre, so a visitor travelling can ask about their destination. Nothing is preselected; no place means everywhere. The location stays on the device as today (never stored or sent).

**When (dates) is not on this page.** A separate ADR adds a date picker for all paths (Play, Watch, Experiences), with the rules for what dates can honestly promise (posted hours, event start and end dates, experiences have no date field in the data, ADR 0036). Owner ruling 2026-12-09: any date can be picked, as far ahead as needed; if nothing is listed for that date, the page says so ("Nothing listed for this date") and does not show other dates.

Where a distance is set, it limits every path. This reverses ADR 0045's rule that Events and experiences are sorted by distance but not limited.

Step 2 keeps the distance and the sport. The where answer shown on the first page carries through to the summary bar and the link (`near`, `mi`). The first page's answers are the only place these are asked; step 2 does not ask them again.

Under the five cards, the first page also has a **text field**, "Or ask in your own words", for a question that isn't on the list. Typed text is routed like a card:
- **Clearly one of the five** (for example "where can I hit against a wall", "I have 4 friends and need a court"): the page shows "Sounds like: Practice. Change?" and goes down that path. The visitor can change it to another card.
- **A racket question about places, gear or lessons** that doesn't fit a card: opens the chatbot (ADR 0033), which answers from our own data and is limited to racket sports.
- **Anything else**: "We can't answer that here. Pick one of the options above." The five cards stay visible; nothing is sent anywhere.

Routing in the first build is by keyword match on the page (no model call, no new data, no stored text). The typed text is not stored or sent except to the chatbot when the visitor chooses it.

The answer is a routing choice, not only a filter: each answer sends the visitor down its own path through the steps.
- **Join** and **I need players**: sport, where, then step 3 with open play, drop-in and leagues on.
- **Practice**: sport, where, then step 3 with walls and lessons or clinics on.
- **Group court**: sport, where, then step 3 with court-only options (no open play or leagues on by default).
- **Watch**: straight to Watch & Social, no step 3 (its filters are for places to play), as in 0045. Where still applies.
- **Experiences**: straight to experiences, no step 3, as in 0045. Where applies through the destination. The distance step is kept, so a visitor can limit trips to a radius.

Each path ends on the same "Your map" step, and every path keeps its own "Skip, show me everything" and "See results now" rules.

Proposed for the owner to rule on (open questions):
- **Try something new** is not a first-screen card in this proposal. It moves to step 2 as "Not sure which sport? Show sports I haven't played". Recommended, because it is a sport choice, not an intent.
- **Experiences** stays a card on the first screen, because it skips steps 2 and 3 and has its own map mode.
- **Join** and **I need players** stay two answers, because they are opposite sides of a game (joining one that exists vs. finding players for one the visitor runs).
- **Travel:** a visitor going to a place on a date. Does it go to places near the destination (proposed), or to Experiences? Proposed: places, because experiences stay their own card for resorts and trips.
- **Text field routing:** keyword match in the first build, or a call to the chatbot for every typed question? Recommended: keyword match first, chatbot only for racket questions that fit no card.

Rules:
- "Skip, show me everything" stays on every step, and the map link is still the only place venues are filtered.
- No new data or filter is needed for the rebuild. Practice relies on walls and the lesson rows already in the export, which are thin (ADR 0044), so the results must say so.
- No claims about game availability, player counts or court availability. Results say "venues and series", never "games".
- No account, no new stored answer. Answers stay in the existing `cc.start` store on the device, as in 0045.

Measurement: `start-intent/<answer>` on the first question, plus the step events from 0045 phase 4. For the text field: `start-typed/<cards|chatbot|none>` (where the typed question went), never the text itself.

## Consequences
- The first screen has six cards, up from five, so the mobile check needs a scroll-fit look before it ships.
- Practice results will mostly show walls until lesson coverage grows (ADR 0044).
- Visitors who want players and visitors who want to join a game land in different results, so the split can be measured on the dashboard.
- Dates for every path wait for the separate ADR; until then the first page asks only where.

## Phases (for the later rebuild, not now)
1. Owner rules on the five answers, the text field and the open questions above.
2. Rebuild the first page in `app/start.html` (intent, where, text field) and its link mapping, then add a line to the 0045 header that points here.
3. Write the separate ADR for dates on all paths (date picker, what dates can promise, experiences with no dates), then build it.
4. Add the `start-intent` events to the usage dashboard (`dashboard` skill).

## Rulings (2026-12-10, recommended defaults the owner can overrule)
1. Try something new moves to step 2 as "Not sure which sport? Show sports I haven't played" (`tier=2,3` with no sport picked).
2. Experiences stays a first-screen card (six cards in all).
3. Join and I need players stay two cards.
4. Travel goes to places near the destination (the where answer), not to Experiences.
5. Text field: keyword match on the page first; only a racket question that fits no card opens the chatbot (`ask.html`, the question passed in the `#` part, so it never reaches a server).

## Build plan (2026-12-10)
One PR, files `app/start.html`, `app/index.html`, `app/ask.html`, `dashboard/pages/usage.md`, `docs/goat_analysis.md`, the 0045 header. No seed or `venues.json` change.
- **start.html step 1**: "What are you here for?" with six single-choice cards (`join`, `players`, `practice`, `watch`, `group`, `trips`), the text field "Or ask in your own words", then where (Use my location, or city, ZIP or venue). Saved answers in `cc.start` migrate: `play` to none, `people` to `players`, `new` to none plus the step 2 toggle.
- **Step 2**: sport chips and typed sport as today, the Try something new toggle, and the distance for every path.
- **Step 3** (join, players, practice, group only): join and players start with open play, drop-in and leagues on; group starts with none. Practice has a two-way choice, "A wall to hit against" (link `solo=1`, no sport) or "Lessons or clinics" (`offer=CLG`), because the map ANDs its filters and cannot show walls OR lessons in one view.
- **Map**: the distance limit (`mi`) also applies to events, social series and experiences (`inRadius` in `eventsFiltered`, `socialFiltered`, `tripsFiltered`; the city centre lookup in `runSearch` for every mode; the "Within N mi" chip shown in every mode). This reverses 0045's Play-only rule; update the 0045 header.
- **Measure**: `start-intent/<answer>` once (leaving step 1 or finishing from it) and `start-typed/<cards|chatbot|none>`; add both to the usage dashboard's "Find my court" section (keep `start-activity` for old data) and `docs/goat_analysis.md`.
- **Checks**: `node --check` on the inline scripts, a Playwright text read of start.html steps 1-3 for each card (no screenshots), `ci/check_docs_hub.py`, full build before the PR.

