# Product brief: what RacketConnect is, why each piece exists, and how to make the page clear (2026-10-22)

Status: **PR 1 and PR 2 built 2026-10-22 (mode names, promise headline, stats to footer, wall note collapsed, About card collapsed, "Filters (n)", short confirmation chip); PR 3 (welcome card) skipped by owner, legends merged into one "Map key" button in the list bar and "Share this place" built 2026-10-22; "Coming up next" strip (the brief's "This week" strip) built 2026-10-22.** Source: `app/index.html` read as text, ADR 0015, `docs/ux_polish.md`, `docs/competitor_scan.md`, `app/data/venues.json` meta (generated 2026-10-22). Builds on, does not replace, the visual polish plan.

**Focus helpers (added 2026-10-22, built in the PR 3 slot): see §4b.**

**Side panel today (decluttered, owner-approved mockup, 2026-12-03; replaces the control layout described in §2-§4):** one page. Top to bottom: logo + "RacketConnect" with an About (i) button; search ("City, state, ZIP or name"; typing a country or state offers a "zoom the map" row; there are no Country or State dropdowns) + a Near me location icon; a row of small Sport type pills (All by default; tick any of Established / Organized / Casual to narrow the whole page, every tab, to those kinds, inferred from the sport sheet); tabs Play / Events / Vacations (everything below belongs to the tab); the sport dropdown (tick list, "All racket sports" first), on Play with a Filters button, its count and Clear; "Find by court size" as the first row of the Filters list, a second way in beside the sport dropdown (opens the court size dialog). Each filter that is on also shows as a removable chip above the box, folded or not. Filters is one list with labels down the side, no second fold and no quick picks: Who, Court (indoor, outdoor, not stated), Surface, Lights (any / lit / unlit / not stated, with an inferred-lit indoor toggle once Lit is picked), Cost (any / free / paid / not stated), Offers, Listing; on desktop the box scrolls if the screen is short. Then the find-people line once a sport is picked. Events has no Filters button: Today and the day picker show inline (the Age drop-down was removed 2026-12-14, ADR 0021). Then the count line with a Key button (the map key, which also says how the court count is worked out); the venue list, two lines a row with the honesty label first. The tagline, totals, credits, analytics note, "we link out, never book or charge" and Project hub are in About; there is no footer, "Find players" button, "Other ways to look" or "Hide list". Phones: logo (opens About), search and Near me float over the map; the sheet holds the rest, and the sport list opens as its own bottom sheet.

## 1. The one-sentence product

> **Find a place to play any racket sport in the western, central and northeastern U.S. (plus British Columbia and a Mexico pilot), see what is on, and find people to play with.**

Three verbs, from the mission (ADR 0015): **Find** (a court), **Watch** (a match or event), **Gather** (people to play with). "Try a new sport" is served by the sport picker and its About card (the separate "Try something new" card was dropped by the owner on 2026-10-21, so it is not proposed here).

Who it is for, in order of how many people they are:
1. **The player who wants a court now.** "Where can I play pickleball / tennis / padel near me?" This is 90% of first visits.
2. **The curious player.** "I heard of padel / squash / pickleball alternatives. Is there any near me?"
3. **The person who wants company.** "Who do I play with? Is there open play, a league, a group?"
4. **The spectator.** "Is there a tournament I can watch?"
5. **The contributor.** "This is wrong / missing, let me fix it." (Small, but it keeps the data alive.)

## 2. What exists today and why (the full breakdown)

Numbers are from the live export of 2026-12-17 (refresh from `app/data/venues.json` `meta`): **46,446 venues** (23,380 with a known name, 9,356 confirmed), **48 of 84 sports** with at least one venue, **219 watch events**, **232 social entries**, **996 hitting walls**, **1,192 link-outs** (leagues, clinics, open play, etc.), 10 player-finding platforms.

| Layer | What it is | Why it exists | Who it serves | Visible to visitor? |
|---|---|---|---|---|
| Venue map (OSM + Overture + hand-curated) | 46k pins across every covered region | The core promise: "every place" (ADR 0015). Without it nothing else matters. | Player, curious | Yes, the map |
| Confirmation levels + "inferred" labels | Confirmed / listed business / guessed name / unnamed | Honesty rule (ADR 0007): never present a guess as fact. This is the trust differentiator against directory sites. | Everyone, silently | Yes, and too loudly (see §3) |
| Sport picker (82 sports) + About card | Pickleball is not the whole story | Sport discovery, tennis and lesser-known sports stay findable | Curious | Yes |
| Link-outs (`venue_actions`) | Website, leagues, clinics, open play, lessons | RacketConnect links out and takes no bookings or payments, so the *action* lives on the venue's page | Player | Yes, in the popup ("Join & follow") |
| Watch & Social view | Dated events (80) plus recurring groups (21) | Answers "what is on" and "who can I play with" without building accounts (social phase A, closed 2026-10-21) | Spectator, gatherer | Yes (mode button) |
| Player platforms + "Find people to play with" | 10 apps/groups linked per sport | Same, link-out only | Gatherer | Yes (line under the sport picker, once a sport is picked) |
| Hitting walls | 927 solo-practice spots | Underserved need, very few sources | Tennis/racquet players | Yes (only when a wall sport is picked) |
| Suggest a change / community form / OSM fix link | Three ways to correct data | Keeps data fresh without owner review; feeds the self-service goal (ADR 0008, 0011) | Contributor | Yes, tucked in popup details |
| "How complete is this data?" | Per-sport coverage table | Honesty about gaps | Skeptic, owner | Yes, in About |
| Pipeline, dbt tests, gold set, address fill, freshness SLA, quality scorecard | Everything under `ingestion/` and `transform/` | Makes the pins trustworthy and keeps them from rotting. It is the engine, not the product. | Nobody sees it | No |
| Scheduled agents / self-service plan | Refresh, triage, link watcher, reader | Long-term goal: runs itself with minimal human review (ADR 0015, 0019) | Owner | No |
| GoatCounter analytics | Anonymous counts | Lets the beta answer "do people actually use it?" (ADR 0013) | Owner | No |

**Why you keep going, in one line:** each layer removes one reason a player would give up. The map answers "is there a court", labels answer "can I trust it", link-outs answer "what do I do next", Watch & Social answers "what is on and who with", community reports answer "who keeps it right". The pipeline and agents exist so that does not depend on you doing it by hand forever.

**The honest product-management read:** most of the work so far (roughly 80%) is the invisible engine, and it is strong. The visible surface grew by accretion: each feature added a control to one side panel. The next best investment is not another data scan, it is making the front door legible. Items 5 and 6 of the roadmap (more facility scans, more coverage leads) can wait without hurting anyone.

## 3. Why the page feels "all over the place" (diagnosis)

Before a first-time visitor sees one court, the side panel shows roughly **20 things**: a stats headline, a tagline, two long mode buttons, a sport dropdown, up to three notes (people to play with, "anywhere" note, wall note), a search box, "Near me", "More filters" (three groups of chips), a sport-info disclosure, "Clear filters", a count, "Hide list", a ring key, then the list, then "Map key", a wall legend and the footer.

Four root causes:
1. **It is built from the data model outward, not from the visitor's question.** Confirmation levels, sources and map keys are the builder's concerns and sit at the same level as "find a court".
2. **The headline is a scorecard.** "10,257 venues · 4,521 named (1,620 confirmed) · 39 of 82 sports found" tells the owner how the data is doing; a visitor cannot act on it, and "named" and "confirmed" are insider words. It is the first thing read.
3. **Four audiences share one panel** (player, spectator, gatherer, contributor), and the player's controls are mixed with the others'.
4. **Legends are scattered** (ring key under the count, map key under the list, wall legend, popup badges), so the visitor has to learn the colour system before trusting any pin.

## 4. Target design: one question at a time

Principle: **answer the visitor's question first; reveal how we know it second.** Nothing is deleted (every honesty label and link stays, per `ux_polish.md` "no detail lost"); things are *moved down a level*.

### Level 1: always visible (the 10-second experience)
```
+--------------------------------------------+
| (C) RacketConnect                   |
| Find where to play racket sports in        |
| California & Nevada.                       |
|                                            |
| [ Places to play ]  [ Events & meetups ]   |  <- two big tabs, plain words
|                                            |
| Sport  [ Pickleball            v ]         |
| [ Search city or venue... ]  [ Near me ]   |
| Filters (3)  v                             |  <- one collapsed row, shows active count
|                                            |
| 42 places in view                          |
| [icon] Rose Park Courts          Confirmed |
|        Santa Barbara · 6 courts            |
| ...                                        |
+--------------------------------------------+
| Map key · How complete is this data? · i   |  <- footer row, one line
+--------------------------------------------+
```
- **Replace the stats headline** with the one-sentence promise. Move the numbers into the "How complete is this data?" dialog and the footer (they become *proof*, not the opener).
- **Mode buttons:** shorter, plainer names. Suggested: "Places to play" / "Events & meetups". (Current "Play, Practice & Partner Up" is 27 characters and wraps on a phone.)
- **Notes under the sport picker** (people to play with, anywhere, wall note) collapse into **one** line with a "Learn more" disclosure, shown only when relevant to the chosen sport.
- **Legends** merge into a single "Map key" button in the footer; the ring key and wall legend live inside it, shown contextually.

### Level 2: one tap (power use)
- **Filters:** Surface, Access (Public / Members), Offers (Clinics, Leagues, etc.). Already collapsed; add the active count to the label ("Filters (2)") and rename "Access and info" to "Who can play" with plain options ("Open to the public", "Members only").
- **Sport About card** and **Find people to play with** stay as disclosures.

### Level 3: inside the popup, in this order
1. Name, one **trust chip** in plain words: "Confirmed", "Best guess: name from park/school", "Unverified". Keep the exact inferred wording one tap down.
2. What you can do: **Plays**, **Website**, **Directions**, **Join & follow** (these are already first; keep).
3. Details, sources and corrections stays collapsed (already correct).
- Group the badges: today up to four badges can stack on one pin; show the single most important one, the rest in the details.

### First-visit welcome (new, small)
A dismissible 3-line card on first load: "Pick a sport, tap a pin, follow the link to play. Pins show how sure we are. We link out; no bookings or payments." Remember the dismissal in `localStorage` (no cookies, no tracking, consistent with ADR 0013; wrapped in try/catch so it still works if blocked).

### Bring the excitement (inside current scope, no new data)
1. **"This week" strip** at the top of Events & meetups: the next 3 events from the 80 already in the export. Shows the project is alive.
2. **Share a place** button in the popup (copies a link that opens centred on that pin). Players recruit players; this is the cheapest growth loop and needs no accounts. (Share-card/OG preview shipped in #321; a deep-link param may already be possible via `?ref=`, check before building.)
3. **"Missing your court? Add it"** as an early, friendly call to action (it already exists as "Suggest a change"; surface it once, in the footer and empty state).
4. **Sport count as a hook:** "39 racket sports with places on the map" as a one-line proud stat in the footer or About, not the headline.

## 4b. Focus helpers for easily distracted visitors (ADHD-friendly; built 2026-10-22)

Goal: help someone who is easily pulled away finish the job (pick a place, get a plan) without losing their place. Design rules from that: fewer choices at once, never make them hold things in their head, make the way back obvious, remember where they were. **Not** engagement tricks: no streaks, notifications, reminders, autoplay or dark patterns. Nothing is sent anywhere; all state is `localStorage` in the visitor's browser (wrapped in try/catch, so the page works with storage blocked), consistent with ADR 0013.

| Helper | What it does | Why it helps |
|---|---|---|
| ~~Shortlist~~ | Removed 2026-11-01 (owner: not useful as built). To come back later as **Favorites**, rebuilt from scratch | n/a |
| **Welcome-back card** | After a Website / Directions / Join link opens in a new tab and the visitor returns (4+ s away), a card says "Welcome back. You were looking at X" with Save / Keep looking | Brings them back to where they were with one tap; correction forms do not trigger it |
| **5-row list** (default since 2026-11-01; was the opt-in Focus mode chip) | The list shows the 5 nearest places with "Show 5 more"; a new map view starts at 5 again. The sport notes and filters stay in their own collapsed sections | Choice overload: 5 rows instead of 40, with no toggle to find |
| **Pick up where you left off** | A return visit with no link restores the last sport / search / filters with a one-line "Start over"; the note goes once they change anything | Removes the "start again from scratch" cost of coming back; a `#venue=` or `#sport=` link always wins. A returning visitor never sees the question flow again |
| **Find my court questions** (ADR 0045, 0058; live 2026-12-08, four goals 2026-12-16) | A first visit with no link opens `start.html`: four goals (find a court, find people to play with, watch a match, join in), then one screen for that goal (sport, place, day where it fits; every other filter is on the map) with a live count, and "Just show me the map" on the first screen; the answers become a normal map link | Fewer choices at once for a new visitor; the full map is always one tap away. Answers stay in the browser; the location is never stored |

New anonymous events (short names only): `welcome-back` (the shortlist and focus events are no longer sent). Possible next steps, not built: a "next best place" button in the popup, a "plan" view (shortlist plus directions), a quiet-map option (no cluster animation). Wall pins and Watch-mode events cannot be saved yet.

## 5. How to ship it (PM view)

**Timing risk (important).** The friends beta is running: replies due 2026-10-28, findings 10-29 to 11-01 (`docs/feedback.md`), and `ux_polish.md` already warns that a redesign mid-beta muddies the feedback. The changes below are *subtractive* (less on screen, plainer words, no restyle), which is lower risk than Option C, but testers should be told the page changed and on what date.

| PR | Change | Size | Check |
|---|---|---|---|
| 1 | Front-door clarity: new headline/promise, stats move to footer/dialog, shorter mode names, single notes line, "Filters (n)", one Map key | Small, `app/index.html` only | Diff every label before/after for 3 sample venues; 375px and 320px; dark mode |
| 2 | Popup: one trust chip up top, other badges into details | Small | Popup text diff: every line still present somewhere |
| 3 | First-visit welcome card + "This week" strip + Share a place | Medium | Works with localStorage blocked; GoatCounter event for each |
| 4 (after beta) | Visual polish Option A (brand colours, sport icons) per `ux_polish.md` | Medium | AA contrast table |

**How to know it worked** (GoatCounter already counts `venue-open`): share of visits that open at least one venue, share that click a link-out, share that change the sport. Baseline before PR 1, compare after. Plus the usability tester in the beta (the one "not into data or apps").

**Parked on purpose:** more facility scans and coverage leads (roadmap 5, 6), anything social phase B. Not needed to make the door clearer.

## 6. Decisions I need from you

1. Ship PR 1 and 2 now (during the beta, tell testers), or wait until findings land on 11-01?
2. Mode names: "Places to play" / "Events & meetups" (suggested), or keep the current ones?
3. First-visit welcome card: yes or no?
4. Headline: replace the stats with the promise sentence (suggested), or keep both with the stats smaller?

## 7. Value proposition and audiences (merged from value_proposition.md, 2026-10-23)


Status: **proposal, no code changed.** Sources: `docs/product_brief.md`, `docs/competitor_scan.md` (2026-10-16/21; re-check before quoting), ADR 0015. Purpose: decide what the page says about why it exists and who it is for, before more visual work. Parts 1 and 2 of the front-end plan (friendly/easy, professional look) then follow from it.

### Why this exists (one paragraph)

Court finders each cover one sport, or only places you can book. Racket players also play on public park courts, hitting walls, rec centers and in sports most apps skip (padel, squash, badminton, table tennis, Pop Tennis, paddleball). RacketConnect is the one free map of all of them, honest about how sure it is, that also shows what to watch and who to play with.

### What other services do not do (our four differences)

Each is already true and backed by the competitor scan; the page should show them, not just claim them.

1. **Every racket sport, one map.** Pickleheads/Places2Play: pickleball. Playtomic: padel/tennis/pickleball clubs. Show it: the sport picker lists the lesser-known sports with a one-line About card.
2. **Every place, not only bookable ones.** Parks, walls, YMCAs and rec centers sit next to clubs. Show it: pins for free public courts are first-class, not hidden behind "book now".
3. **Honest labels.** Confirmed / official / reported with a date; inferred data says so (ADR 0007). Stale data is the known weakness of the directories. Show it: the trust chip and "verified on" date in every popup.
4. **Links out, never books or charges.** No account, no fees, no lock-in: a club's own booking page, league or Meetup is one tap away. Show it: link-outs stay the main button; the About line "We link out and never book or charge".

### Audiences and what each gets

| Audience | Their question | What they get today | Gap (proposal) |
|---|---|---|---|
| **Player** | "Where can I play, with whom?" | Map, filters, Play/Watch/Social, focus helpers | Say the four differences above on the front door in two lines |
| **Club or facility** | "Can people find us, and is it right?" | Free pin, honest label, link-out to their site, suggest-a-change form | A visible "Is this your club? Fix or add your listing" path (reuses the community form; no accounts) |
| **Company** (operators, organizers, brands, chains) | "Can our courts, leagues or events reach players?" | Events and link-outs we find ourselves | An "Add your event or league" path through the same form. Anything paid or promoted needs an ADR first (ADR 0015: no accounts or payments) |

Not promised: bookings, payments, accounts, rankings, paid placement. Clubs and companies cannot buy a better label; a label changes only with public evidence.

### Proposed page wording (draft, not built)

- Front door under the headline, two short lines: "Every racket sport, every kind of court, from free parks to private clubs." / "Labelled by how sure we are. We link out; we never take bookings or payments."
- Footer or About dialog: three short blocks, "For players", "For clubs", "For companies and organizers", each with one sentence and one button (Use the map / Fix or add your listing / Add an event).

### Measures (GoatCounter, already installed)

Share of visits that open a venue and that click a link-out (player value); number of club/organizer submissions through the form per month (club/company value). Baseline first; compare after the front-door lines ship.

### Decisions for the owner

1. Are the four differences the right ones, or is one missing (for example "free, no ads")?
2. Clubs and companies: is a "fix or add your listing/event" path enough for now, or is a paid or featured tier the real goal? (The second needs an ADR; the first needs only text and a button.)
3. Approve the draft wording, then it goes into the front-door PR with the visual polish.
