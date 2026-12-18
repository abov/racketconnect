# 0045. "Find my court": a short question flow before the map

Date: 2026-12-08. Status: accepted (owner 2026-12-08); phases 1-4 built. Step 1 revised by 0046 (what are you here for?, built 2026-12-10); the distance limit now limits every path (Play, Watch, Experiences), not Play only (0046).

## Context
The map shows every filter at once (sport type, Play/Events/Experiences, sports, filters for setting, surface, lights, cost, open now, offerings). New visitors find it a lot to take in. The owner asked for a friendlier first view, modelled on a step-by-step sign-up flow (one question per screen, big tappable cards, a stepper, Previous/Next): answer a few questions, then see a map of only what they asked for, with the full map always one tap away.

Mockup the owner approved: https://claude.ai/artifact/Pe922gYWsq5QRGE95ZwHst (private to the owner).

## Decision
A full-screen question flow shown before the map on a first visit:
1. **What and which sport**, on one screen. Activity cards (Play, Watch, Try something new, Find people, Experiences) and 9 sports on each visit: Tennis and Padel always first, then 7 drawn at random (2 established, 3 organized, 2 casual, the existing inferred tiers), plus a field to type any sport (owner 2026-12-08). The random ones come only from sports with venues of their own (not sports played on another sport's courts). Nothing is preselected; picking none means all sports. "Show other sports" draws again.
2. **Where**: "Use my location" first, or a city, ZIP or venue name, then a distance (5, 10, 25 mi or any).
3. **What matters**, all optional: open now, lights, lessons or clinics, open play, leagues. Cost goes last under "Still filling in" because most places don't list it. Indoor/outdoor is left out until its accuracy is researched (most outdoor courts are inferred).
4. **Your map**: only the matching places, the answers as a summary bar, "Change my answers", and "Show everything".

Rules:
- Every step has "Skip, show me everything". Steps 2 and 3 also have a prominent "See results now" button that shows results for the answers so far.
- A live "N places match" count on each step.
- Returning visitors land on their saved view (the existing "pick up where you left off"). A link that names a sport, place or mode skips the flow, so shared links and search engines are never blocked by questions.
- No accounts, no sign-in, no personal details. Answers stay on the visitor's device. The location is never stored or sent (as with Near me today).
- Labels stay honest: filters with thin data say so ("only what's listed").

The flow ends by opening the existing map with a link (`index.html#...`), so the map remains the single place that filters venues.

## Phases
1. **Every answer as a map link (built).** The link (`#` part) already carried mode, sports, filters (`on`), open now/today/at a time, age, offerings (`offer`) and search text (`q`). Phase 1 adds:
   - `tier=1,2,3`: the sport-type buttons (Established, Organized, Casual).
   - `mi=5|10|25|50`: only places within that many miles of the searched ZIP or city (Census place point, `data/places.json`) or of the Near me position. Shown as a removable "Within N mi" chip, counted in "Filters (N on)", cleared by Clear. With no centre yet the chip says so and filters nothing.
   - `near=1`: runs Near me when the page opens from a link (never from a restored last visit, so a return visit does not ask for the location by itself). Written back only while a distance limit uses the Near me position; the position itself is never in the link.
2. **The question screens (built)**: `app/start.html`, mobile-first. Its answers become an `index.html#...` link (sport, `tier=2,3` for "Try something new" with no sport, `q`, `mi`, `near=1`, `on=opennow,lit,free`, `offer=` C/L/G, O/D, E; "Find people" turns on open play, drop-in and leagues). Live counts are a preview from the same data and match the map. Watch and experiences skip step 3 and the distance (not limited there). Answers stay in `localStorage` (`cc.start`); the position never does. `index.html` sends a visitor there only when it opens with no `#` link, no `?` query, nothing saved (`cc.hash`) and not a crawler; every way out of the questions carries a `#` link (`#all` = everything), so they never loop. Also fixed: a city with a distance limit now centres even when no venue name matches the filters, and the tier filter keeps sports with no surface data.
3. **Simpler results view (built)**: start.html links add `from=start`; only then does the map show "Your picks": the answers as chips (read from the map's own state), "N places match your picks", "Change my answers" (back to start.html, answers restored) and a "Show everything" switch (runs the map's Clear; off again restores the picks). The tabs, sport type, sport picker, Filters and filter chips are folded until "More options" (or Show everything). A note says hours, lights, cost and offerings show only what is listed. The map never writes `from=start` back, so a reload, a copied link or a shared link opens the usual map.
4. **Measure (built)**: `app/start.html` loads the same GoatCounter counter as the map (Do Not Track, owner flag, no cookies) and sends `start-open/<first-visit|change|link>` (`index.html` adds `#first` when it sends a first visit, `#change` on "Change my answers"), `start-step/step-N` once per step reached, `start-finish/step-N` with `start-finish-via/<button>`, `start-skip/step-N` (Skip or the logo), and on finish the activity card and sports picked. Never the place, distance or location. On the map: `results-show-all` (Show everything turned on) and `results-more` (More options). Usage dashboard: "Find my court" questions (started, finished, skipped, completion rate, drop-off by step); event list in `docs/goat_analysis.md`.

## Consequences
- Any combination of answers is a shareable, bookmarkable link, with or without the question flow.
- The distance limit applies to Play only for now; Events and Experiences still sort by distance but are not limited.
- A skill-level question is not asked: there is no level data yet.
