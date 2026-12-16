# 0051. Start pages: Welcome, then Play or Spectate, then one narrowing choice at a time

Date: 2026-12-11. Status: superseded by ADR 0058 (2026-12-16: four goals, one screen per goal; the `scope` value and its data mapping stand). Was: accepted and built 2026-12-12 (owner: "yep" to reviewing the mockup and giving the go); closed out. Deferred, not planned: day-of-week filter and the "Show: games / groups / venues" toggles, built only if the usage dashboard shows the need. Slice 1 built (`app/scope.js`, the map reads `#scope=`, `ci/test_scope.py`); slice 2 built (`start.html` on `Scope.TREE`); slice 3 built 2026-12-12 (side notes, the two page-1 buttons, dashboard rows). Open questions decided 2026-12-11 (owner: "you pick"); mockup `docs/mockups/start-v2.html`. Replaces step 1 of 0046 (five cards) and the question order of 0045; the map, dates (0047), social focus (0048) and the "no bookings, no accounts" rules stand.

## Context
Today `start.html` opens with "What are you here for?" and five cards (0046), then sport and distance, then filters. The owner wants a friendlier front door and a map that always shows exactly what the visitor last picked, with filters that fit that pick and nothing else.

## Decision (proposed)
1. **Page 1: "Welcome to RacketConnect."** Question "Do you want to play or spectate?" with two cards: **Play** and **Spectate**.
2. **Page 2 depends on page 1.**
   - Play: **Practice**, **Play a set game**, **Find new games & events**.
   - Spectate: **Watch tournaments** (goes straight to its filters; it has no sub-options).
3. **Page 3: one dropdown of options for the chosen card**, plus the filters that fit the current pick.
   - Practice: Private lessons; Group lessons, clinics & camps; Solo: find hitting walls.
   - Play a set game: Find players for my set game; Find set games that need players; Book my own court; Find court sizes for personal games.
   - Find new games & events: Meetup activities; Events to participate in; Open play, leagues, tournaments.
4. **The map follows the last choice only, no more, no less.** A "Show ... on the map" button is on every page. Pressed on page 1 it opens the main map, everything unfiltered; on Play, everything under Play; on Practice, everything under Practice; on "Private lessons", only that. Going back and picking a wider choice widens the map. With no filter set the visitor sees the main map with everything.
5. **Filters show only what is relevant to the last choice** (matrix in the mockup). Sport and where apply to every pick; the rest only where they mean something: date for events, group lessons and watch; day of week for series and meetups; kind (open play, drop-in, leagues, tournaments); indoor/outdoor, surface, lights, free, open now for courts and walls; court size for the size pick. Every filter is optional.
6. **The map gets one `scope` value** (the last choice, e.g. `practice.wall`) plus its filters, instead of the current action + toggles. `scope` maps onto existing data, so no new data is needed for the build (table below).
7. **Reused, not rebuilt:** the "Skip, show me everything" link, the "ask in your own words" box (0046), the date picker (0047), the sport and where answers, and the `cc.start` on-device store.

| Pick | Existing data |
|---|---|
| Private lessons | lesson rows, ADR 0044 (thin; the page says so) |
| Group lessons, clinics & camps | `venue_actions` lessons/clinics, own pages only |
| Solo: hitting walls | walls as venues, ADR 0032 |
| Find players | the find-player apps (`platforms`, what "Find people to play" on the map already shows), then `player_groups`, series and venues |
| Find set games needing players | `social_events`, leagues (0048); venues and series only |
| Book my own court | court venues + booking links out |
| Court sizes | existing "Find by court size" on the map |
| Meetups / Events / Open play, leagues, tournaments | `social_events` kinds, `watch_events` |
| Watch tournaments | Watch & Social, `watch_events` |

