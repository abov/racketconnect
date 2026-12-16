# Overture/OSM match gold set: plan (first slice built 2026-10-17, see "First slice: result")

Written 2026-10-17. Goal: put a number on how often the pipeline links the wrong things (one pin that should be two, or two pins that should be one), so a change to a radius or a name rule can be judged by a score instead of by eye. Same idea as `ci/check_regions.py` and the review-queue leave-one-out check, aimed at the matching step.

## What is matched today

| Step | Model | Rule (vars in `transform/dbt_project.yml`) | Size now |
|---|---|---|---|
| OSM court -> facility | `int_court_pairs`, `int_court_clusters` | courts within 75 m are one facility; courts inside the same named school/park/club within 400 m too | 27,547 OSM courts -> 10,272 venues |
| **Overture place -> OSM facility** | `int_place_venue_match` | nearest OSM court within 100 m, or within 300 m when place and court have the same lower-cased name | 735 of 1,202 sport places matched |
| Hand-added venue -> known venue | `int_manual_venue_match` | nearest OSM court or strong-sport place within 150 m, unless listed in `manual_venue_no_merge.csv` | 10 known "do not merge" rows |

There is no name-similarity score and no address comparison anywhere: it is distance plus an exact-name shortcut. That is simple and explainable, but two kinds of mistakes are likely and neither is measured:

- **Wrong merge**: a different business within 100 m (the YMCA vs Neighborhood Pickleball case, 100 m apart, is why `manual_venue_no_merge.csv` exists). The match histogram says 55 of 735 matches sit at 75-100 m and 3 use the 300 m same-name rule; that is where wrong merges would hide.
- **Missed merge**: the same club mapped 100+ m apart (a big park, a campus), so we show two pins. 184 unmatched places have an OSM court within about 300 m; 99 are within 200 m.

## Proposal

**Step 1, the slice worth doing first (one session, no new infrastructure beyond one script).** Gold set for the Overture place -> OSM facility step only.

1. File `ci/gold/place_osm_pairs.csv` (not a seed; it is evaluation data, not warehouse input). Columns: `place_id`, `osm_element` (OSM id of one court in the facility, e.g. `way/123`; empty when the label is `none`), `label` (`same` = this place is part of that facility, `different` = this OSM court is another business/facility, `none` = no OSM court in the region is this place), `stratum`, `evidence`, `checked_on`. Keys are place ids and OSM element ids, not `venue_id`, because `venue_id` is a hash of the cluster and changes when clusters change.
2. Sample, stratified (the full 1,202 places are too many to check by hand, and a random sample would be mostly easy cases):
   - 20 matched places at 75-100 m, plus the 3 name-radius matches (suspect precision);
   - 20 unmatched places with an OSM court within 200 m (suspect recall);
   - 10 matched places under 50 m (control, expect all `same`);
   - the 10 `manual_venue_no_merge.csv` pairs as free `different` labels (already evidence-backed).
   About 65 labels.
3. Label from public pages only (CLAUDE.md rules): the place's own website address, the OSM tags/name, Overture address, city park pages. No Google data, no owner logins. Anything that cannot be decided is left out, never guessed (honesty rule).
4. Script `ingestion/eval_match_gold.py` (`make eval-match`, DuckDB only, local like `make rank-review`): for each gold row compare against `int_place_venue_match` / `dim_place.matched_venue_id`.
   - `same` + model puts place in the facility that holds `osm_element` = true positive; `same` + unmatched or other facility = false negative; `different`/`none` + model matched that facility = false positive.
   - Print precision and recall per stratum and overall, and list every wrong row so each failure becomes a rule change or a `manual_venue_no_merge` / seed fix.
   - Report only; no CI threshold at first (the gold set uses real data, CI uses fixtures). Because the sample is stratified, report per stratum and do not quote one blended number as the project's precision.
5. Use: change a radius or add a name rule on a branch, re-run `make build` and `make eval-match`, compare the two reports. This directly answers "is 100 m too tight or too loose".

