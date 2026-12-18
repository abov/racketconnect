# Experiences chip (first named Experiences; draft)

Drafted 2026-11-05 from the owner's idea in chat: a separate top-level chip for experiences (camps, academies, resorts and tours). Data layer and chip built 2026-11-05 (seed, models, tests, export; `#mode=experiences` (old `#mode=trips` links still work) in `app/index.html`, chip hidden while no verified row exists). The Mexico rows are unverified leads from search results, kept in the seed as `status = lead` and not exported.

## Proposal

- **Chip:** a third mode beside "Places to play" and "Events & meetups" (`index.html`, the `modePlay` / `modeWatch` pattern; `#mode=experiences` (old `#mode=trips` links still work)). It shows experience pins on the map and a list below, filterable by sport, link-out only (no bookings, ADR 0007 rules unchanged).
- **Data:** new seed `transform/seeds/experiences.csv`, one row per offer, exported to `app/data/vacations.json` (never built; the list is `experiences` in `venues.json`) (like `watch_events.csv` -> events). Columns: `experience_key, name, kind (resort | camp | academy | tour), destination, country, lat, lon, sports, who_can_play (guests | anyone | booking), price_note, info_url, evidence, verified_on, status (verified | lead)`.
- **Honesty:** only `verified` rows (own page or a dated news item, with `evidence` + `verified_on`) show; `lead` rows stay in the seed. Same bar as the border pilot.
- **Not a duplicate of venues:** a resort's courts can stay a venue pin (as in `docs/hawaii_resorts.md`); the experience row is the trip framing (stay + play, camps, clinics) and links to the venue where one exists.

## Decisions

1. **Scope (owner, 2026-11-05):** regions already on the map only; no worldwide destinations yet. Recorded in ADR 0036 (proposed).
2. **Resorts.** The case-by-case resort rule applies: list what non-guests can book, flag guests-only (`who_can_play`).
3. **Chip label:** "Experiences" (owner 2026-12-18), always shown with "camps, academies, resorts and tours" so visitors know what it holds.

## Mexico leads (checked 2026-11-05: Club Med Cancun, both Sandos resorts and Four Seasons Punta Mita are now `verified` in the seed; the rest stay leads, reasons in each row's `evidence`)