## Side blurbs (owner idea 2026-12-11, proposed)
Small optional "Did you know?" notes beside the content, one per spot, never blocking the choice. On wide screens they sit to the right; on phones they sit under the choices. Mockup: `BLURBS` in `docs/mockups/start-v2.html`.
- **Page 1 (first blurb):** "Did you know there are 80+ racket and paddle sports? Want to see which ones you can play in your area, or browse them all?" with two buttons, **What can I play near me?** (sports with a listed venue near the visitor) and **Show me them all** (the sports list, using the sheet's Blurb column). "80+" is deliberate (owner 2026-12-11): `all_racquet.csv` lists 84 today, there may be more, and we have no record of the rest or their rules, so we round down and never type an exact count. This is also the home for "Try a new sport" (see the open question below).
- **Others:** Practice (lessons only where the venue lists them), hitting walls (practise alone), court sizes (a tennis court fits two pickleball courts), Find new games (the "Not sure which sport?" switch), Watch (verified dates only).
- Rules: every blurb states only what we can back, makes no availability or player-count claim, and can be closed or ignored. Wording is a proposal for the owner's review.

### The two page-1 blurb buttons (owner 2026-12-11)
No new data and no new page type: both read the `sports` block of the map data (name, the sheet's blurb, facts, learn/rules/court/gear links), which the map's "About this sport" panel already uses.
- **What can I play near me?** Asks for a place (location, ZIP or city; required), then opens the map with no sport filter and a radius. The map and its sport list show only sports that have a listed venue in range.
- **Show me them all:** a list of every sport in the sheet (84 today) with its one-line description. Each row has **Learn more** (the existing About this sport panel, link-outs only) and **Closest venue** (asks for a place if none is set, then opens the map on the nearest venue for that sport). A sport with no venue says "No venue listed yet" (44 of 82 had one at last count, `app/how-its-built.html`).
- New code is only the list view and "recentre on the nearest venue for this sport"; Near me and the sport filter exist.

## Honesty rules (unchanged from 0046/0048)
- **"Find players" shows every find-player app we already list for the chosen sport** (owner 2026-12-11; the same apps as "Find people to play" on the map, shown first), then groups, series and venues, each linking out. "Find set games needing players" lists venues, groups and series with a link to the organiser. We list no individual players or games, and the labels say "series", not "games".
- No claim of court availability, player counts or game times we do not have; empty results say "Nothing listed" and do not show other dates.
- Practice results say "only what's listed". Thin lesson data (18 CA and 22 TX tennis venues so far) is accepted for launch; more is added later (owner 2026-12-11).

## Open questions: decided (owner 2026-12-11: "you pick", so the recommended defaults)
- **Racket vacation / Try a new sport:** a small "Planning a trip?" link under the page-1 cards keeps vacations. "Try a new sport" lives in the page-1 blurb ("Show me them all") and the "Not sure which sport?" switch in the sport filter.
- **Spectate:** stays a card; page 2 for Spectate is the Watch filters directly, so there is no one-item page.
- **Page 3:** a dropdown, as the owner asked (a native select is fine on phones). Revisit with a card list only if the usage dashboard shows drop-off there.
- **Overlap:** "Find players for my set game" and "Find set games that need players" stay separate options (0046 kept them apart).
- **Existing links:** old `start.html` links and `cc.start` values map onto `scope`.

## Out of scope: rename (separate task, this weekend)
The owner wants everything renamed to RacketConnect, including the repo, and LinkedIn updated. That reverses the "keep `courtconnect` names" part of ADR 0029 and touches the GitHub Pages path (`/courtconnect-ca/`), the DB file, dbt project, env vars, workflows, the project User-Agent in `CLAUDE.md`, the dashboard and GoatCounter URLs. It needs its own ADR and plan (redirects, canonical URLs, secrets) and is not part of this one. LinkedIn is outside the repo.

## Plan
1. Owner reviews `docs/mockups/start-v2.html` and says go; status becomes accepted.
2. Build in `app/start.html` and the map's `scope` handling as one PR. Nothing ships to prod before the review.
3. Update any doc or tool-dictionary row that describes the old five cards.

## Build slices (2026-12-12)
1. **Built: the map's `scope`.** `app/scope.js` is the one tree; each pick maps onto existing link keys (`mode`, `solo`, `offer`, `lead`, plus `open=players|court` for the map's own boxes). `#scope=practice.wall` opens the map on that pick; keys written in the link win. No new data. Day-of-week and the "Show: games / groups / venues" toggles in the mockup matrix have no map filter yet, so the date picker stands in for day; add them only if the dashboard shows the need.
2. **Built 2026-12-12: rebuild of `app/start.html`** on `Scope.TREE`: page 1 Welcome (Play or Spectate, "Planning a trip?" link, the first blurb), page 2 Play's three cards (Spectate skips it), page 3 the dropdown and `Scope.filtersFor(id)` only, "Show ... on the map" on every page, where and distance among the filters; map `cc.start` answers (`join`, `players`, `practice`, `watch`, `group`, `trips`) onto scopes; keep the ask box (routes re-pointed at scopes), the date picker and the usage events (`start-intent/<scope>`).
3. **Built 2026-12-12:** the page-1 blurb buttons ("What can I play near me?", "Show me them all" with Learn more / Closest venue), the other side blurbs, dashboard and `docs/goat_analysis.md` rows, and the 0046 header note.

## Sport tiers in the wizard (2026-12-12, owner: "you decide")
The tier (established / organized / casual, `dim_sport.competitive_tier`) is inferred from the sports sheet only: a world federation, a named governing body, or neither. It says how organized a sport is worldwide, not what a visitor has played or what is near them. In the wizard it did not work: every sport chip carried a tier dot and a legend on every pick (Practice, Book a court, Spectate...), and "Not sure which sport?" sent `tier=2,3`, which drops tennis, pickleball and padel and, because sports played on another sport's courts don't count for a tier, left mostly frontons and paddleball walls.
- **Decision:** the wizard never filters or labels by tier. Sport chips are plain names (still Tennis and Padel first, then a random mix, at most one per family such as Basque Pelota); no legend.
- **"Not sure which sport?"** is now a link to the "Browse all sports" list (each sport's one-line description, Learn more, Closest venue); the "Find new games & events" side note points there too. Picking no sport already means every sport.
- **The map keeps its tier chips** (All / Established / Organized / Casual, labelled inferred), and `#tier=` links still work; only the wizard stops writing them. Old saved `cc.start` answers drop the switch.