**Step 2 (after step 1, only if it shows errors worth fixing).** Add a small random sample (about 40 places) so recall and precision can be stated for the whole table with a rough interval. Extend the gold file to `manual_venues` merges (150 m rule) using the merge decisions already recorded in the session notes (YMCA, university and park passes name many correct and wrong merges, so the labels exist and need only collecting).

**Step 3 (later, with the ML phase 2 ADR).** If step 1 shows distance alone is not enough, try a score from distance + name similarity + same city/address token; the gold set is what would let that be evaluated. Do not build the score before there are labels.

## Cheapest first slice

The 20 unmatched places with an OSM court within 200 m plus the 20 matched at 75-100 m: 40 labels, about one review-batch of effort, no schema or dbt change, and it answers both open questions (are we over-merging, are we missing merges). Script is about 40 lines of SQL + Python.

## What this does not cover

OSM-to-OSM clustering (75 m / 400 m) has its own gold need (a school with courts a few hundred metres apart); `assert_clusters_converged` only tests that the algorithm finishes, not that the groups are right. Add it as a second file once step 1 is in place. Sport assignment is separate and already has the review queue and `docs/review_priority.csv`.

## First slice: result (2026-10-17)

Built: `ci/gold/place_osm_pairs.csv` (40 hand-checked pairs), `ingestion/eval_match_gold.py` (`make eval-match`, local DuckDB, report only; CI runs only `--check`, which validates the file format). Labels come from OSM tags (parent polygon or court name, address tags) and public pages, with the evidence written on each row; pairs that could not be decided were left out, so the strata are smaller than planned (12 matched at 75-100 m instead of 20; 19 unmatched instead of 20).

| Stratum | Pairs | Result |
|---|---|---|
| matched 75-100 m | 12 | 12 correct (no wrong merge found) |
| name-radius matches (300 m rule) | 3 | 3 correct |
| matched under 50 m (control) | 6 | 6 correct |
| unmatched, OSM court within 200 m | 19 | **17 missed merges**, 2 correctly unmatched (a table tennis club and an online shop) |

Reading it: no sign of wrong merges, so the 100 m radius is not too loose. The misses are the other direction: places named after the park, school or centre that holds the courts ("Memorial Park Tennis Courts", "Fresno City College Tennis Courts", the Cubberley address) sit 105-182 m from the OSM courts and stay separate pins. Caution: the 19 were picked because their name or address pointed at the facility, so 17 of 19 is not a rate across all unmatched places; it shows the miss is real and has a pattern.

## Next slice (done 2026-10-17, see "Second slice" below; original plan)

1. Try the cheap rule the misses suggest: widen the radius to about 200 m when the place name or address contains the OSM parent's name (park, school, centre; the parent is already in `int_court_parent`) and nothing else is closer. Change it on a branch, run `make build` and `make eval-match`, and see if the 17 misses move without any of the 21 correct pairs breaking.
2. Add the random sample of about 40 places (plan step 2) so a whole-table precision and recall can be stated, and about 10 deliberate `different` pairs for the new rule (two clubs in one park; the YMCA and Neighborhood Pickleball case).

## Second slice: result (2026-10-17)

Rule added to `int_place_venue_match` (third tier `facility_name`, var `place_facility_match_radius_m: 200`; the old two rules win first, so their results are unchanged): a place the old rules leave unmatched joins the nearest OSM court within 200 m when (a) the distinctive part of the place name (generic words such as tennis, courts, club, park, school and single letters removed) equals or contains the court's parent name, or the reverse, 5+ characters; or (b) the place address equals the court's or the parent's address (street suffixes shortened). Golf-course and hotel parents never count for the name test (their bounding boxes swallow neighbours' courts; the Washoe Tennis Club / Washoe Golf Course case). Macros `facility_key` and `address_key` in `cross_db.sql`; `match_rule` column added to the model.

Gold file now 90 pairs, 3 new strata: `facility_rule_new` (16 places the new rule merges, checked), `random_within_300m` (26 labelled out of a seeded random 45 of the 830 places that have an OSM court within 300 m and were not already in the file; 19 skipped because no independent evidence, never guessed), `different_near_courts` (8 offices, events and clubs that share only nearness with courts).

