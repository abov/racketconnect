# 0059. Skill levels: one Beginner / Intermediate / Advanced scale for every sport

Date: 2026-12-16. Status: proposed (owner asked for the write-up 2026-12-16, then "just keep as adr for now"; nothing is built, and no slice starts without the owner's go). Builds on ADR 0048 (social focus) and 0058 (start page); the "no accounts, bookings or payments" and ADR 0007 rules stand.

Written to be built from directly, possibly by a lighter model (owner 2026-12-16, model not decided). Sections "Decision" and "Keep the details or hand off" say what and why; "Build spec" says exactly how, slice by slice; "Rules for whoever builds this" lists the stops. Line numbers are as of 2026-12-16 and drift: find code by the function or column name given.

## Context
The owner wants visitors grouped as beginner, intermediate or advanced in every sport: let them find their level, map ratings they already hold, show what they might fit in other sports, or just say how they feel they rate. The owner also wants levels and ratings worked into the project so that it can either keep a visitor's details or send them on to other services to get games and people together (2026-12-16).

What exists today:
- `transform/seeds/social_events.csv`: 218 recurring series, one row each. `skill_level` is the organizer's free text, filled on 84 rows (Pickleball 52, Padel 21, Tennis 4, Beach Tennis 2, Badminton 2, Table Tennis 2, Basque Pelota: Pala Corta 1), blank on 134.
- The text flows `stg_social_events.sql` -> `mart_social_events.sql` -> `ingestion/export_app_data.py` (key `sl` on each `social` row of `app/data/venues.json`) -> `app/index.html` (`socialDetails`) and `app/ask.js`.
- `transform/seeds/player_platforms.csv` (platform, sports, url, what, price_note, evidence, verified_on): the partner-finding apps shown as link-outs under "Find people to play with".
- `transform/seeds/sport_related.csv` (sport, suggest, reason, tie, effort): 16 "if you like X, try Y" pairs, exported as `rl` on each sport.
- `app/start.html` keeps the visitor's answers in `localStorage` under `cc.start`. No accounts; we list no individual players; partner finding is link-outs.
- ADR 0058 did not ask skill on the start page because the data could not filter on it.

## Decision (proposed)
1. **Scale.** Four ordered bands, the same ids for every sport: `new` < `beginner` < `intermediate` < `advanced`. No finer scale underneath (the event data cannot support one). Labels and lines shown to visitors:
   - **New**: "I've never played, or only once or twice."
   - **Beginner**: "I know the basic rules and can get the ball in play, but rallies are short."
   - **Intermediate**: "I can keep a rally going, serve reliably and play a full match with scoring."
   - **Advanced**: "I control direction and pace, use tactics, and play leagues or tournaments."
   Only the Intermediate line changes by family:
   - net/court (every sport not listed below): "I can rally 10 shots, serve reliably and play a full match with scoring."
   - wall (Squash, Racquetball, Outdoor Racquetball, Australian Racquetball, 1-wall / 3-wall / 4-wall Paddleball, every "Basque Pelota: ..." sport): "I can keep a rally going, use the walls on purpose and play a full match with scoring."
   - table (Table Tennis): "I can keep a rally going, return spin serves and play a full match with scoring."
   - beach (Beach Tennis, Frescoball, Frescotennis, Beach Pickle): "I can keep the ball up in sand, volley-only, serve reliably and play a full match with scoring."
   The master sport list has no family column, so this list lives in the app code (slice 3). Padel counts as net/court.
2. **Three ways to get a level**, always per sport:
   - Pick a line (method `pick`).
   - Self-check, four yes/no questions (method `check`), result labelled "self-check": Q1 "Can you usually keep a rally going?" Q2 "Do most of your serves go in?" Q3 "Have you played a full match with scoring?" Q4 "Do you play leagues or tournaments and choose your shots on purpose?" Scoring: all four yes = Advanced; Q1-Q3 yes = Intermediate; at least one yes = Beginner; none = New.
   - Enter a rating (method `rating`): the visitor first picks the system, then the number. Labelled "mapped from your rating (our mapping)" where the cut is ours, "per <provider>" where the provider names the bands. A system with no mapping in item 3 is not offered, except World Padel Rating, which shows the guide's own labels and sets no band (item 3).
3. **Rating mappings** (public pages read 2026-12-16; "published" = the provider names the bands, "ours" = we chose the cut):
   - LTA padel rating 1.0-7.0: Beginner 1.0-3.0, Intermediate 3.5-5.0, Advanced 5.5-7.0. Published. <https://www.lta.org.uk/advantage-home/my-game/what-is-my-padel-rating/>
   - Padel Australia 1.0-7.0: Beginner 1.0-2.5, Intermediate 3.0-4.0, Advanced 4.5-5.5, Expert 6.0-7.0 (Expert folds into Advanced). Published. <https://www.padelaus.com.au/padel-aus-ranking/>
   - The two padel scales share numbers but not cuts (3.0 is Beginner in one, Intermediate in the other): the entry screen asks which system, never a bare number.
   - World Padel Rating (WPR; its site: "the official rating system of the USA and Canadian Padel Associations"; owner confirmed 2026-12-16 that "wpr" in our event text means this). Rating Guide PDF read 2026-12-16 (linked as "Rating Guide" on the site; PDF metadata dated 2025-06-10): "The WPR scale goes from 0 – 21, with 21 being the highest level." Every player has WPR (sanctioned play) and WPR-s (social play); new profiles get a TEMP rating from a self-questionnaire, verified after 5 competitive WPR matches or by a network club. The guide publishes its own labels per range, different for men and women (range: men / women): 0.0-2.8 Development to Mid Beginner / Development to High Beginner; 2.8-4.2 Mid Beginner to Low Intermediate / Low to Upper Intermediate; 4.2-5.6 Upper Beginner to Low Intermediate / Mid to Upper Intermediate; 5.6-7.0 Low to Mid Intermediate / Upper Intermediate to Low Advanced; 7.0-8.4 Mid to Upper Intermediate / Mid to Upper Advanced; 8.4-9.8 Upper Intermediate to Low Advanced / Upper Advanced to Low Competition; 9.8-11.2 Low to Mid Advanced / Low to Mid Competition; 11.2-12.6 Mid to Upper Advanced / Mid to Upper Competition; 12.6-14.0 Upper Advanced to Low Competition / Upper Competition to Professional; 14.0-15.4 Low to Mid Competition / Professional, 300-500 FIP; 15.4-16.8 Mid to Upper Competition, Pro / 150-300 FIP; 16.8-18.2 Professional, Top 500 FIP / 1-150 FIP; 18.2-19.2 100-250 FIP (men); 19.2+ Top 100 FIP (men). Caveat: the PDF's layout is loose and the row-to-label pairing was read from extracted text; recheck by eye before building. **Handling (owner 2026-12-16: "propose to just show the guide's own label without converting"):** for an entered WPR number, show the guide's own men's and women's labels for that range, side by side, labelled "per the WPR Rating Guide". No conversion to our bands, no men's/women's question. So a WPR entry gives no band: it does not sort or filter series and feeds no estimate; the visitor can still pick a line or run the self-check. Event rows that state only WPR numbers stay text only. <https://worldpadelrating.com/>, <https://s3.us-east-1.amazonaws.com/redpadel.com/WPR+Guide.pdf>
   - NTRP (tennis): 1.5 beginner to 7.0 touring pro; 3.0 "fairly consistent when hitting medium-paced shots". Ours: Beginner up to 2.5, Intermediate 3.0-3.5, Advanced 4.0 and up. <https://www.usta.com/en/home/coach-organize/tennis-tool-center/run-usta-programs/national/understanding-ntrp-ratings.html>
   - DUPR (pickleball): 2.000-8.000, ranges named Novice / Intermediate / Advanced / Professional, cut-offs only in a graphic. Ours (draft, replace with DUPR's own cuts once read): Beginner under 3.0, Intermediate 3.0-3.99, Advanced 4.0 and up. <https://www.dupr.com/how-it-works>
   - Pickleball numbers with no system named (clubs write "2.5", "3.0-4.0", "4.5+"): same cuts as the DUPR draft, ours. Used only to band event rows (item 5), not offered on the rating entry screen.
   - US Squash rating: "roughly from 1.5 for a beginner to 7.0 for a top-level professional", no band table. No mapping yet. <https://ussquash.org/ratings/>
   - USA Racquetball: skill divisions placed by national ranking; cut-offs set per event and by each state; no level definitions. Ours, by division letter only: Novice/D Beginner, C/B Intermediate, A/Elite/Open Advanced. <https://www.usaracquetball.com/play/rules/c-eligibility-national-events>, <https://www.usaracquetball.com/rankings>
   - Basque pelota: the international and French federation sites list specialties, no recreational skill scale. Pick or self-check only. <https://www.fipv.net/en/la-federacion>, <https://ffpb.net>
   - Not readable on 2026-12-16 (403, 404 or empty), so no mapping: Playtomic 0-7, NPRP (Playbypoint), UTR, UTR-P, ITF World Tennis Number, USA Pickleball definitions, USA Table Tennis, platform tennis, Squash 57. Pick or self-check only until a public page is read. Do not retry the same URLs; the unread lead is the USA Racquetball ranking-range PDFs.
   - No provider page read publishes a conversion to another system; we publish none.
   - A mapped number never produces `new`: the lowest result is `beginner`.
4. **Cross-sport estimate.** A rule on the `sport_related.csv` pairs, not a model: we hold no player data. Input: a level the visitor set themselves in sport X (never another estimate; no chaining). For each pair X -> Y where the visitor has no own level in Y:
   - X level `new`: no estimate.
   - `effort` = easy and `tie` = skills: one band below the X level, never below Beginner.
   - any other pair (effort medium, or tie feel / court / equipment): Beginner; when the X level is Intermediate or Advanced the card adds "with a head start".
   - no pair: no estimate. Two source sports giving Y: show the higher.
   Never Advanced in a sport not yet played, never a number in another rating system. Always labelled "Estimate". The 16 pairs today (X > Y, tie, effort): Pickleball > Padel equipment easy; Pickleball > Tennis skills medium; Pickleball > Racquetball feel medium; Tennis > Padel skills easy; Tennis > Pickleball skills easy; Tennis > Squash skills medium; Padel > Pickleball feel easy; Padel > Tennis skills medium; Padel > Squash feel medium; Squash > Racquetball court easy; Racquetball > Squash court medium; Badminton > Tennis skills medium; Badminton > Table Tennis feel easy; Table Tennis > Badminton feel easy; Beach Tennis > Padel feel easy; Pop Tennis > Pickleball equipment easy. So only Tennis > Padel and Tennis > Pickleball step down one band; every other pair gives Beginner. Worked examples: Advanced tennis to padel = Intermediate (Estimate); Intermediate tennis to pickleball = Beginner, "expect to move up fast"; Advanced padel to pickleball = Beginner with a head start; Advanced pickleball to Basque pelota = no estimate.
5. **Event data.** `social_events.csv` gains `skill_min`, `skill_max` and `skill_basis`; the free text stays and is still shown. The reading rules and the row-by-row result are in the build spec, slice 1.
6. **Screens** (each a later, separate step): a level picker and self-check page; a level sort and optional filter on social listings; the estimate card; optional "Your level?" chips on the play-with-people and join screens of `app/start.html` (reverses 0058's "don't ask", only once filtering works, owner said yes 2026-12-16, open question 1); one line beside each partner app on what that app asks.

## Keep the details or hand off (owner 2026-12-16)
The owner wants levels and ratings integrated so the project can keep a visitor's details or direct them to other services to get games and people together. Two steps; only step A fits today's rules. Owner ruling 2026-12-16: "browser-only is enough for now", so Step A is the choice and Step B is not wanted now.

**Step A (owner's choice for now, 2026-12-16; fits the standing rules): keep it in the visitor's browser, hand off by link.**
- What is kept, per sport: band, how it was set (`pick` / `check` / `rating`), and when; for `rating` also the system and the number the visitor typed. Stored in `localStorage` under `cc.level` (shape in slice 3). Nothing is sent to us or to anyone; a "Clear my levels" control removes it. Blocked storage just forgets, as on the start page.
- What it does for the visitor: sorts and optionally filters the social series to their band (slice 4); shows estimates for related sports (slice 5); and on "Find people to play with" shows, beside each partner app, what that app asks for and which of the visitor's own details to bring: "Playtomic asks for a level on its own 0-7 scale. You told us Intermediate; set your level inside the app." We never pass a level or rating in a link, never pre-fill another service, and never state the visitor's number in another system (item 3: no conversions).
- What it needs in data: `player_platforms.csv` gains what each app asks (slice 6), from the app's public pages only, with `evidence` and `verified_on`; blank = not read, and the line is then left out.
- Hand-off targets are the existing link-outs: the organizer's page on each social series, and the partner apps in `player_platforms.csv`. No new service is contacted; no partnership or data-license emails (owner 2026-10-16).

**Step B (not wanted now, owner 2026-12-16; would need a new explicit owner ruling): keep details on our side.** A saved profile that follows the visitor across devices, or a list of players looking for a game, means accounts, a login, a privacy policy, storage of personal data and moderation. That reverses "no accounts" and the "we list no individual players" position, and is a different product step from this ADR. If the owner wants it, it gets its own ADR; nothing in slices 1-7 depends on it, and the `cc.level` shape below is the natural payload to sync later.

## Build spec
Shared facts for every slice:
- Band order and ids: `new`, `beginner`, `intermediate`, `advanced` (rank 0-3). Lower-case ids in data; capitalised labels on screen.
- Build: `.venv/Scripts/dbt build --project-dir transform --profiles-dir transform` (cloud sessions: the same command with the session's `dbt`); no `racketconnect.duckdb` yet: `python ingestion/fresh_db.py` first. A seed column change needs `--full-refresh`.
- Before every push: fetch, rebase onto `origin/main`, full build, `python ci/check_export_fresh.py`, `python ci/check_docs_hub.py`, `python ci/check_seed_evidence.py`. Ship with the `ship-pr` skill. One slice = one PR.
- `app/index.html` is large: read it only by line range around the named function.
- The export trails `main` by up to 12 h (`docs/export_workflow.md`): app code must work when the new keys are absent from `venues.json`.

### Slice 1: band the 84 skill rows (seed only, small)
Files:
- `transform/seeds/social_events.csv`: add three columns directly after `skill_level`: `skill_min`, `skill_max`, `skill_basis`. Edit with a script that reads and writes through Python's `csv` module, keeps UTF-8 and the existing line endings and quoting, and changes nothing else; `git diff` must show only the three new fields per row. Do not change `verified_on` (no page was re-read) or any `skill_level` text.
- `transform/dbt_project.yml`: under the `social_events` seed column types (beside `skill_level: varchar`), add the three as `varchar`.
- `transform/models/staging/stg_social_events.sql`: add `lower(nullif(trim(skill_min), '')) as skill_min`, the same for `skill_max` and `skill_basis`, after `skill_level`.
- `transform/models/marts/mart_social_events.sql`: pass the three through after `e.skill_level`.
- `transform/models/schema.yml`: on the `social_events` seed add `accepted_values` for `skill_min` and `skill_max` (`new`, `beginner`, `intermediate`, `advanced`) and `skill_basis` (`stated`, `mapped`), in the same `arguments: values:` form the `kind` column uses; add the three columns to the `mart_social_events` and `stg_social_events` column lists; extend the seed description with one sentence on the three columns.
- New `transform/tests/assert_social_events_skill_valid.sql` (model it on `assert_watch_events_valid.sql`, reading `stg_social_events`), failing on: only one of min/max set; min ranked above max; a band set with no `skill_basis`; a `skill_basis` with no band; a band set while `skill_level` is null.
- `docs/working_practices.md`: one clause in the seed list entry for `social_events` naming the three columns.

Values:
- `skill_min`, `skill_max`: both set or both blank.
- `skill_basis`: `stated` = both ends come from the organizer's level words; `mapped` = at least one end comes from a number through item 3; blank when the bands are blank.

Reading rules, in order (the list below already applies them; they are for new rows later):
1. Words win over numbers. Level words: beginner(s), novice, recreational, improvers = `beginner`; intermediate = `intermediate`; advanced, challenge, competitive, experienced = `advanced`.
2. "All levels", "all skill levels", "any mix of levels", "beginner to advanced", "beginners and experienced players" = `new` to `advanced`.
3. A beginner floor counts as `new`: organizers have no separate word for first-timers, so "Beginners", "Beginner", "Recreational/beginner" = `new` to `beginner`. Exception: a qualified floor ("high beginner") = `beginner`.
4. "Beginners welcome" or "beginner friendly" with no top stated = `new` to `advanced` (the phrase says a general session also takes beginners).
5. Numbers with no level words: map both ends through item 3 using the named system, or for pickleball the no-system cuts; a "+" top or a top of 4.0 or more = `advanced`; basis `mapped`. Padel numbers on a scale item 3 cannot map (NPRP, Playtomic 0-7 part-ranges, club letters) = blank.
6. When in doubt, leave the bands blank. Blank means "sorted after the matches", never hidden; a wrong band could tell someone a session is not for them.

Result for the 84 rows, by `series_key` (68 banded `stated`, 6 banded `mapped`, 10 text only; counted by script 2026-12-16):
- `new` to `advanced`, `stated`: every row whose text is exactly "All levels", "All skill levels" or "all levels" (13 rows), plus `p1-club-night`, `parkpadel-socials-sf`, `parkpadel-americanos-sf`, `parkpadel-socials-ssf`, `parkpadel-americanos-ssf`, `parkpadel-socials-wsac`, `parkpadel-americanos-wsac`, `ola-beach-tennis-open-play`, `kern-basque-club-pala-groups`, `bend-pickleball-club-organized-play`, `mesa-padel-club-saturday-open-play`, `cdmx-pride-pickleball-parque-mexico`, `nm-wells-park-senior-badminton`, `tx-padel39-open-play`, `tx-legacy-padel-open-play`, `tx-padel-society-round-robins`, `tx-pickleland-open-play`, `tx-austin-parque-zaragoza-open-play-pickleball`, `tx-serve-el-paso-open-play`, `tx-fredericksburg-pickleball-social-play`, `loreto-pickleball-club-open-play`, `palmas-pickleball-resort-open-play`, `reno-spec-tennis-rtc`, `nv-reno-tennis-center-pickleball-open-play`, `dilldinkers-henderson-pickleball-open-play`, `lifetime-green-valley-pickleball-open-play`, `lifetime-summerlin-pickleball-open-play`, `life-time-beaverton-pickleball-open-play`, `pdc-pickleball-club-open-play`, `sma-pickleball-club-open-play`, `international-nights-puebla-social-tennis`, the eight `silly-pickles-*` rows (the organizer says "All levels"; the DUPR bands only rank players inside the league), `ma-wellesley-warren-dropin-pickleball`, `pickleball-island-open-play`, `teton-county-rec-center-pickleball-open-gym`.
- `new` to `beginner`, `stated`: `p1-saturday-mixer-beginner`, `tx-padel39-intro-sessions`, `tx-serve-el-paso-newbie-night` (the listed 2.0-8.0 is the whole DUPR scale; the words win), `pickleball-xpo-beginner-open-play`, `kcparks-gregg-klice-pickleball`, `la-brec-youth-pickleball`.
- `new` to `intermediate`, `stated`: `nm-picklr-east-open-play-socials`, `mels-casa-social-ajijic-drop-in`.
- `beginner` to `intermediate`, `stated`: `padelup-culver-open-play-sat` ("High beginner to intermediate"; the NPRP numbers are not mapped).
- `intermediate` to `intermediate`, `stated`: `padelup-culver-open-play-mon`, `p1-saturday-mixer-intermediate`, `az-tucson-jcc-intermediate-pickleball-league`.
- `intermediate` to `advanced`, `stated`: `la-brec-greenwood-int-adv-open-play`.
- `beginner` to `advanced`, `mapped`: `learn-pickleball-pdx-open-play` (2.0 to 4.0), `mission-viejo-winter-pickleball-leagues` (DUPR 2.3 to 4.5+), `ut-ogden-marshall-white-indoor-pickleball-leagues` (2.5-3.0 to 3.5+), `tx-pickle-lab-sportsmonkey-winter-league` (floor from 1.5-2.0; top from the word Advanced).
- `intermediate` to `advanced`, `mapped`: `the-pickle-co-liga-azteca` (3.0-4.0), `irvine-impact-team-tennis` (NTRP 3.0 to 4.5/Open).
- Text only, bands blank: `vba-badminton-social` (a skill queue, no level named), `btsm-open-play-tower26` (no level named), `tx-deuces-padel-escalera-nights` (0.5-4.5 on an unnamed padel scale), `lake-chapala-pickleball-morning-drop-in` ('friendly' is not a level word and may be the beginner court), `bc-lake-country-padel-competitive-thu` (club letter scale), `ctp-winter-night-league-palm-desert` (one division of several known), `lgs-adult-pickleball-leagues` (only the beginner league is named), `tennacity-weho-dupr-pickleball-league` (no range), `teton-county-rec-center-red-ball-tennis` (a ball stage, not a level), `ek-padel-club-saturday-open` ("Open", 0-7 on a scale not read).

Check before committing (the lists were checked against the seed by script on 2026-12-16; rows added since need the reading rules): a short script must print rows with text = 84, banded + text-only = 84, and every `series_key` named above found exactly once. If the counts differ from the heading (68 / 6 / 10), trust the per-key lists, correct the heading numbers in this ADR in the same PR, and say so in the PR description. Any key in the seed with skill text that is not covered above: apply the reading rules, and list it in the PR description.

Done when: full `--full-refresh` build green including the new test; `check_export_fresh`, `check_seed_evidence`, `check_docs_hub` pass; no change under `app/`.

### Slice 2: export the bands and the mappings (small)
- New seed `transform/seeds/skill_rating_maps.csv`: `system_key, system_name, sport, band, low, high, cut_basis, evidence, info_url, verified_on`; one row per system and band, only for the systems item 3 maps (LTA padel, Padel Australia, NTRP, DUPR, USA Racquetball by letter in `evidence` with blank low/high). World Padel Rating goes in too, one row per range, with `band` blank, `cut_basis` = `label_only` and two extra columns `label_men`, `label_women` holding the guide's wording (recheck the pairing against the PDF by eye first); exported under `levels.systems` with `labels` instead of `cuts`. `bandFromRating` returns no band for it. `cut_basis` = `published` or `ours`; `evidence` quotes the provider's page or, for `ours`, states the cut is ours; `verified_on` 2026-12-16 until re-read. Add column types, a schema.yml description (required by `ci/check_dbt_descriptions.py`), `accepted_values` on `band` and `cut_basis` (`published`, `ours`, `label_only`), `relationships` on `sport`, the seed to `docs/working_practices.md` and to `ci/check_seed_evidence.py`'s table.
- `ingestion/export_app_data.py`, social loop: select the three new mart columns; when banded add `lv` = `[min rank, max rank]` (0-3) and, when the basis is `mapped`, `lb` = 1 (absent = stated). Keys in use on a social row, do not reuse: `n sp k o v c y x pr sc sk vo ll sl au ag ct pi u g z dw hs`.
- Same file, top level: `levels` = `{"systems": [{"id", "n", "sp", "basis", "cuts": [[band rank, low, high], ...], "u", "vo"}]}` from the new seed. Band wording stays in app code (it is our wording, not a sourced fact). Update the module docstring, `app/data-dictionary.md` (social section and top-level list) and any test that pins the export's key set.
- Do not commit `app/data/venues.json` (not one of the cases CLAUDE.md lists); the twice-daily export carries it.
- Done when: `python ingestion/export_app_data.py` runs locally, a banded row shows `lv`, an unbanded one has none, and the full build plus the three checks pass.

### Slice 3: level picker and self-check page (medium)
- New `app/levels.js`, loaded like `scope.js` and `date-pick.js`, usable from Node for tests (same export pattern as `date-pick.js`). It holds: band ids, labels and lines; the family list of item 1; the self-check scoring of item 2; `bandFromRating(system, number, levels)` using the exported `levels.systems`; `estimate(levels, sportsWithRl)` per item 4; `store` get/set/clear for `cc.level` with the same try/catch as `cc.start`.
- `cc.level` shape: `{"v": 1, "by": {"<sport name>": {"b": "intermediate", "how": "pick" | "check" | "rating", "sys": "<system_key>", "r": <number>, "at": "YYYY-MM-DD"}}}`; `sys` and `r` only for `rating`. Unknown or malformed content reads as empty.
- New `ci/test_levels.py` on the pattern of `ci/test_date_pick.py` (Node + `assert`): scoring for all 16 answer sets, each mapping's edges (LTA 3.0 Beginner / 3.5 Intermediate; Padel Australia 3.0 Intermediate; NTRP 2.5 / 3.0 / 4.0; DUPR 2.99 / 3.0 / 4.0), the four worked examples of item 4, no chaining, malformed storage. Add it to the CI job that runs the other `ci/test_*.py` files.
- New page `app/level.html`: choose a sport (the same sport list as `start.html`), then pick a line, run the self-check, or enter a rating (systems for that sport only). Shows the result with its label, the estimates (slice 5 may land with it), "Clear my levels", and a link back to the start page and the map. States on the page: "Stays in this browser. Nothing is sent." Add the page to `docs/README.md` (then `make hub`), and to whatever lists the public pages (`app/llms.txt`, the site nav if `ci/check_site_nav.py` covers it).
- Usage counting: at most one event when a level is saved, carrying the method only (`level-set/pick`), never the band, the rating or the sport.
- Done when: `ci/test_levels.py` passes, the page works with storage blocked and with an old `venues.json` that has no `levels` block (rating entry is then hidden), hub check passes, Pages deploy and the live page confirmed.

### Slice 4: sort and filter social listings (medium, map change)
- Applies only to series whose sport has a level the visitor set themselves; estimates never sort or filter.
- A series matches when `lv[0]` <= visitor rank <= `lv[1]`.
- Default, with no control touched: order is matches, then unbanded rows (text-only and no-text alike), then non-matches. Nothing is hidden. Within each group the existing order stands.
- One toggle, "Only my level": hides non-matches. Unbanded rows are never hidden. Hash parameter `lv=1`, handled where the other hash parameters are read and written.
- Badges (`socialBadges`): matched rows "Your level"; every banded row its range ("All levels" for 0-3, "Beginner to intermediate", or one band); `lb` rows add the tooltip "Mapped from the organizer's numbers (our mapping)". The organizer's text (`sl`) stays where `socialDetails` shows it. A row with neither text nor bands shows "Level not stated".
- Places to change in `app/index.html`, by name: `socialFiltered`, the "Join a game" list built from it (`leadGames`), the "Find people to play with" list (the `socials.filter` near `showSocial`), `socialBadges`, `socialDetails`. `app/ask.js` needs no change.
- Done when: with no saved level the map behaves exactly as before; with one, the three orderings above hold on all three lists; live site checked as text.

### Slice 5: cross-sport estimate card (small)
- Uses `Levels.estimate` from slice 3. Shown on `app/level.html` and under "Find people to play with" for a sport the visitor has no level in: "Estimate: Beginner with a head start, from your Advanced padel. Set your own level". Never used for sorting or filtering; never stored.
- Done when: the four worked examples render as written and a visitor with no saved level sees no card.

### Slice 6: start-page chips and partner-app lines (small; chips approved by the owner 2026-12-16, only once filtering works)
- `app/start.html`: on the play-with-people and join screens (scope ids in `app/scope.js`), when exactly one sport is chosen, a "Your level?" chip row (New / Beginner / Intermediate / Advanced, plus "Not sure" linking to `level.html`). It writes `cc.level` (method `pick`) and adds `lv=1` to the map link. Skippable; no chip is pre-selected unless a level is saved.
- `transform/seeds/player_platforms.csv`: add `level_ask` (what the app asks, in a short phrase, e.g. "own 0-7 level, set in the app") and `level_evidence`; public pages only, blank when not read. Export as `la`; "Find people to play with" then shows the hand-off line of "Keep the details or hand off", using the visitor's saved band for that sport when there is one.
- Done when: the hand-off line shows only for apps with a filled `level_ask`, and no link carries a level.

### Slice 7: second source pass (small, research)
- Read the unread leads and any new public URLs for the systems item 3 lists as unreadable; update `skill_rating_maps.csv` and item 3. The owner may report what the Playtomic and Playbypoint apps show (`source` = owner report, dated). Replace the DUPR draft cuts with DUPR's own once read, then re-run slice 1's mapped rows.
- Work through "Reading list for later" below in the same pass.

## Reading list for later (owner 2026-12-16)
Owner: "add to the plan to read the usa racquetball ranking range pdfs and all the other sports ranking/ratings docs so we can look at this later". Reading only, nothing built; part of slice 7. For each item, when read, record the published bands verbatim, the source URL and `verified_on`. Public pages only, no logins, no provider APIs. Pages that returned 403/404 on 2026-12-16 need a different public URL, not a retry of the same one.
- USA Racquetball: the ranking-range PDFs linked from usaracquetball.com/rankings ("Skill Divisions That Ranked Players May Play In") and the Ranking Guidelines page named in rule C.
- Padel: Playtomic 0-7 level labels (help centre and blog refused automated reads: another public route, or the owner reports what the app shows); NPRP (Playbypoint); recheck the World Padel Rating guide rows by eye.
- Tennis: UTR, ITF World Tennis Number, ITF ITN standards, the full NTRP per-level descriptions.
- Pickleball: USA Pickleball skill rating definitions, UTR-P, DUPR's band cut-offs (only in a graphic).
- Squash: US Squash band table if one exists; Squash 57 (England Squash).
- Table tennis: USA Table Tennis ratings. Platform tennis: APTA PTI. Badminton: USA Badminton / BWF recreational scale if any. Beach tennis: ITF / USTA.
- Every other sport in `transform/seeds/all_racquet.csv`: one check each for a governing-body rating or level scale; record "none published" where that is the answer (Basque pelota already checked: none).

## Rules for whoever builds this
- One slice per session and per PR, in order; start a slice only when the owner has said go for that slice. Slices 1, 2, 5 and 7 are fully specified here; 3, 4 and 6 touch page code and need more care with `app/index.html` and `app/start.html`.
- Do not: add accounts, logins, cookies or any server-side storage; send a level, rating or sport choice anywhere; call a rating provider's API or copy its player data; write partnership or data-license emails; use the owner's logins or read logged-in pages (ADR 0007); retry the URLs that refused on 2026-12-16; hide unbanded series; show an estimate as anything but "Estimate"; show a number in a system the visitor did not enter; edit `skill_level` text or `verified_on` while banding; hand-edit `all_racquet.csv`; run `make extract` / `make load`.
- Stop and ask the owner when: a row does not fit the reading rules and the per-key lists; a provider's page contradicts item 3; a slice seems to need a decision listed under open questions; anything would require Step B.
- Every mapped or estimated value carries its label on screen. Inferred is labelled inferred.

## Constraints
No accounts, bookings or payments. No rating-provider APIs, data or partnership emails (owner 2026-10-16): published band definitions from public pages only. No owner logins or logged-in pages (ADR 0007). Inferred is labelled inferred.

## Risks
- A band reads as a promise: every mapped or estimated value carries its label.
- 134 of 218 series state no level: a filter that hid them would empty the list, so they are never hidden.
- The banding of the 84 rows is our reading of the organizer's words; rule 6 (blank when in doubt) limits wrong exclusions, and the organizer's text stays visible.
- Playtomic, the most used padel scale in our regions, is unverified.
- Providers change bands: each mapping keeps `verified_on` and gets rechecked.
- A browser-only level is lost when the visitor clears storage or changes device; that is the cost of no accounts (Step B would be the fix, with its own costs).

## Open questions for the owner
1. Decided (owner 2026-12-16: "yes to start-page chips once filtering works"): the start-page "Your level?" chips reverse 0058's "don't ask skill on the start page", but only once filtering works (slice 6, after the filter slices).
2. Decided for now (owner 2026-12-16: "playtomic and nprp stay pick/self-check only for now"): no owner report of the apps' labels; Playtomic and NPRP stay pick/self-check only until the owner says otherwise or a public page is read (slice 7).
3. Decided (owner 2026-12-16: "keep new as a fourth choice"): New stays a fourth choice beside Beginner, Intermediate and Advanced; it is not folded into Beginner.
4. Decided (owner 2026-12-16: "agree on rules 3 and 4"): reading rules 3 and 4 stand (a beginner session takes first-timers; "beginners welcome" means open to all).
