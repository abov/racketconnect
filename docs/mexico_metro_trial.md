# Mexico metro trial: how good is the automatic OSM + Overture layer? (2026-11-05)

ADR 0034 Phase 4 trial, six border-pilot metros only (owner approval 2026-11-05). Fresh per-metro OSM extracts (`extract_osm_courts.py --area <metro>`) and one Overture 2026-10-21.0 places scan over the six metro boxes, both written to a scratch folder (nothing in `data/raw`, seeds or the build). No nationwide run was made. Pin counts come from the current `venues.json` (MX region, 96 pins).

**Surprise first:** the border metros' automatic rows are already on the live map. Of 96 MX pins, 29 are the hand-verified padel clubs (#565/#573/#577); the other **67 are automatic and unverified**, 28 of them with no name at all.

## Counts per metro (Tecate is counted with Tijuana)

| Metro | OSM courts (fresh extract) | named / website / phone / street (OSM tags) | Overture places kept | named / real website / phone | Pins now: verified padel + automatic | Automatic pins: named, by main sport |
|---|---|---|---|---|---|---|
| Tijuana | 77 | 3 / 1 / 1 / 1 | 15 | 15 / 2 / 14 | 5 + 29 | 20 named: 20 tennis (some multi), 5 racquetball, 3 table tennis, 2 pickleball, 1 badminton |
| Mexicali | 50 | 1 / 0 / 0 / 0 | 13 | 13 / 6 / 9 | 12 + 11 | 7 named: 10 tennis, 1 table tennis |
| Ensenada | 29 | 0 / 0 / 0 / 0 | 9 | 9 / 2 / 8 | 3 + 14 | 8 named: 12 tennis, 2 table tennis |
| Hermosillo | 35 | 0 / 0 / 0 / 0 | 16 | 16 / 6 / 13 | 6 + 11 | 7 named: 10 tennis, 1 pickleball |
| Nogales, Son. | 2 | 0 / 0 / 0 / 0 | 0 | none | 0 + 1 | 0 named (1 tennis) |
| San Luis Río Colorado | 0 (8 elements, all US side) | none | 4 | 4 / 1 / 4 | 3 + 1 | 1 named ("Tennis 2 x $500") |
| **Total** | **193** | **4 / 1 / 1 / 1** | **57** | **57 / 17 / 48** | **29 + 67** | **43 named, 24 unnamed**; sports per row count a pin once per sport |

- Only 2% of OSM courts carry a name and one tag in a hundred a street, so almost all names, phones and websites come from Overture (Meta source). Overture "websites" that are Google Maps links were not counted (Google data is not used); two of the 17 counted are a bit.ly menu link or a Linktree page, not a venue site.
- Overture's 57 are mostly padel clubs (about 30, sport_league category), already covered by the verified pins; Playtomic and club pages confirm them well. The rest is the thin part.
- Already pinned: effectively all of it (96 pins vs 193 OSM + 57 Overture rows; the pipeline clusters courts into venues). The trial finds almost nothing new to add; it measures what is already there.

## Measured precision (public-page spot check)