| Stratum | Pairs | Old rule | New rule |
|---|---|---|---|
| matched 75-100 m, name-radius, under 50 m | 21 | 21 correct | 21 correct |
| unmatched, court within 200 m | 19 | 17 missed | 3 missed (Cuesta: different street number; Terra Nova: parent has no address; Stanford: campus name vs "West Campus") |
| facility_rule_new | 16 | 16 missed | 16 correct |
| random_within_300m | 26 | 25 correct, 1 missed | same (the miss is a court 258 m away, outside every radius) |
| different_near_courts | 8 | 8 correct | 8 correct (no wrong merge) |

Effect: 30 places now join an existing venue instead of being separate pins (the map goes from 10,273 to 10,250 venues; the difference is places that had no pin of their own). Read with care: the first two strata were picked knowing what the rule does, so they show it works on the cases it was built for, not a rate. The only unbiased row is the random sample: 0 wrong merges in 26, 1 miss, a small sample (a 95% upper bound on the wrong-merge rate is about 11%). Known soft spot: about a dozen of the 30 new merges are tennis academies or clubs sharing a school's or park's street address; they are treated as part of that facility (their sport is added to the venue). If you would rather keep operators as separate pins, restrict rule (b) to places whose own sport words match the court's sport.

Next: a second random sample (about 40, including places 300 m+ from any court, to catch missed merges the radius hides); pairs skipped for lack of evidence (Rancho Mirage Racquet Club vs The Club at Morningside, 36 m: possibly a wrong merge by the old distance rule) need a public page or an owner report.

## Third slice: second random sample, 300 m+ candidates (2026-10-18)

Drawn with `ingestion/draw_gold_sample.py` (seed **20261018**; population: every Overture place not yet in the gold file whose nearest OSM court is within 1,000 m; reproducible: same seed and same warehouse give the same draw). Three buckets, each sampled at random: 12 of 689 **matched** places, 14 of 108 **unmatched with the nearest court 100-300 m**, 20 of 189 **unmatched with the nearest court 300-1,000 m**. Labelled from OSM parents and addresses plus public pages (city parks pages, Pickleheads/KSBY/listing pages for who plays where). 32 of the 46 candidates got a label; the other 14 were skipped for lack of independent evidence (SJSU Club Tennis, San Francisco Tennis Academy, All Court Tennis Academy, Marina Racquet Club, Sai Tennis, ITennis L.A., Incline Tennis Club, Ojai Recreation Dept, Win Win Pickleball and others: usually coaches or clubs whose host court is not stated anywhere public). The file is now 121 pairs (+1 pair found while testing the fix, below).

| Stratum (new) | Pairs | Rule as it was (200 m) | Rule now (300 m + city guard) |
|---|---|---|---|
| random2_matched | 12 | 12 correct | 12 correct |
| random2_100_300m | 9 | 8 missed merges, 1 correct | 6 missed, 2 merged correctly, 1 correct |
| random2_over_300m | 10 | 1 missed (Arcadia), 9 correctly separate | same |

Whole file (121 pairs), old rule vs new: wrong merges **0 -> 0**; missed merges 13 -> **11** (the 4 older ones are unchanged); correct merges 88 -> 90. The earlier 90 pairs are untouched: all their `same` pairs and the 8 `different_near_courts` pairs still pass. `make eval-match` prints the per-stratum table.

What it shows:
- **Precision holds**: all 12 random matched places are right, so with the earlier 26 the random matched/near samples have 0 wrong in 38 (95% upper bound on the wrong-merge rate about 8%).
- **Recall is the weak side, and it is a distance problem**: 8 of the 14 places drawn from the 100-300 m unmatched band were checked missed merges (the other 6 stayed undecided, none was shown to be a different facility): a club or coach located at a park, school, resort or HOA whose courts sit 120-290 m from the Overture pin. So the missed share of that band is somewhere between 8 of 14 and 14 of 14. Past 300 m it is rare in this sample (1 of the 10 labelled; 10 more were not labelled).
- **A real wrong merge was caught before it shipped**: raising the radius to 300 m would have joined Atascadero Pickleball Club (plays at Colony Park Community Center, 5599 Traffic Way) to a court of Atascadero Unified School District, matching on the city name only. Added to the gold file as `different`.

