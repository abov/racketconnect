# 0074. What "accuracy" means, and a trust figure for the start page

Date: 2026-12-18. Status: proposed, parked for later (owner: "adr this for later"). Nothing is built yet. Open questions at the end need the owner's ruling.

## Context
The project reports "accuracy" in three places, and none of them measures the whole thing:
- `make eval-match` (ci/gold/place_osm_pairs.csv): precision and recall of the Overture-to-OSM place match on 534 labelled pairs. It covers only the matching step, the pairs are strata and not a random sample, and it reports 100% on most regions. A 100% here means "no errors among the pairs we labelled", not "the pins are right".
- `make pin-accuracy` (ci/pin_accuracy.py): rule flags on automatic pins (wrong region, offshore, duplicate, sport, city). A flag is a lead to look at, not an error, so a low rate does not mean correct pins.
- The ML ranker's leave-one-out accuracy (dashboard quality page): measures the review-queue ranker, not the venues.

None of them measures two things that matter to a player:
1. **Coverage.** A court that is not online cannot be found by any online method, so it is never in the data and never counted as wrong. Any pin-level score is blind to it.
2. **Staleness.** A page that was correct when checked may have changed, closed or vanished since. A "verified" row can go out of date without anything in the pipeline noticing, until `make check-pages` runs.

So the honest figure is not one number. It is several, each with its sample size, and some of them are estimates.

## Decision (proposed)
Measure three things separately and never publish a single "accuracy" word:
1. **Pin correctness.** Random sample of live automatic and verified pins, each checked against a public page. Report confirmed / contradicted / unclear, with sample size and a Wilson interval. Unclear is never counted as correct.
2. **Coverage (estimate).** Sample courts from a source independent of our pipeline (for example a public council or club list), and count how many we already hold. Report as a range with the sample size. This is the hardest measure and is reported only when a sample exists.
3. **Freshness.** Share of verified pages that still confirm their row, from `make check-pages`, with the date of the last check.

Start-page wording (draft): "Checked against public sources, last reviewed [date] · sample of [n] pins" beside a range where a sample supports one. Never 100%. A range is shown only when its sample is large enough to support it; the threshold is open.

Keep the existing tools, but rename their output so they do not read as the headline figure: eval-match is "matching accuracy (place pairs)", pin-accuracy is "rule flags", and the ranker score stays on its own page.

## Open questions (owner)
- Show a percentage on the start page at all, or only the review date and sample size?
- Should the correctness sample include courts we never found (needs an independent source for coverage), or only pins we already hold?
- Minimum sample size before a range is shown on the start page?