| Lead | Where | Sports (as reported) | Source |
|---|---|---|---|
| Hard Rock Los Cabos | Los Cabos | Pickleball, 4 courts | [Visit Los Cabos](https://www.visitloscabos.travel/blog/post/ace-your-next-getaway-with-los-cabos-thriving-court-sports-scene/) |
| Montage Los Cabos | Los Cabos | Pickleball, free courts and clinics | same |
| Club Med Cancun | Cancun | Pickleball | [Club Med](https://www.clubmed.us/l/pickleball-cancun) |
| Mayakoba | Riviera Maya | 4 tennis, 1 pickleball | [TravelAge West, Nov 2023](https://www.travelagewest.com/Travel/Mexico/where-to-play-pickleball-in-Mexico) |
| Sandos Caracol Eco, Sandos Playacar | Riviera Maya | Padel and pickleball (opened 2024) | [Sandos press release](https://www.sandos.com/sites/default/files/2024-05/Playacar%20and%20Caracol%20Pickleball%20Courts%20Press%20Release%20_0.pdf) |
| Villa del Palmar | Puerto Vallarta | Pickleball | [Villa del Palmar](https://vallarta.villadelpalmar.com/blog/news/spend-a-great-day-playing-pickleball) |
| Four Seasons Punta Mita | Punta Mita | Tennis | [Tennis Resorts Online](https://tennisresortsonline.com/places/four-seasons-resort-punta-mita-mexico/) |
| All4Padel Playa | Playa del Carmen | Padel, 4 courts | [Padelbrowser](https://www.padelbrowser.com/clubs/directory?states=ROO) |

Beach tennis: no Mexican club found in two searches (Cancun, Playa del Carmen, Tulum, Los Cabos). Not searched in Spanish yet ("tenis de playa").

## Day camps (added 2026-11-25, owner asked: junior/adult camps that are not overnight)

Same seed, `kind = camp`; the camp's own page, read as text, is the evidence. Operator is not venue: Nike or the academy is the operator, the pin is the host venue. Camps recur yearly: re-check dates each season.

- Verified (pass 1): Nike junior tennis at Royal Lahaina (Maui, Jun 2027) and UH Manoa (Oahu, Dec 2026).
- Verified (pass 2, same day): Carlos Alcaraz Academy junior and adult camps at Blackhawk CC, Danville (Jun 28-Jul 2, 2027; their own US page); Nike adult pickleball at Mission Viejo CC (Dec 19-20, 2026), TTC Palms (Palm Desert, 6 sessions Dec 2026-Apr 2027) and TTC Newporter (Newport Beach, 4 sessions Jan-Apr 2027).
- Leads (no active sessions, undated or guests-only): Nike adult pickleball at Wailea, Kukui'ula (guests/members), Barnes (San Diego), Tennis Club of Vista, Pebble Beach, San Juan Hills HS and SMU; Alcaraz LA and San Diego 2027 (pre-registration only, no dates or venues); Padel Pals Mesa junior padel (a Fox 10 report only, no club page found); Rafa Nadal Tennis Centre Costa Mujeres kids' camps ($835 per week, ages 8-10 and 11-17, no dates; the brochure PDF did not read as text).
- Searched, nothing: Spanish-language camp search for Los Cabos, Playa del Carmen and Puerto Vallarta found no dated tennis/padel/pickleball camps (a Vidanta kids' camp is not racket-specific). Texas has no dated Nike camps (SMU, Dill Dinkers, Pickleball Kingdom, Chicken N Pickle all "coming soon"). No Arizona or Nevada camp with its own dated page found beyond the Padel Pals report.
- Playtomic Experiences listings are inside its app (login), so they are not a source (ADR 0007).
- To re-check: ussportscamps.com California and Texas listings, carlosalcarazcamps.com/camps/usa, Padel Pals' own page once found.
- Refresh 2026-12-18 (camp and resort pages re-read as text): TTC Palms January session moved to Jan 22-24, 2027; Mission Viejo back to lead (no active sessions); UH Manoa clinics ended; Alcaraz San Diego now dated (Clairemont HS, Jul 12-16 / 12-15, 2027, two verified rows), Los Angeles still pre-registration, Dallas (TAG Training Ground) dates TBC. Nike leads unchanged. Fairmont, Barcelo and Four Seasons pages returned 403 (rows unchanged). Past session rows stay in `experience_sessions.csv` as history (the map hides ended sessions). Not yet in the seed, for the per-region pass: dated Nike camps on the California tennis listing (Pepperdine, Irvine Valley, La Quinta, CalTech, Claremont McKenna, Cate, Stanford, UC Santa Cruz, USD, Cal State Stanislaus, TTC Palms adult tennis, Granlibakken Lake Tahoe) and the Hyatt Regency Monterey adult pickleball camp.

## Out of scope for now: destinations off the map (from general knowledge, unchecked; revisit after the December beta)

Beach tennis camps (Italy's Adriatic coast, Brazil, Spain, Portugal), padel camps (Spain, Algarve, Dubai), tennis resorts (Palm Springs, Scottsdale, Hilton Head), pelota and frontón (Basque Country).

## Build order (each a separate PR)

1. ADR 0036 (drafted).
2. Seed + staging/mart model + tests + `make app-data` export (no UI). Done: `experiences.csv`, `stg_experiences`, `mart_experiences`, `assert_experiences_*`, `experiences` key in `venues.json`.
3. Chip, map layer and list, with `#mode=experiences` (old `#mode=trips` links still work) share links. Done: pins and list follow the sport menu, search and map view; popup links out to the provider's own page.
4. First verified batch: Mexico resorts above, then Hawaii.