Rule change made (small, in `int_place_venue_match`): `place_facility_match_radius_m` 200 -> **300**, plus a guard that a bare city name inside a longer park/school name does not count as a name match (an equal name, "Tustin Sports Park", still does; the first version of the guard broke that, the gold set caught it). Effect: 11 more places join an existing venue (all 11 inspected: Lorenzi Park, Woodhaven, Ridgemark, Craig Regional Park, Playa Vista, John Galvin, Andulka, Campbell and Rustic Canyon parks/centres, and two operators sharing a school's or park's street address), 10,248 -> 10,237 pins. The two gold misses it fixes are Lorenzi (207 m) and Woodhaven (217 m).

Still missed (6 in the new strata + Arcadia): La Costa Jr Tennis (resort parent, no address tag), Dinosaur Park (park nickname), Quail Lakes (HOA, no parent), Better At Pickleball (Olympic Training Center), K Orahood (JSerra High School address, parent has no address tag), Tennis Pickleball Lessons (Currie Middle School vs OSM name Sycamore Magnet Academy), Tennis Anyone (Arcadia High School). Proposed next rule, not built: a place whose pin falls inside the court parent's footprint and whose own category is a racquet sport joins that facility, for school/park/community-centre parents only (not golf or hotel); build it on a branch, list every newly merged place for review first, keep the 0-wrong bar. Needs the parent footprint, not just the centre point. Expected to fix 4-5 of the 7.

Side finding (not a matching issue): the Overture pin for "City of Fountain Valley Tennis Center" sits at 10540 Talbert Ave, while the city lists the tennis center at the Recreation Center, 16400 Brookhurst St; worth a look in the coverage pass.

## Fourth slice: footprint rule (2026-10-18)

New fourth tier in `int_place_venue_match`, `inside_facility` (vars `place_inside_match_radius_m: 350`, `place_inside_max_bbox_deg2: 0.0001`): a place the other three rules leave unmatched joins a court's park/school/centre when (a) its pin lies inside that feature's bounding box, which must be small (about 1 km2 or less: campus and big-park boxes swallow neighbours); (b) the nearest court of that feature is within 350 m; (c) its Overture category is a racquet lesson/court record (`tennis_court`, `pickleball_court`, `fitness_trainer`, `sports_and_recreation`, `sport_or_recreation_club`, `park`), not a gym or league; (d) its name does not say club, resort, country, association, society, league, federation, table, ping, badminton, squash, racquetball or handball; (e) no human 'reject' in `place_sport_overrides.csv` (ADR 0016 rejects mean the page names no courts). The exclusions come from a dry run of the plain "pin inside the box" idea on the 72 unmatched places that fall inside a box: it would have joined neighbouring businesses (Walnut Creek Racquet Club beside Heather Farm Park, Riviera Oaks Resort beside Ramona Oaks Park, Tustin Round Robin Pickleball beside Currie Middle School), so clubs, resorts and gyms are left as their own pins.