Method: for the named automatic candidates, one public-page lookup each (the venue's own site, Playtomic, local news, public Facebook title; no logins; Pickleheads and Google data not used). 26 candidates were checked: Tijuana 11, Hermosillo 5, Ensenada 6, Mexicali 3, San Luis Río Colorado 1, Nogales 0. That is fewer than 10-15 in the small metros because there are no more named candidates there.

| Result | n | Examples |
|---|---|---|
| **Verified**: a public page shows the venue and its racket facility exist now | 5 (19%) | Club Britania (own site, 2026 Copa Britania), Club Campestre de Tijuana (Zeta Tijuana, 2026 tennis tournament), Estero Beach Resort (own site: 4 outdoor tennis courts), Centro Tenístico de Ensenada (Baja Open House, June 2025), Academia de Tenis Casino de Mexicali (Playtomic lists tennis; same place as the verified Casino pin, so a duplicate) |
| **False match** | 4 (15%) | Novofut (own site: soccer 5 and 7 only, tagged pickleball), Raquetas y Encordados Gracia (a stringing shop, tagged racquetball), Fraccionamiento Chapultepec (a housing subdivision, tagged racquetball), "Tennis 2 x $500" (a price promo, Overture confidence 0.23) |
| **Unverified**: page exists or nothing found | 17 (65%) | Tijuana Tennis Center, Olympo Spa Racquetball, Play Tennis Academia (Facebook title only, no courts or dates); Real del Mar Golf Resort (booking sites only, no own page); JCTennis (USTA page, last news 2023); Baja Racquetball, Xtreme Racquetball, Ping Pong Fit, Escuela de tenis Amparano, Tenis de Mesa Ensenada and Club tenis de mesa Mexicali (nothing found) |

Reading it: **precision of "real, current, racket facility" is about 1 in 5 for the named automatic layer**, with a 95% interval of roughly 8-38% at n=26. "Unverified" is not "does not exist": the search tool is US-focused and Facebook returns only a page title, so recall of a human with Maps and phone calls is higher. Without that, the automatic layer cannot be told apart from noise. The 24 unnamed OSM court pins were not sampled; with no name nothing can be looked up, so they fail the gate by definition. (Superseded 2026-11-12: unnamed pins now show too, inferred; see ADR 0034.)

Other defects seen in the 67: two pins named "Tenis de Mesa Ensenada" (same Overture place twice, confidence 0.07), 24 unnamed pins, several pins named for a university, school or neighbourhood rather than the court, and golf clubs (Los Lagos, Real del Mar) whose tennis is unproven or guests-only (resort rule: ask the owner).

## Proposed gate (tested, refined)

The first draft, "name and (website or an opened page)", is too loose: Novofut has a name and a website, and the site shows soccer. A website field is not evidence. Refined gate, all must hold:
1. a real venue name (not a bare "Cancha de tenis", a neighbourhood, a shop or a price);
2. a public page someone actually opened that names the racket sport and the place, and is dated or current within about 12 months (the club's own site, Playtomic or PlayByPoint club page, a dated news item, a public social post);
3. the point sits in the right city, and the pin takes no US address or city;
4. anything else stays a lead in `venue_leads.csv` or a raw row, not a pin.

Applied to the sample, 5 of 26 pass (19%). Applied to all 67 automatic pins, the gate would hide the 24 unnamed ones and every named pin without an opened page; an estimated 10-15 would stay (the verified ones above plus a few a human would confirm), next to the 29 verified padel clubs.

## What a nationwide run would cost and yield

- Machine time is small: OSM tiles for the country about 30-45 min (ADR estimate; the six metro extracts took a few minutes in total), one Overture scan a couple of minutes. The cost is verification, not extraction.
- Yield: the six metros hold about 5.3 million people and gave 67 automatic pins (about 13 per million). Scaled to about 130 million, expect **1,500-2,500 automatic candidates**, of which the gate would pass about 20%: **300-500 pins**, plus padel clubs found through Playtomic. Large metros (CDMX, Monterrey, Guadalajara) probably have more OSM names than the border, so treat this as a floor for named venues.
- Verification at one lookup per candidate is 1,500-2,500 lookups; by hand that is not feasible, and an automatic verifier (fetch the candidate's website or Playtomic page and check for a racket-sport word) would pass only candidates that already have a website, about 30% of Overture rows.

## Recommendation: no-go on a nationwide pin run

- **No** to loading nationwide OSM + Overture rows as pins. At about 1 in 5 precision, a nationwide layer would put roughly 4 wrong or unprovable pins on the map for each real one, against the owner's "only verifiable" rule.
- **Superseded 2026-11-12 (ADR 0034, one rule for every region; do not do this):** ~~apply the gate to MX in the build~~ (hide pins that are not hand-verified, keep them as raw rows or leads) so the 67 automatic border pins stop showing.- **Go instead** with metro-by-metro, demand-gated work (ADR 0034 Phase 3): the padel route works (29 of 29 clubs verified from Playtomic), so extend it with Playtomic/PlayByPoint public club pages, plus federation and club-site lists for tennis, racquetball and table tennis. The automatic layer is useful only as a lead generator, not as pins.
- The extract can still run nationwide later for leads only, once a gate exists, at 30-45 minutes.

## Verified, not newly pinned

No new pins in this PR (`mx-verified-venues` is adding Mexico venues in parallel; avoids duplicates and `venues.json` conflicts). Four checked venues are already on the map as automatic pins and could be promoted to verified through that session: Club Britania (tennisbritania.com; Av. Club Britania 5460, Lomas de Agua Caliente; racquetball per a 2020 Zeta Tijuana story), Club Campestre de Tijuana (Zeta Tijuana, 2026), Estero Beach Resort (esterobeach.com, 4 courts; resort access rule applies) and Centro Tenístico de Ensenada (Baja Open House, June 2025, 2 tennis courts converted to 8 pickleball). Estero Beach and Real del Mar are resorts: ask the owner before pinning.

**Update 2026-11-05:** Club Britania (official, club site), Club Campestre de Tijuana and Centro Tenístico de Ensenada (both reported, news only) were promoted to `manual_venues.csv` and merged into their OSM pins. No pickleball or racquetball was added (event-only and 2018/2020 claims). Estero Beach and Real del Mar still wait for the owner.

**Update 2026-11-05 (third pass):** the unverified named pins were searched again; none could be promoted from a public page (the one pickleball club found, Central Pickleball Club, is on Pickleheads only). Two new verified venues came from federation and press pages instead: CAR Tijuana (table tennis) and the Centro Tenistico de Rosarito (tennis). The 67 automatic pins stay on the map.

**Update 2026-11-05 (fourth pass, hand-verification of the named automatic pins):** one promotion, none rejected. Unidad Deportiva Eufrasio Santana, Tecate (tennis) is now a hand-added venue from the SES Tennis Center's own site (sestenniscenter.org: two public courts built 2004 inside the complex, 150+ children enrolled, Oct 2026 fundraiser); the site gives no street address or court count, so neither is listed. Still unverifiable (no page of their own opened, left as automatic pins): CAR Ensenada, Colegio México, Escuela de tenis Amparano, JCTennis Academy, both Tenis de Mesa Ensenada, Club tenis de mesa Mexicali, Academia de Tenis Hermosillo, Cancha de Tennis (Hermosillo, Mexicali), Play Tennis Academia, Unidad Deportiva Universidad de Sonora, Club de Golf Los Lagos (its listed domain now redirects to an unrelated site), My Court Tennis Academy, Bancali, Campos UABC, Parque Ciudad Deportiva, Baja/Olympo/Xtreme Racquetball, Ping Pong Fit, Tijuana Tennis Center, Unidad Deportiva Tijuana (IMDET's July 2026 summer plan lists tennis but not at which unit), Ibero, Real del Mar (hotel and GolfPass listings only), Central Pickleball Club (Pickleheads only). Novofut untouched.

**Update 2026-11-12:** one rule for every region (owner, ADR 0034): the automatic border-metro pins show, labelled inferred (Mexico 471 to 595 with Monterrey's automatic layer).

**Update 2026-11-24 (Tijuana, Tecate, Rosarito pass, partial):** Flou Padel Club, New City (`playtomic.com/clubs/flou-padel-club-new-city`) still returns HTTP 404 (browser, en and es paths, direct fetch, and a web-fetch check), so it is **not promoted**; it stays a lead in `venue_leads.csv`. A search snippet shows a Playtomic listing with 07:00-23:00 slots, but that is not evidence. Beach tennis, pop tennis, frontenis/paleta, and paddleball or racquetball: no courts found in Tijuana, Tecate or Rosarito (Rosarito's Punta Azul centre hosts 2026 tennis tournament plans and already has its pickleball on the map). Jai Alai Palace is closed (not pinned). No seed changes in this PR.

## CDMX sport-by-sport sweep (2026-11-24, PR for funny-maxwell)

One line per `all_racquet.csv` sport. [x] = pinned, lead added, searched with none found, covered by existing pins, or skipped by scope. [ ] = not searched this pass (gap, for a follow-up). Pins: none added this pass: no candidate has a reliable point (the Nominatim geocoder resolves street names, not house numbers), so all new candidates are leads. Named-pin and override work on unnamed automatic CDMX pins was not started.

- [ ] Badminton: lead added: mx-cdmx-p6-club-france-badminton (query: bádminton canchas CDMX). Centro Asturiano badminton already pinned
- [x] Beach Tennis: searched, none found (query: beach tennis canchas CDMX)
- [x] Padel: skipped: padel covered by 77+ pins (scope: existing seeds)
- [x] Pickleball: covered by existing pins and mx-cdmx-pickleball-public-ymca; not re-searched this pass
- [x] Pop Tennis: searched, none found (query: pop tennis canchas CDMX)
- [x] Racquetball: searched, none found (queries: frontón raquetbol CDMX racquetball; paddleball frontenis racquetball 2026)
- [x] Real Tennis: searched, none found (grouped: ball badminton, table squash, real tennis, jeu de paume)
- [ ] Squash: lead added: mx-cdmx-p6-squash-73-san-rafael (queries: canchas de squash CDMX; Squash 73). ProSquash, Sportium and existing pins already on the map
- [x] Table Tennis: covered by 5 existing CDMX pins; not re-searched this pass
- [x] Tennis: leads added: mx-cdmx-p6-teniscapa-coyoacan, mx-cdmx-p6-tennis-itto-coapa, mx-cdmx-p6-escuela-mexicana-de-tenis, mx-cdmx-p6-club-de-tenis-tepepan, mx-cdmx-p6-club-de-tenis-lomas (queries: canchas de tenis CDMX club; Club de Tenis Lomas; Tepepan; Tennis itto Coapa; Escuela Mexicana de Tenis; El Árbol Popotla; Teniscapa). Existing pins cover Chapultepec, Mundet, Centro Libanés, Hyatt, Campestre, Grand Slam
- [x] 1-wall Paddleball: searched, none found (same racquetball query)
- [x] 3-wall Paddleball: searched, none found (same racquetball query)
- [x] 4-wall Paddleball: searched, none found (same racquetball query)
- [x] Australian Racquetball: searched, none found (same racquetball query)
- [x] Ball Badminton: searched, none found (grouped: ball badminton, table squash, real tennis)
- [x] Basque Pelota: Frontenis: skipped: frontón variants per existing seeds
- [x] Basque Pelota: Grand Chistera: skipped: frontón variants per existing seeds
- [x] Basque Pelota: Jai Alai: skipped: frontón variants per existing seeds
- [x] Basque Pelota: Joko Garbi: skipped: frontón variants per existing seeds
- [x] Basque Pelota: Pala Corta: skipped: frontón variants per existing seeds
- [x] Basque Pelota: Paleta Cuero: skipped: frontón variants per existing seeds
- [x] Basque Pelota: Paleta Frontón: skipped: frontón variants per existing seeds
- [x] Basque Pelota: Paleta Goma: skipped: frontón variants per existing seeds
- [x] Basque Pelota: Xare: skipped: frontón variants per existing seeds
- [ ] Downside Ball Game: not searched this pass (no query run)
- [x] Frescoball: searched, none found (query: frescoball tenis criollo CDMX)
- [ ] Naked Tennis: not searched this pass (no query run)
- [x] Road Tennis: searched, none found (same grouped query)
- [x] Smashball: searched, none found (grouped: Smashball, Touchtennis, Wackitball, Smolball, Skyball, Ricochet, Rapidball)
- [ ] Spec Tennis: not searched this pass (no query run)
- [x] Tamburello: searched, none found (grouped: tenis de mano, Tamburello, Jokari, Road tennis, Totem tennis)
- [x] Riftball: searched, none found (same grouped query)
- [x] 360Ball: searched, none found (same grouped query)
- [ ] Battlebird: not searched this pass (no query run)
- [x] Biraq: searched, none found (same grouped query)
- [x] Eclipseball: searched, none found (same grouped query)
- [ ] Floor Pro Mini Tennis: not searched this pass (no query run)
- [ ] Frescotennis: not searched this pass (no query run)
- [ ] Goodminton: not searched this pass (no query run)
- [x] Hand Tennis: searched, none found (same grouped query; frontón 'Mano' category only)
- [ ] Indiaca Tennis: not searched this pass (no query run)
- [ ] Jazzminton: not searched this pass (no query run)
- [x] Jokari: searched, none found (same grouped query)
- [ ] Ketball: not searched this pass (no query run)
- [ ] Knuckle Racket: not searched this pass (no query run)
- [ ] Lite Tennis: not searched this pass (no query run)
- [x] Loboton: searched, none found (same grouped query)
- [ ] Micro Pickleball: not searched this pass (no query run)
- [ ] Miniten Thug: not searched this pass (no query run)
- [x] Outdoor Racquetball: searched, none found (same racquetball query)
- [ ] Padel Pingpong: not searched this pass
- [ ] Pang Pong: not searched this pass (no query run)
- [ ] Pitton: not searched this pass (no query run)
- [ ] Pro Sunball: not searched this pass (no query run)
- [x] Qianball: searched, none found (same grouped query)
- [ ] Racket Hockey: not searched this pass (no query run)
- [x] Rapidball: searched, none found (same grouped query)
- [x] Ricochet: searched, none found (same grouped query)
- [ ] Shuttleball: not searched this pass (no query run)
- [x] Skyball: searched, none found (same grouped query)
- [x] Smolball: searched, none found (same grouped query)
- [ ] Soft Tennis: not searched this pass (no query run)
- [ ] Speedball: not searched this pass (no query run)
- [ ] Street Racket: not searched this pass (no query run)
- [ ] Street Tennis: not searched this pass (no query run)
- [x] String Paddleball: searched, none found (same racquetball query)
- [x] Table Squash: searched, none found (grouped: table squash query)
- [ ] Taiji Bailong: not searched this pass (no query run)
- [x] Tenis criollo: searched, none found (same frescoball/criollo query)
- [ ] Tennis Baseball: not searched this pass (no query run)
- [ ] Tennis Triples: not searched this pass (no query run)
- [x] Toccer: searched, none found (grouped: Toccer, Eclipseball, Riftball, Biraq, Qianball, Loboton, 360Ball)
- [x] Totem Tennis: searched, none found (same grouped query)
- [x] Touchtennis: searched, none found (same grouped query)
- [x] Wackitball: searched, none found (same grouped query)
- [ ] Wacquetball: not searched this pass (no query run)
- [ ] Wall Pong: not searched this pass (no query run)
- [ ] Crossminton: not searched this pass (no query run)
- [x] Platform Tennis: searched, none found (query: tenis de plataforma platform tennis CDMX)
- [ ] Teqis: not searched this pass (no query run)
- [ ] Teqpong: not searched this pass (no query run)
- [ ] Typti: not searched this pass (no query run)

**Update 2026-11-24 (Tijuana, Tecate, Rosarito, second pass: sheet sports left over from the first pass):** searched in English and Spanish for soft tennis, tenis criollo, crossminton, tamburello, platform tennis, teqball and pickleball. Nothing found for any of them in the three cities (teqball returned only product listings). Pickleball: Parque México (one free outdoor court, Playas de Tijuana) and the members-only clubs appear only on Pickleheads and Pickle Plus, which are not evidence; the existing lead `mx-bc-public-pickleball-courts` already covers Parque México. Flou Padel Club, New City: Playtomic page re-checked, still HTTP 404; stays a lead. No pins, leads or events added: the 2026 Club Campestre and Club Britania tennis tournaments are past and participant-only. Not swept (niche sheet sports with no sign in any Mexican search so far): Smolball, Speedball, Street Tennis, Touchtennis, Smashball, Frescoball and the other Subculture or Rec rows.

**Update 2026-12-02 (Tijuana, Tecate, Rosarito, third pass):** the 2026-11-04 holds on the Floü Padel Club Héroes and Otay places-directory records were removed (one rule for every region), so both show as inferred automatic pins; Floü's own link page lists Héroes and New City branches, but every Playtomic page for them returns 404, and New City stays a lead (no firm address). The duplicate "Pacífico Padel Rosarito" record was rejected. Added: Baja Padel Club's weekly tournaments, two Pacifico Rosarito WhatsApp groups, leads for five directory-only padel names and the IMDET units with tennis. Nothing current found for squash, frontón or Basque pelota, badminton, table tennis clubs, or dated upcoming events; the unnamed court pins could not be named (reverse geocode only, no public page).

**Update 2026-12-02 (Hermosillo, Mexicali, Ensenada holds):** the ten remaining 2026-11-04 padel holds are gone (one rule for every region): DOMO Indoor Padel, Padel Río Sonora, Duo Padel Park (Tamaulipas) and Desert Padel Morelos show as inferred pins, and the Padel Norte Club Deportivo record folds into its existing pin; five became rejects (duplicates of Desert Padel Indoor Salamanca, Central Padel Mxl and Independencia Padel; We Padel ZPN is a Guadalajara record; Padel & Tenis Sport Bar would take over the Club de Golf Los Lagos pin).

## CDMX/Edomex follow-up (2026-11-25)

- The 7 leads from the sweep: Tepepan, Escuela Mexicana, Tennis itto Coapa and Club de Tenis Lomas were already pinned (part 5, 2026-11-20): marked resolved. Squash 73 rejected (squash73.mx: cultural space, old courts are rehearsal rooms, no play). Teniscapa stays a lead (2024 article only, no address).
- No automatic CDMX/Edomex pin is unnamed (all 523 are manual or directory-named); no closures found. Directory-only pins without a website (about 200) not individually checked this pass.
- Nominatim cannot place house numbers for Tepepan, Lindavista or Rancho Estanzuela streets.

## App layer: Mexico racket-sport apps (merged from mexico_apps_research.md, 2026-11-11)


Research only, public pages (App Store listings, club pages, federation and press pages). No logins, no directory scraping, no emails to any app (ADR 0005/0007, owner 2026-10-16). Nothing here is a seed edit. Venue and metro detail already lives in `docs/event_group_search.md` ("Mexico: ..." sections) and `docs/mexico_metro_trial.md`; this note adds the app layer on top.

### Headline

- **Playtomic is the only app that matters at scale.** The others are small, new (2025-26), single-club or white-label tools. Almost every Mexican padel pin already links out to a Playtomic club page.
- **The apps are padel-first.** No app found covers racquetball, frontenis, table tennis or badminton in Mexico; those sports run on federation pages, state "Olimpiada Nacional" notices and club Facebook pages.
- **Public app pages expose little about events.** A Playtomic club page shows courts, hours and amenities; tournaments and leagues sit in the app. So events come from federation, press and club sites, not from the apps.

### Apps

**Playtomic** (Spain; padel, plus tennis and pickleball listings). Clubs: private padel clubs, hotels, multi-sport clubs, Wellhub-type gyms. Public club page (`playtomic.com/es/clubs/<slug>`): description, map point, amenities ("Comodidades"), hours ("Horario de apertura"), "Deportes disponibles", nearby clubs; no club website link and no dated events in the readable page (tested on Baaxal Pádel México). In the app and in Playtomic's own plan pages: public classes ("clases"), leagues ("ligas"), tournaments, memberships, "Americanas/Mexicanas" social formats, ranking. Popular in CDMX, Monterrey, Guadalajara, Querétaro, Mérida, Cancún (the six metros all have Playtomic-sourced pins). US: Playtomic says it works with over 60% of US padel clubs; its US push is Florida and Texas, and no CA/NV/OR/WA/HI/AZ detail was found (check the club pages for our states before relying on it). Link from a venue: the club's own site or Instagram often has a "Reserva" button to its Playtomic page; we link the Playtomic page directly.

**Mexico Padel** (App Store, 2025; multi-club padel app powered by Bookandgo, a white-label booking platform). Books courts across affiliated clubs, matchmaking by level, tournaments and events. Book & Go sells each club a branded app and back office (courts, classes, lessons, open matches, tournaments, memberships, 0% commission). Club count and city split not published; the App Store text gave no list. A Bookandgo page for Mexico City padel and pickleball exists. Venue link: through the club's own branded app or the Mexico Padel listing; no stable public per-club URL confirmed.

**PadelMatch** (App Store, v1.0 in early 2026, developer Diego Rubio Ochoa, 3 ratings). Court booking with CentumPay, player profiles with levels (Novato, Intermedio, Avanzado, Pro), tournaments with elimination brackets and check-in, manager dashboard at manager.padelmatch.fit. No cities or clubs named. Treat as a startup to recheck, not a source.

**Smart Padel** (App Store, iPhone only, Mexico listing; a same-named Latvian/Portuguese app also exists, don't confuse). Booking, tournaments, "pozos" (pot or winner-stays formats), gear store, plus club-admin tools (courts, users, tournaments, finances). No club list public.

**Baaxal** (App Store; "Baaxal Pádel México"). This is one club group's own app (Baaxal Pádel México in Huixquilucan/Naucalpan, 5 courts, and Baaxal Bosques in CDMX), for booking and logging matches, events and classes. Not a marketplace. Both clubs also have Playtomic pages. It shows the pattern: a club ships its own app and also sits on Playtomic.

**AlquilaTuCancha** (Argentina; Uruguay-born booking marketplace; listed as available in Argentina, Chile, Peru, US, Panama, Uruguay and Mexico). Search by city, sport, date; pay a deposit or none, per club. No Mexican venue evidence found; Spanish terms "alquilar una cancha", "seña". Low priority.

**Arosports:** no app, site or club page by this name was found by search. The only repo evidence is Triple Diamante Club de Pádel (Corregidora, Querétaro), whose own site says to book "in the Arosports app" (25% deposit). Ask what the owner means before spending more time; if it is that app, its public footprint is a club-site link only.

**Others seen (not asked for):** Padel Mates, MATCHi (padel, tennis, badminton, table tennis, pickleball, squash; Europe-heavy), OpenCourt (tennis, pickleball, padel), PlayByPoint (US and other markets; padel and other racket sports), Pala (tournaments, finding players), Padelmit (match finding), Cancha - Reserva tu jugada (generic court booking, sports not stated), Reservadeportes and AQQO (club software), Gestión del Deporte Saltillo (a city sports-booking app), Wellhub and TotalPass (gym passes: their partner pages named several pins in earlier passes; access is "plan", not "public", so state access unknown).

### Other racket sports: nothing app-based

- **Pickleball:** Pickleheads and Pickleball Plus directories are off limits (data). Public: The Pickle Co, PBMX and Pickleball Santa Fe sites (CDMX), CDMX Pride Meetup, Claro Sports coverage of the Pickleball Tour (stops: Puebla, Monterrey Aug 2025, San Carlos Sonora Dec 2025), Americas Pickleball Cup (Cozumel, April 2026, past). No Mexican federation page found in search.
- **Raquetbol:** Federación Mexicana de Raquetbol events via dailyracquetball.com and proracquetballstats.com (2026 junior nationals San Luis Potosí; Monterrey Open at Club Deportivo Cumbres).
- **Frontenis / frontón / pelota:** Torneo Nacional Abierto de Frontenis 2026, Puebla (Milenio); Olimpiada Nacional frontón technical annexes (state notices); city sports institutes.
- **Tenis de mesa:** FMTM Mexican Open at CAR Tijuana; INDE selectivo notices (youth state teams).
- **Bádminton:** only Olimpiada Nacional rules and club courts (CAR Tijuana, Parque Asturias, Centro Deportivo Chapultepec). No federation calendar found.
- **Tenis:** FMT (tenisfmt.com; youth calendar readable at mx.tenisfmt.com/youth/tournament in the browser pane), ITF and WTA pages, state associations.
- **Padel federation:** FEMEPA (femepa.app; 2026 rulebook PDF found, ranking tournaments, national championship at Épica Mérida April 2026; no readable 2026 calendar). International: Premier Padel Cancún P2 (Mar 2026), Mexico Major in Acapulco (out of scope), CUPRA Pádel Tour stops (Guadalajara Apr, Monterrey Sep, Querétaro Jul 2026), Pro Padel League.

### Spanish vocabulary (for search terms, `rules`, event titles)

- Court: **cancha** (tennis, pickleball, raquetbol, frontón), **pista** (Spain; Playtomic's es pages use "pista", Mexican clubs say "cancha").
- Sports: pádel, tenis, pickleball, squash, raquetbol, frontenis, frontón, pelota vasca, tenis de mesa / ping pong, bádminton.
- Formats: **torneo**, **liga**, **americana** (rotating partners, social), **mexicana** (variant of americana), **pozo** (winner-stays), **reta** (pickup game, Mexican), **sparring**, **ladder/escalera**, **ranking**, **categoría** (levels: Novato, Intermedio, Avanzado, Pro; or 1a-6a fuerza, "libre").
- Learning and booking: **clase** (class), **clínica**, **academia**, **escuela**, **entrenador/profesor**, **reservar/reserva**, **membresía**, **socio**, **solo socios** (members only), **abierto al público**, **renta de cancha**, **seña/anticipo** (deposit), **inscripción** (entry).
- Places: club deportivo, unidad deportiva, deportivo, club campestre, centro deportivo, polideportivo, CODE/INDE/IMDET (state or city sports institutes), CAR (Centro de Alto Rendimiento).

### Where each app is popular and what a venue page links to

- **CDMX, Monterrey, Guadalajara, Querétaro, Mérida, Cancún:** Playtomic dominates. Border metros: Playtomic plus AppPadel (Tijuana Padel). Querétaro: Arosports (one club). Mexico Padel / PadelMatch / Smart Padel: no confirmed club in any metro from public pages.
- **US overlap:** Playtomic is the same app in our US states; a US padel pin and a Mexican one use the same link-out type. Border metros overlap with CA and AZ (Tijuana/San Diego, Mexicali/Calexico, Nogales, San Luis Río Colorado/Yuma): the same player may use a US and a Mexican club, which supports a "nearby across the border" view, not any data merge.
- **Public link patterns:** a club site or Instagram bio carries a Playtomic or app-store button; Playtomic club pages carry no website field. So the club's own site is the evidence for operator links, and the Playtomic slug is the evidence for court counts.

### Venue and event leads by metro (ADR 0034 order)

All of these are already pins or logged leads from earlier passes; evidence and dates are in `docs/event_group_search.md`. New or still open:

- **Monterrey:** Abierto GNP Seguros 2027 (Club Sonoma, Aug 22-28, in watch events); open leads: FMR Monterrey Open 2027 (dailyracquetball.com), CUPRA Pádel Tour (Sep), Pickleball Tour stop, CARE Niños Héroes public use (INDE Nuevo León, phone 81 8601 8875 per Posta), Playtomic slugs `padel-gm-san-nicolas`, `sky-racquet` (404).
- **Guadalajara:** Guadalajara Open 2027 (Sep 12-18, in watch events); Pro Padel League return (propadelleague.com); CUPRA Pádel Tour (Padel Sport); COMUDE Zapopan and Asociación de Tenis de Jalisco calendars; Athletes Lab weekly "retas" (Playtomic text, no dates).
- **Cancún / Riviera Maya:** Premier Padel Cancún P2 2027 date (premierpadel.com), FIP Junior America Cup Nov 10-14 2026 host club (padelfip.com), Quintana Roo state padel circuit, Playa del Carmen Pickleball Club (Facebook/WhatsApp only), Pro Padel League Playa del Carmen.
- **Mexico City:** Mexico City Open (ATP Challenger, Centro Deportivo Chapultepec; recheck January 2027), The Pickle Co /ligas season 04, CDMX Pride Meetup dates, Piong Club (table tennis, 2023 source only), Go Padel Club Tecámac map point, racquetball clubs (none found).
- **Mérida:** Mérida Open 2027 (Feb 22-28, in watch events), Copa Mundial Yucatán 2026 (ITF J500, Nov 23-28, page unreadable), EK Padel Club Saturday opens, next FEMEPA national championship, Asociación de Pádel del Sureste.
- **Querétaro:** Querétaro Open 2027 dates (wtatennis.com/tournaments/1145), CUPRA Pádel Tour (FEMAC Pádel Club unlocated), Triple Diamante / Josefa Pádel open-play retas (WhatsApp).
- **Late-2026 FMT youth tennis (city only, no venue; source mx.tenisfmt.com/youth/tournament, read 2026-11-11):** Zapopan Grado 3 Nov 25-29; CDMX Miguel Hidalgo Grado 3 CDI Nov 23-29; Cancún Grado 3 Nov 26-29; Tijuana Grado 3 Nov 27-29 and Dec 4-6. Federation events, not public play; venue still to find.
- **Border/US overlap:** CAR Tijuana FMTM Mexican Open (Feb), Club Campestre de Tijuana tournament (Sep), IMDET 2027 calendar (December), Rosarito women's tennis (dates unconfirmed), Smash Pickleball and Hermosillo padel clubs (Instagram only).

### Mapping to the mission

- **Find a court:** Playtomic club pages (court list with walls and cover, hours) are the best public source and are already the evidence behind most pins. Booking itself is link-out only.
- **Watch a match:** not from apps; from WTA/ATP/Premier Padel/Pro Padel League tournament pages (`watch_events.csv`, https only).
- **Try a sport:** club classes ("clases", "academia", "clínica") and open-to-public pickleball (The Pickle Co, PBMX); Wellhub/TotalPass partner pages say which sports a gym has but not whether non-members can play.
- **Find people to play with:** app features (open matches, level matching, americanas, retas) are login-gated and stay in the apps. Our public equivalents are Meetup groups, club WhatsApp links published on club sites, and `social_events.csv` series. Link out to the app; don't copy player data.

### Link-out fields that would help `venue_actions.csv`

Current columns: `action_key, venue_ref_type, venue_ref, action_type, title, provider, url, price_info, start_date, end_date, evidence, verified_on`. These fit already; suggestions are values, not new columns:
- `provider` values to standardize: Playtomic, Mexico Padel, Arosports, AppPadel, Wellhub, TotalPass, club site, WhatsApp, Instagram.
- `action_type` values worth having for Mexico: booking (cancha), classes (clase/academia), open play (reta/americana), league (liga), tournament (torneo), membership. Mark `price_info` in MXN with the unit ("MXN 300 / 4 h").
- Put the operator or app in `rules`, never in the pin name. Use `evidence` for the club-site button or the Playtomic slug and its read date.
- A separate "access" cue (public, members, guests, Wellhub plan, unknown) is already carried in `rules`; keep it there.
- Worth a future column or action type only if a use appears: `whatsapp` joins for open play (published by the club itself).

### Not done / caveats

- **App Store 404s (checked 2026-11-11):** Apple's public lookup API (`itunes.apple.com/lookup`) returns zero results for Mexico Padel (id6742465850) and Smart Padel (id6752602503) in the mx, us, es and ar storefronts, so developer, description and dates stay unknown (likely pulled or region-locked). Name searches in the mx storefront do not surface them either. They are not a source; drop from the watch list unless they reappear. Book & Go itself is a white-label shell: its mx search shows one developer (Joaquin Reyes) publishing many per-club branded apps (padel and pickleball clubs, mostly outside Mexico by name). Other small Mexican-market padel apps seen in the lookup (all 2026, 0-17 ratings, no club lists): PadelZap (tournaments, Oscar Rodriguez Tamez), Scorealo Padel (retas, americano/mexicano, live score), CourtBit (bookings, academies, tournaments, leagues; v3.8, 17 ratings, the most active), Cuatro (tournaments and rankings). None names a club or city. Treat all as startups to recheck, not sources.
- **Playtomic US counts (rough):** Playtomic's public search (`playtomic.com/search?q=...`) matches text in names and addresses, not a state field, and the club index page has no counts. Query "California" returned about 16 California clubs on page 1 (San Diego, Oceanside, Palm Desert area, Los Angeles, Carson, Stockton, West Sacramento, Bay Area; page 2 unread, Baja California clubs mixed in), so California is at least 16, likely more. Nevada ("Las Vegas"), Oregon ("Portland"), Washington ("Seattle"), Hawaii ("Honolulu") and Arizona ("Phoenix", "Scottsdale") returned no US clubs (only other countries' namesakes or nothing). That is weak evidence of no listings, not proof; counts only, no club list kept. Direct API calls were not attempted.
- **Federation calendars (checked 2026-11-11):** FMT youth calendar (`mx.tenisfmt.com/youth/tournament`) is readable in the browser pane after a ~5 s wait and lists city but not venue; no 2027 events are published yet. Late-2026 events in ADR 0034 metros: Guadalajara/Zapopan Jalisco Grado 3 (Nov 25-29), CDMX Miguel Hidalgo Grado 3 CDI (Nov 23-29), Cancún Quintana Roo Grado 3 (Nov 26-29), Tijuana Baja California Grado 3 (Nov 27-29, Dec 4-6), Querétaro: none after Jan 2026, Monterrey/Mérida: none listed. `tenisfmt.com` main page shows news only; `femepa.app` shows affiliation and ranking text only (no calendar; /torneos is 404; contact in Mérida); `dailyracquetball.com` search for 2027 Mexico returns nothing; FMTM and frontenis calendars were not found at a readable page. FMR/FEMEPA 2027 dates remain open leads.
- Pickleheads, Pickleball Plus, Bounce and padelbrowser/padeldir pages were not used as evidence.
