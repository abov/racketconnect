# Usage analysis with GoatCounter

How to turn the anonymous counts (ADR 0013) into decisions. Counts are directional: ad blockers and Do Not Track hide some visits, there are no per-visitor funnels, and your own visits count until you exclude them (per browser and device: add `#toggle-goatcounter` to the live URL once, see `docs/feedback.md`; or GoatCounter -> Settings -> Ignore IPs).

## Read it without logging in
The [usage dashboard](https://abov.github.io/racketconnect/dashboard/usage) shows the roll-ups below as charts: link-out rate against the 25% target, funnel, who gets the clicks, sports and searches that found nothing, venue cities and weekdays, referrals and feature use. It reads only `docs/usage_daily.csv` and `docs/usage_events.csv`, so it is aggregate and public; raw paths, referrers and browsers stay in GoatCounter (owner login). Environments and local run: `dashboard/README.md`.

## Run it
1. One-off: GoatCounter -> Settings -> API -> create a token with "View statistics" only, put it in `.env` as `GOATCOUNTER_API_TOKEN`.
2. `make usage` (or `ARGS="--days 7" make usage`) exports daily counts to `goatcounter_daily.csv` in the shared raw folder and prints the report. Nothing is written to the repo.
3. For the beta, run it at the start and end of the round and paste the numbers into `docs/feedback.md`.

## Events (sent from `app/index.html`, and `start-*` from `app/start.html`; the detail is in the path, so each value is its own row)
| Event path | Meaning |
|---|---|
| `event/venue-open`, `event/linkout`, `event/sport`, `event/suggest-change`, `event/osm-edit`, `event/report-form` | the ADR 0013 set; `linkout` stays one total path (the north star) |
| `event/linkout-domain/<domain>` | which provider got the click |
| `event/linkout-kind/<kind>` | website, tickets, event-page, signup, details, `act-<type>` for a venue's join links, and `book` / `website` / `directions` for the button row under a place name (from 2026-12-18; `directions` also on event and social popups) |
| `event/linkout-sport/<sport>` | the sport filter that was active at the click (not the venue clicked) |
| `event/sport-pick/<sport>` | a sport was picked (same as `event/sport`, but one row per sport) |
| `event/empty-play/<sport>`, `event/empty-watch/<sport>` | a sport or filter pick left nothing on the map (`any sport` when none was picked) |
| `event/search-miss/<reason>` | a search found nothing: `no-match`, `zip-outside`, `place-no-venues`, `place-no-events` |
| `event/mode/<play or watch>`, `event/filter/<key>` | mode switches and filters turned on (surface, access, `offer-<code>`, the day picker's kind `date-<today|weekend|date|range>` and `date-nearest` = a "Next/Previous listed" button after "Nothing listed for this date"; never the date) |
| `event/ref/<source>` | the shared link that brought the visit (`?ref=`) |
| `event/demand-when/<weekday>-<am\|pm\|eve>`, `event/demand-where/<city> <state>`, `event/demand-sport-where/<sport> <city>` | looks at a venue by visitor weekday and part of day, venue city, and active sport filter (interest, not play; `docs/court_usage_plan.md`) |
| `event/ask-open`, `event/ask-kind/<reply kind>`, `event/ask-empty/<kind>`, `event/ask-sport/<sport>`, `event/ask-where/<city or area>`, `event/ask-map/<sport>` | the ask box (ADR 0033): opened, "Show on map" pressed under an answer, what kind of reply each question got (venues, events, clarify, refuse, ...), a search reply with no results, and the sport and place the question named. Sport and place are names from our own lists (`meta` in `app/ask.js`), never the typed text |
| `event/email-interest` | a tap on "Would you want these by email?" under the What's new strip (removed 2026-11-11; no longer fires, history only). Counts a tap once per browser; no address is asked or stored |
| `event/ask-feedback/<slug>` | the ONE event that carries typed text: a question the visitor chose to send with "Send this question to us" (shown only on an unanswered reply: refusal, no results, no gear data, "that's wrong"). The title holds the question, with emails, links and phone-like numbers removed. `usage_daily.py` counts it but keeps the text out of the committed `usage_events.csv`; `make ask-feedback` loads it into the local warehouse (below) |
| `event/start-open/<first-visit\|change\|link>`, `event/start-step/step-<N>`, `event/start-finish/step-<N>`, `event/start-date/<today\|weekend\|date\|range>`, `event/start-finish-via/<show-on-map\|closest-venue\|learn-more>`, `event/start-skip/step-<N>`, `event/start-intent/<scope id\|all-sports\|closest-venue\|none>`, `event/start-typed/<scopes\|chatbot\|none>`, `event/start-activity/<card>` (before 2026-12-10), `event/start-sport/<sport>` | the "Find my court" questions (`app/start.html`, ADR 0045): opened (`first-visit` = the map sent a first visit there, `change` = "Change my answers" on the map), each step reached once per visit, finished or skipped (Skip link or logo) at which step, the last choice once per visit, on finishing (`start-intent`, ADR 0051 and 0058: a scope id such as `set.book`, `set.players`, `spectate`, `join`, `practice.wall`, `trips`, or `none`, plus `all-sports` and `closest-venue` from the sports list; `near-me` only 2026-12-12 to 2026-12-16; steps since 2026-12-16 (ADR 0058): step 1 = the four goals, step 2 = a goal's screen; before 2026-12-12, ADR 0046 cards: `join`, `players`, `practice`, `watch`, `group`, `trips`, `none`; it replaced `start-activity`, which sent `play`/`watch`/`new`/`people`/`trips`/`none` at finish), where an "Or ask in your own words" question went (`start-typed`: `cards` = matched a card, `chatbot` = offered the chat link, `none` = no answer here), and on finish each sport picked. Never the place typed, the words of a typed question, the distance or the location. On the map after the questions: `results-show-all` ("Show everything" turned on) and `results-more` ("More options") |
| `share`, `shortlist-add/open/copy`, `focus-on`, `welcome-back`, `this-week-open`, `map-key`, `sheet-up` (phone results sheet pulled up) | habit events: is the feature used at all |

Never sent: search text, venue names, places, coordinates. Details are fixed vocabularies. The one exception is `ask-feedback`, only on a button press.

## Unanswered ask-box questions (owner 2026-11-10)
`make usage` then `make ask-feedback`: `ingestion/extract_ask_feedback.py` pulls the sent questions out of the GoatCounter export (merging days, since each export is 60 days), `load_raw.py` fills `raw.ask_feedback`, dbt builds `stg_ask_feedback` and `mart_ask_feedback` (grouped by normalized text, most-sent first, first and last day). Read it with `select * from marts.mart_ask_feedback` in DuckDB. For each question decide: a new rule in `app/ask.js` (add it to `chatbot/test_ask.js`), missing data (a seed edit or a lead), or out of scope; then log the outcome in `docs/feedback_log.csv` (`make feedback`). The CSV and the table stay local: the repo is public, so never commit the text or copy it into `docs/` or the dashboard. The one public place is the `ask-issues` workflow (daily, ADR 0062, `ingestion/ask_issues.py`): one GitHub issue per new question (label `ask-unanswered`, scrubbed text in a plain-text block, capped at 10 new a run), a +1 comment when it is asked again. Answer it in the data, then close it. If a visitor has Do Not Track on or the counter is blocked, the button says it couldn't send and links to GitHub instead.

## Questions this answers
| Question | Where |
|---|---|
| Does the map deliver? | link-out rate = `linkout` / `venue-open`, target 25% (`docs/feedback.md`) |
| Which providers matter? | link-outs by domain: prioritise verifying those providers' pages |
| Which sports convert? | link-outs by sport filter vs sport picks |
| Where do people look but find nothing? | `empty-*` plus `search-miss/place-no-venues` vs `mart_sport_gaps`: the report's last table. A sport with many picks and empty or sparse coverage is the next facility scan |
| Is Watch / Social used? | `mode/watch` vs `mode/play`, `linkout-kind` event-page / tickets / signup |
| Which communities send people who stay? | `ref/*` visits vs the link-out total (ask: do shared posts convert?) |
| Do people get answers from the ask box? | `ask-kind` refuse/clarify/offtopic share and `ask-empty` on the dashboard; a high share is the next rules to write. The last 7 days of questions and misses (refuse, support, gear, no results) and the test set's pass count show on how-its-built.html (`ask` in `app/data/build_stats.json`) |
| Does search demand match our coverage? | dashboard "Search interest against coverage": Google Trends interest per metro and sport (an outside signal, relative and sampled; the site's own events are sparse) next to venues and completeness; from `docs/search_interest_vs_coverage.csv` (`make interest`, `docs/search_interest_plan.md`) |
| Are the popular sports and cities also the accurate ones? | dashboard "Accuracy against popularity": picks, link-outs, asks and venue opens next to how complete each sport's and city's venues are |
| Which features can go? | habit events at zero after the beta are candidates to simplify |

## Check once
GoatCounter may keep one title per event path, which would merge the titles of `event/linkout` and `event/sport` (the original ADR 0013 events, where the detail was only in the title). The new `linkout-domain/*` and `sport-pick/*` rows do not depend on titles. After the first week of real traffic, open the dashboard: if `event/linkout` shows several titles, the title is kept per row and the old events can be retired in favour of the new ones.