Effect: 28 more places join an existing venue (all 28 listed and read; nearly all are academies, lesson providers and park/school/college tennis-court records at the host's own address). Gold file 129 pairs (10 new `inside_rule_new` pairs; the 9 checked from the host address, plus the correction below).

| Whole file, 129 pairs | wrong merges | missed merges | correct merges |
|---|---|---|---|
| tier off | 0 | 21 | 90 |
| tier on | **0** | **4** | 107 |

The 10 `inside_rule_new` pairs were picked from the rule's own merges, so they only show it does what it was built to do. The independent evidence is the third-slice sample: of its 7 remaining misses, 4 are now merged (Dinosaur Park, K Orahood, Tennis Pickleball Lessons, Tennis Anyone) and 3 stay (La Costa: resort parent; Quail Lakes: no parent footprint; Better At Pickleball: gym category). Still 0 wrong in the random strata. Remaining 4 misses: Stanford West Campus (footprint 8 km2), La Costa, Quail Lakes, Better At Pickleball.

Two corrections found on the way:
- The first-slice `different_near_courts` pair "Itennis Tumanyani Shaurma" was labelled `different` from its odd name. Its phone is the one the City of Riverside lists for iTennis at Andulka Park (5201 Chicago Ave); the Overture name is wrong, the record is the park's tennis operator. Relabelled `same` (stratum `inside_rule_new`); the new rule had flagged it as a wrong merge, so the gold set caught its own error. `different_near_courts` is now 7 pairs.
- Fountain Valley: `City of Fountain Valley Tennis Center` (10540 Talbert Ave, 767 m from any OSM court, no website) is a misplaced duplicate of the real center at 16400 Brookhurst St, which is already a pin. Added to `closed_places.csv` with the evidence (that seed also takes records that are not at the listed location); its gold pair was retired (place gone).

Next: the three remaining misses need either the resort/hotel parents (La Costa) or a place address-to-court-cluster link that does not exist yet; not worth a rule until the beta shows they matter. Re-run `make eval-match` after every extract: the footprint tier reads OSM parent boxes, which change with each OSM refresh.


- 2026-11-28: re-run unchanged (0 wrong, 4 missed); retired 2 stale rows (Gerrish Swim and Tennis Club, USTA Northern California), file now 127 pairs.
- 2026-12-15: region seed slice, 56 pairs in 11 regions that had none (AZ, BC, HI, IA, ID, MX, NM, OR, TX, UT, WA), drawn with `draw_gold_sample.py --region XX` (seeds 20261018 and 20261215; strata `region_seed_matched` and `region_seed_100_300m`). Labelled only where OSM names, parents or addresses decide it (about half the draw was skipped); 0 wrong merges, 0 misses. The matched stratum is biased toward easy cases, so read it as a smoke test per region, not a rate. Still unlabelled then: CO (labelled the same day, next line) and the stage-1 regions (no Overture places loaded).
- 2026-12-15: Colorado, 7 pairs (same draw method, after a CO-only OSM extract in a cloud session). Rechecked the same day on a `fresh_db.py` warehouse once the release had the CO OSM files (4,078 courts): all 7 pairs resolve, 100% precision / 100% recall. First wrong merge in the file: Table Tennis Connections (indoor, Boys & Girls Club, 1608 Lancer Dr, Fort Collins) is merged with a Lincoln Middle School outdoor tennis court 68 m away. The place match has no "do not merge" list (only `manual_venue_no_merge.csv` for hand-added venues), so it stays open; a sport-mismatch guard (table tennis place vs tennis court) is the likely rule. Added 2026-12-15 (owner yes): the `distance` rule in `int_place_venue_match` skips a place whose name says table tennis, badminton, squash or racquetball when the OSM venue's tagged courts carry none of those sports (unless the name also names a venue sport or the street address matches); 25 places now get their own pin.
- 2026-12-15: Minnesota, 9 pairs (same draw method, after an MN-only extract in a cloud session; the `raw-data` release still lacks the MN files). 1 wrong merge: Detroit Lakes Skate Park Association (an Overture `tennis_court` place) is merged with an unnamed pickleball court in People's Park 70 m away; the sport-mismatch guard (#1554, which fixed the CO pair) does not catch it, since the place is a non-racket org with a court category. 1 miss: Forest Lake Area Pickleball (address "Fenway Park, 5530 206th St N") is not matched to the OSM Fenway Park feature 183 m away (pickleball among its sports).
- 2026-12-15: `address_key` also shortens compass directions (East -> e, North -> n, ...): 4 more places join their venue by same address (Sun City, SaddleBrooke, Canyon Lake, Scholl Canyon); gold set unchanged; the sport guard's same-address exemption now sees Bintang Badminton = The Hub.
- 2026-12-15: New York, 13 pairs (9 same, 4 different; same draw method after NY-only OSM and Overture extracts in a cloud session; the `raw-data` release still lacks the NY files). One wrong merge: Gotham Pickleball (4 indoor courts, 5-25 46th Ave, Long Island City) is merged by the `distance` rule with an outdoor tennis court in Gantry Plaza State Park 91 m away; the sport guard does not cover pickleball, so it stays open. The local NY build also fails `assert_no_duplicate_venues` (Court 16 Downtown Brooklyn) and `assert_padel_has_supporting_signal` (10 rows); CI has no NY raw data, so neither shows there yet.
- 2026-12-15: `sport_guard_split`, 10 pairs (of the 20 places the sport guard (#1554/#1555) now keeps unmatched; 10 skipped, evidence could not decide): 7 same = guard false positives (place inside the same park/sports complex as the court: West Newport Park, James Kenney, 3 Mexican unidades deportivas, Club Cuicacalli, La Loma), 3 different. Built (same PR): no guard when the place lies inside the bounding box of the court's park/community-centre parent (fixes West Newport Park and James Kenney; recall 0/7 -> 2/7, no other place changes venue). The 5 Mexican pairs need an MX `osm_parents` extract first (the current file is partial and has none of those complexes); sports-centre parents stay excluded (Concord TTC is `different`).
- 2026-12-15: Massachusetts, 9 pairs (8 same, 1 different; same draw method after MA-only OSM and Overture extracts in a cloud session; the `raw-data` release still lacks the MA files). 0 wrong merges, 1 miss: Indian Ridge CC Tennis (Andover) is not joined to the courts in Indian Ridge Golf Club 193 m away. 14 of 23 drawn pairs skipped (unnamed courts, no parent). With the MA raw rows loaded locally, `assert_padel_has_supporting_signal` fails on 3 MA padel pins (Padel Boston, a Hopkinton club under construction, one unnamed OSM court); CI has no MA files, so it stays green until the MA raw files are pushed.
- 2026-12-15: Louisiana, 9 pairs (8 same, 1 different; same draw method after LA-only OSM and Overture extracts in a cloud session; the `raw-data` release still lacks the LA files). 0 wrong merges, 0 misses. 9 of the 18 drawn pairs were skipped as undecidable: several unnamed courts get the Jean Lafitte National Historical Park relation as parent (Franco's, Audubon, Paddles Up, MacAlester & Meligy), which says nothing about the venue.
- 2026-12-15: non-racket guard (owner request): the `distance` rule in `int_place_venue_match` skips a place whose name says a non-racket sport (skate, BMX, baseball, softball, soccer, football, hockey, lacrosse, rugby) and names no racket sport or court; only Detroit Lakes Skate Park Association changes (MN wrong merge fixed), "Levelland Skate Park and Tennis Courts" stays joined.
- 2026-12-15: the sport guard covers pickleball, narrowly: a place name with pickleball but no court(s)/cancha, more than 50 m from an all-outdoor venue tagged only with other sports, no longer joins it by distance (aimed at Gotham Pickleball; NY raw data is not in the release, so unconfirmed here). Gold set unchanged (100% / 98%); 5 places unlink, 2 wrongly (Carmen Sanz Pickleball at Lafayette Tennis Club, Prescott Pickleball Association on the 12 tennis-tagged Pioneer Park pickleball courts), both re-linked in `place_venue_link.csv`. The unconditional version broke 23 matches, mostly outdoor pickleball on tennis-tagged courts.
- 2026-12-15: Jr Hornets Tennis Academy (Fullerton College, 321 E Chapman Ave) fixed by a `place_venue_link.csv` row: its pin lies inside both the college's and Fullerton High School's bounding boxes, the college courts are now 365 m away (past the 350 m `inside_facility` cap) and the high-school courts 324 m, so it joined the high school, which then carried the college's address. `inside_rule_new` 8/9 -> 9/9 found; all strata on main 162 TP / 9 FN -> 163 / 8, no other row changed.
- 2026-12-15: 8 gold misses joined by hand in `place_venue_link.csv` (owner's call; evidence = the gold rows): La Costa Jr Tennis, Quail Lakes Racquet Club, Better at Pickleball (beyond every radius) and the 5 Mexican `sport_guard_split` pairs (Javier Rojo Gómez, Victoria de las Democracias, CONADE, Club Cuicacalli, La Loma; sports-centre/club grounds the park-parent exemption does not cover, or no MX parent yet). All 201 scored: 99% recall; Jr Hornets Tennis Academy stays missed (its own session). These pairs now measure the seed, not a rule.
- 2026-12-15: Mexico OSM parents re-extracted (cloud, parents only, owner's call): `osm_parents_mx.csv` 3,058 -> 39,185 rows. Live matches 2,155 -> 2,164; gold unchanged (every region 100% precision, all 99% recall). Of the 3 non-sports-centre MX `sport_guard_split` pairs, Javier Rojo Gómez now joins by rule (park parent, 77 m); Club Cuicacalli and La Loma courts have no OSM parent, so they stay on their seed links (no model change). Javier Rojo Gómez keeps its seed link until the owner runs `make push-data ARGS=--push` (cloud sessions cannot upload). Three MX complexes mapped as a court that is the parent of their own courts made duplicate pins: merged in `court_group_merge.csv`.
- 2026-12-15: `facility_name` also joins a place whose address line starts with a feature name ("Fenway Park, 5530 206th St N") equal to the court's or its park's name, within 300 m: fixes the MN miss Forest Lake Area Pickleball; it changes no other link in any region. Gotham Pickleball (NY wrong merge) is covered by #1569; NY Overpass tiles around Long Island City failed in the cloud extract, so still unconfirmed here.
- 2026-12-15: confirmed with a full NY extract that #1569 did not unmerge Gotham Pickleball (two Gantry Plaza courts are tagged tennis;pickleball, so the place counted as a sport match). The pickleball guard now ignores that match unless the name also says tennis; Gotham is the only link that changes in any region; gold 100% / 100%.
- 2026-12-15: Indian Ridge CC Tennis (MA miss) joined by hand in `place_venue_link.csv`; with LA and MA extracts loaded, all 241 live gold pairs pass (0 wrong, 0 missed).
- 2026-12-16: Iowa and Washington slice, 21 pairs (IA 9 same; WA 10 same, 2 different; `draw_gold_sample.py --region IA|WA --seed 20261216`, close 12 / mid 10, on a `fresh_db.py` warehouse). IA now 12 pairs, WA 18: 0 wrong merges, 0 misses. 14 of 35 drawn pairs skipped as undecidable (courts with no parent or name; two table-tennis clubs in parks with tennis courts; Upper Woodland Tennis Courts, whose Overture pin sits at NE 50th St by University Playground instead of in Woodland Park).
- 2026-12-16: Arizona and Oregon top-up, 20 pairs (AZ +10 -> 16, OR +10 -> 17; seed 20261216, `draw_gold_sample.py --region`, 46 drawn, 26 skipped as undecidable; new stratum `region_seed_over_300m` for unmatched places 300-1,000 m from the nearest court). OR: 0 wrong, 0 missed. AZ: 0 wrong, 2 missed: Ahwatukee Tennis Center and Ahwatukee Community Swim, Tennis and Event Center (both 4700 E Warner Rd, Phoenix) are not joined to the center's 6 OSM tennis courts 104-206 m away, whose only parent is the adjoining Ahwatukee Lakes Golf Club (golf parents never count for the name/address rule); both joined by hand in `place_venue_link.csv` (owner request), AZ now 100% / 100%. Scottsdale Ranch Park (17 courts 124-301 m away, no OSM parent) added afterwards as a gold pair and seed link (owner request; city park page is titled "Scottsdale Ranch Park & Tennis Center"), AZ 17 pairs. Skipped also and Newport Pickleball Club (same address as Frank Wade Park, but no public page says it plays there).
- 2026-12-16: `osm_parents_mx.csv` pushed to the raw-data release by `add-region-raw.yml` (new `osm_kinds=parents` input, run 49658213048); Javier Rojo Gómez seed link dropped: it joins by rule (`distance`, 77 m). Gold unchanged: every region 100% precision, 0 missed.
- 2026-12-16: Upper Woodland Tennis Courts misplaced duplicate (726f3d2e, 1000 NE 50th St) added to `closed_places.csv` (it was a skipped draw, no gold row). The correct record already joins the Woodland Park courts.
