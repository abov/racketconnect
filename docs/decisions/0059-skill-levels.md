# 0059. Skill levels: one Beginner / Intermediate / Advanced scale for every sport

Date: 2026-12-16. Status: proposed (owner asked for the write-up 2026-12-16; nothing is built, and no slice starts without the owner's go). Builds on ADR 0048 (social focus) and 0058 (start page); the "no accounts, bookings or payments" and ADR 0007 rules stand.

## Context
The owner wants visitors grouped as beginner, intermediate or advanced in every sport: let them find their level, map ratings they already hold, show what they might fit in other sports, or just say how they feel they rate. Today skill is free text on 84 of 218 social series (`skill_level` in `transform/seeds/social_events.csv`), we list no individual players, and partner finding is link-outs. ADR 0058 did not ask skill on the start page because the data could not filter on it.

## Decision (proposed)
1. **Scale.** Three bands plus an entry step, the same for every sport, no finer scale underneath (the event data cannot support one):
   - **New**: "I've never played, or only once or twice."
   - **Beginner**: "I know the basic rules and can get the ball in play, but rallies are short."
   - **Intermediate**: "I can keep a rally going, serve reliably and play a full match with scoring."
   - **Advanced**: "I control direction and pace, use tactics, and play leagues or tournaments."
   Only the Intermediate line changes by family: net/court "rally 10 shots"; wall "use the walls on purpose"; table "return spin serves"; beach "keep it up in sand, volley-only".
2. **Three ways to get a level.** Pick a line; a four-question yes/no self-check (rally, serve, match play, competition), labelled "self-check"; or enter a rating, labelled "mapped from your rating (our mapping)" unless the provider itself names the bands. The level lives only in the visitor's browser, beside `cc.start`.
3. **Rating mappings** (public pages read 2026-12-16; "published" = the provider names the bands, "ours" = we chose the cut):
   - LTA padel rating 1.0-7.0: Beginner 1.0-3.0, Intermediate 3.5-5.0, Advanced 5.5-7.0. Published. <https://www.lta.org.uk/advantage-home/my-game/what-is-my-padel-rating/>
   - Padel Australia 1.0-7.0: Beginner 1.0-2.5, Intermediate 3.0-4.0, Advanced 4.5-5.5, Expert 6.0-7.0 (Expert folds into Advanced). Published. <https://www.padelaus.com.au/padel-aus-ranking/>
   - The two padel scales share numbers but not cuts (3.0 is Beginner in one, Intermediate in the other): the entry screen asks which system, never a bare number.
   - World Padel Rating (its site: "the official rating system of the USA and Canadian Padel Associations"): max self-rating 16.0 men, 12.0 women, a table from international federation rankings up to 20.6, no band labels. No mapping until its Rating Guide is read. Owner confirmed 2026-12-16: "wpr" in our event text means World Padel Rating. <https://worldpadelrating.com/>
   - NTRP (tennis): 1.5 beginner to 7.0 touring pro; 3.0 "fairly consistent when hitting medium-paced shots". Ours: Beginner to 2.5, Intermediate 3.0-3.5, Advanced 4.0+. <https://www.usta.com/en/home/coach-organize/tennis-tool-center/run-usta-programs/national/understanding-ntrp-ratings.html>
   - DUPR (pickleball): 2.000-8.000, ranges named Novice / Intermediate / Advanced / Professional, cut-offs only in a graphic. Ours (draft, replace with DUPR's own cuts once read): Beginner under 3.0, Intermediate 3.0-3.99, Advanced 4.0+. <https://www.dupr.com/how-it-works>
   - US Squash rating: "roughly from 1.5 for a beginner to 7.0 for a top-level professional", no band table. No mapping yet. <https://ussquash.org/ratings/>
   - USA Racquetball: skill divisions placed by national ranking; cut-offs set per event and by each state; no level definitions. Ours, by division letter only: Novice/D Beginner, C/B Intermediate, A/Elite/Open Advanced. <https://www.usaracquetball.com/play/rules/c-eligibility-national-events>, <https://www.usaracquetball.com/rankings>
   - Basque pelota: the international and French federation sites list specialties, no recreational skill scale. Pick or self-check only. <https://www.fipv.net/en/la-federacion>, <https://ffpb.net>
   - Not readable on 2026-12-16 (403, 404 or empty), so no mapping: Playtomic 0-7, NPRP (Playbypoint), UTR, UTR-P, ITF World Tennis Number, USA Pickleball definitions, USA Table Tennis, platform tennis, Squash 57. Pick or self-check only until a public page is read.
   - No provider page read publishes a conversion to another system; we publish none.
4. **Cross-sport estimate.** A rule on the exported `rl` transfer links (related sport, kind, ease), not a model: we hold no player data. Easy link on skills: one band below the source band, never below Beginner. Medium link, or feel/court/equipment only: Beginner "with a head start". No link: no estimate. Never Advanced in a sport not yet played, never a number in another rating system. Always labelled "Estimate". Examples: Advanced tennis to padel = likely Intermediate start; Intermediate tennis to pickleball = Beginner, expect to move up fast; Advanced pickleball to Basque pelota = no estimate.
5. **Data.** `social_events.csv` gains `skill_min`, `skill_max` (new / beginner / intermediate / advanced) and `skill_basis` (stated / mapped / blank); the free text stays. Words map directly; "All levels" = new to advanced; numbers go through item 3 as `mapped`, naming the system. Unstated rows show "Level not stated", are never hidden, and sort after matches. Tests: accepted values, min not above max, basis required when a band is set. The export adds the two bands per social row and a bands block (wording, mappings, source, `verified_on`).
6. **Screens** (each a later, separate step): a level picker and self-check page; a level filter and sort on social listings; the estimate card; optional "Your level?" chips on the play-with-people and join screens of `app/start.html` (reverses 0058's "don't ask", only once filtering works); one line beside each partner app on what that app asks. Nothing is passed to any app.

## Slices, in order
1. Normalise the 84 skill rows, with tests (small, seed only).
2. Bands block in the export (small).
3. Level picker and self-check page (medium).
4. Filter and sort social listings (medium, map change).
5. Cross-sport estimate card (small).
6. Start-page chips and partner-app lines (small).
7. Second source pass for the pages that refused; owner may report what the Playtomic and Playbypoint apps show (small).

## Constraints
No accounts, bookings or payments. No rating-provider APIs, data or partnership emails (owner 2026-10-16): published band definitions from public pages only. No owner logins or logged-in pages (ADR 0007). Inferred is labelled inferred.

## Risks
- A band reads as a promise: every mapped or estimated value carries its label.
- 134 of 218 series state no level: a filter that hid them would empty the list.
- Playtomic, the most used padel scale in our regions, is unverified.
- Providers change bands: each mapping keeps `verified_on` and gets rechecked.

## Open questions for the owner
1. Reverse "don't ask skill on the start page" once filtering works?
2. Playtomic and NPRP: will the owner report the labels the apps show, or stay pick/self-check only?
3. "New" as a fourth choice, or folded into Beginner?
