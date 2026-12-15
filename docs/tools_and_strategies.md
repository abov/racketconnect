# Tools and strategies

One-page inventory. All links and docs: [`README.md`](README.md) (project hub). Layout and layers: [`architecture.md`](architecture.md). Decisions: [`decisions/`](decisions).

The long version is the owner's Google Sheet [RacketConnect tool dictionary](https://docs.google.com/spreadsheets/d/1RWONK-tLDJh5lRNyAISlNMEY4UH9ZHWGSW2ytlo5k1c/edit) (private; every tool with what it is, how it is used here and elsewhere, lifecycle stage and license, plus a lifecycle tab and a glossary). Whenever a tool, library, service or data source is added or removed, update the sheet (a row on the Dictionary tab, and the Lifecycle tab if a step changes) and this page in the same change.

## Languages and runtime
- Python 3.12 (ingestion, export, checks, ML), SQL (dbt), JavaScript/HTML/CSS (map), Bash and `make` as the task runner.
- `.venv`; `requirements-ml.txt` for the optional ML dependencies.

## Data sources (public and open only)
- OpenStreetMap via Overpass (courts, walls, parent parks and schools), Overture Maps places and addresses (S3), US Census place and county boundaries (Mexico and British Columbia: Overture divisions municipios, regional districts and localities, ADR 0034, 0042), Nominatim reverse geocoding (cached), the Google Sheet sports list, public venue and city pages, community reports and GitHub issues.
- Not used: Google Places (ADR 0005), owner logins (ADR 0007), directory sites whose terms forbid reuse.

## Back end
- Python extract/load scripts in `ingestion/`; one shared raw-CSV folder across worktrees (`rawdir.py`), one DuckDB file locator `dbfile.py` (`racketconnect.duckdb`, old name as fallback, ADR 0052); `load_raw.py` shrink guard.
- DuckDB as the only warehouse (ADR 0018); `fresh_db.py` rebuilds a worktree database in about a minute.

## Transformation (dbt)
- dbt-core + dbt-duckdb; staging, intermediate, core (star schema) and marts; about 28 CSV seeds as the knowledge layer; `adapter.dispatch` macros kept.
- Proximity clustering of courts into venues, Overture-to-OSM place matching, rules-based confidence score (`rules_v2`), sport-fit reference table.
- dbt tests and dbt docs (lineage and data dictionary); dbt model contracts enforced on the five marts the app export reads (`transform/models/schema.yml`).

## Data quality and governance
- Evidence required on every seed fact (`evidence` + `verified_on`); confirmation levels; `inferred` labels and provenance fields (`address_source`, `address_distance_m`).
- Privacy: homes show the city only, no personal contact in outbound requests, phone numbers never exported.
- Export release (`ingestion/fetch_export.py`, `make fetch-export`; the `export-venues` workflow publishes `venues.json.gz` + `changes.json`, `docs/export_workflow.md`).
- Players' indoor/outdoor reports (map popup -> GitHub issue form, counted by `ci/aggregate_setting_reports.py`, rows only when 2+ reporters agree; ADR 0008 update 2026-12-01).
- Search-interest refresh without a model (`ingestion/search_interest_refresh.py`, `make interest-refresh`, local browser window; `docs/search_interest_plan.md`).
- Quality scorecard with a 35-day freshness SLA and a no-regression check; setting, surface and court rows: monthly page re-read (`ingestion/reconfirm_setting_rows.py`, guard `ci/check_setting_recheck_guard.py`, 90-day warning `assert_setting_seeds_fresh`) and per-region indoor/outdoor/unknown trend with swing warnings (`ingestion/setting_buckets_trend.py`, `ci/check_setting_swings.py`); link and website checkers; coverage reports; hand-labelled gold set for the match (`make eval-match`).
- Event source watch (`ingestion/watch_event_pages.py`, `.github/workflows/event-source-watch.yml`, weekly + manual, no model; reuses the `make check-pages` fetch and hash): fetches the `watch_url` pages and small organizer/club home pages of the active rows in `docs/event_sources.csv`, compares a text hash with the snapshot (the `source-snapshots` release asset), opens ONE issue for pages that changed, vanished or became readable (tournament Part 3 reads it first), and counts runs a page went unread; 2 in a row lists it in `ci/exception_queue.py` by URL for a local browser read. Never Instagram, never a bot-checked page (`status` blocked); offline test `ci/test_watch_event_pages.py`.
- Live events watch (`ci/check_live_events.py`, `.github/workflows/live-events-watch.yml`, every 12 hours, no model): an upcoming seed event missing from the deployed map, or with other dates, for 30+ hours fails the run and opens one issue (`docs/export_workflow.md`).
- Refresh checks Action (`ci/refresh_checks.py`, `.github/workflows/refresh-checks.yml`, 2nd and 16th 03:37 UTC + manual, no model, only `GITHUB_TOKEN`; skipped unless the repo variable `AGENTS_ENABLED` is `true`): the scripted part of Part 5 (`docs/refresh_agent.md` steps 5 and 7: link checks, dbt build, scorecard, regression, export, venue-drop and refresh-diff gates, CI checks) on the open tournament cycle PR (else main) from the `raw-data` release. Commits nothing and edits no seed; link failures are leads only (ADR 0017 class E). Writes pass/fail per gate to the run summary, fails the run on a failed gate and opens or updates ONE issue ("Refresh checks failed"). Shadow for one cycle next to Part 5; offline test `ci/test_refresh_checks.py`.
- New-link check (`ci/check_new_links.py` in CI, 2026-12-04 security review): fails on a new risky-shaped link or too many new link domains in one change; checked domains go in `ci/reviewed_link_domains.txt`; a speed bump for agent merges, not a guarantee. Session guard hook (`.claude/hooks/guard.py`, test `ci/test_guard_hook.py`) stops `.env` reads from every shell tool; past ~150k context a cloud session starts its own successor session (2026-12-10).
- Venue days seed (ADR 0053): `transform/seeds/venue_days.csv` (days of the week a venue's own page says it is open, no times, OSM day selector) feeds `mart_venue_finder.days_text` and the export's `dw`; `ci/check_venue_days.py` (CI) checks each row with `parse_days` and that the venue has no `venue_hours` row; `ci/check_export_fresh.py` checks it reached venues.json (`dw`, `hv`, no `oh`). Days of OSM hours whose times do not parse are read at export by `days_from_osm`.
- Venue hours seed (ADR 0043): `transform/seeds/venue_hours.csv` (hours a venue's own page states, same OSM subset as `ingestion/opening_hours.py`) wins over OSM hours in `mart_venue_finder`; `ci/check_venue_hours.py` (CI) checks each row parses and quotes its page; `ci/check_export_fresh.py` checks it reached venues.json (`hv`).
- Today / On now for Watch & Social (ADR 0043): `ingestion/schedule_days.py` reads weekdays (`dw`; "Weekdays"/"Weekends", ranges, "Daily; ..." with no other day named) and, only when every named day states a clear start-end time, per-day ranges (`hs`, in the export's `hours` table) from `social_events.schedule`; `ci/test_schedule_days.py` checks the readers, `ci/check_schedule_coverage.py` (CI) lists the series that do not parse and fails if the share drops under its floor. Unparseable stays "Day / Time not listed", never guessed.
- Map `scope` (ADR 0051, first slice): `app/scope.js` holds the start-page tree (Play / Spectate, Practice, Play a set game, Find new games & events, their options) and maps each pick onto existing link keys (`mode`, `solo`, `offer`, `lead`, `open`); `#scope=practice.wall` works on the map (explicit keys in the link win; `open=players|court` opens the map's players or court-size box); `ci/test_scope.py` (CI) tests it offline. The start page (`app/start.html`) is built on it; its page-1 side note offers "What can I play near me?" and "Show me them all" (every sport of the map data, Learn more and Closest venue, nearest named non-members venue by straight-line distance), and the other side notes sit right on wide screens and under the choices on phones, closable.
- Date picker (ADR 0047): one day picker, days only (no hours, owner 2026-12-10), on Play, Events and Vacations: Any day, Today, This weekend, a date or a range. Pure logic in `app/date-pick.js` (`datesFor`, `dayOnly`, `eventStatus`, `nearestListed` for the "Nothing listed" alternatives, `tripStatus` for camp sessions from `vacation_sessions.csv`; uses `OpenPlay.localDate` from `app/open-play.js`); link key `date=`, old `at=`, `today=`, `now=` still read; `ci/test_date_pick.py` (CI) tests it offline.
- ADRs as the decision record.

## ML and AI
- scikit-learn review-queue ranker (suggests only; never feeds dbt or the map).
- Gold-set evaluation of the entity-resolution rules, enforced in CI.
- Address fill by deterministic tiers (OSM tags, nearest Overture point, Nominatim, official page).
- Website finder (`make find-websites`, `docs/website_finder.md`): lists pins with no website, proposes pages from Overture neighbours, Wikidata (CC0), district host patterns and a person's hints, checks each page by code (name, place kind, city/street), writes seed rows for the sure ones and a review queue for the rest; a cheap model (Haiku) judges only the queue.
- LLM page reader (ADR 0017): fixed fields, exact-quote check in code, staged candidates, human approval, spend cap.
- Imagery checks for padel court size (`ingestion/imagery_crop.py`). The NAIP aerial pilot was dropped and its code deleted 2026-12-01 (recoverable from git).

## CI/CD
- GitHub Actions: `ci.yml` (fixture data, gate scripts, `dbt build`; path-aware since 2026-12-04: a docs-only PR, decided by `ci/docs_only.py`, skips the heavy steps but the `dbt-build` check still reports), `issue-to-pr.yml`, `venue-recheck.yml` (monthly `make reconfirm`, opens a PR), `usage-refresh.yml` (weekly `make usage`, opens a PR), `pages.yml`, `export-venues.yml`, `add-region-raw.yml` (by hand: adds one region's Overture places + addresses, OSM courts/parents/walls via Overpass and a Census border to the `raw-data` release, then reverse-geocodes its blank pins into one PR per region; for when the extract was not pushed locally), `refresh-checks.yml`, `event-source-watch.yml`, `live-events-watch.yml`, `weekly-audit.yml` (Monday issue of guarded-path merges plus a 10% sample; also the 2nd/16th dead-man's switch for the tournament PR), `pr-unstick.yml` (labels PRs that conflict with main).
- Uptime check (live since 2026-11-11, ADR 0037): UptimeRobot free, two monitors on the live page and `data/venues.json`, email alert to the owner; nothing in the repo or the page. Pipeline health stays with Elementary (`docs/data_observability.md`). Delivery speed, conflict commits and Claude token use: `make ops-metrics` (`docs/ops_metrics.md`; `gh` CLI plus local session logs, nothing sent anywhere). Live view of what Claude sessions are doing: `make agent-activity` (`docs/agent_activity.md`; local page from the same session logs, stdlib only).
- Squash-merge after green checks; `venues.json` regenerated, never hand-merged.

## Front end
- Static MapLibre page (`app/index.html`) over one `venues.json`; Play / Watch / Social modes; filters in the URL; link-outs; suggest-a-change form; GoatCounter analytics (ADR 0013); GitHub Pages hosting.
- `ingestion/build_us_ca_outline.py`: Overture division polygons -> `app/data/us_ca_outline.json`, the light state and province lines for every US state and Canadian province not yet covered (Greenland and Iceland: `greenland_iceland_plan.md`). Dictionary Sheet row to add by the owner.
- `ingestion/build_is_gl_outline.py`: Overture division polygons -> `app/data/is_gl_outline.json`, the light outline of Iceland's 8 regions and Greenland's 5 municipalities (13 features, outline only, no pins; count check `check_is_gl_outline` in `ci/check_regions.py`). Dictionary Sheet row to add by the owner.
- `ingestion/popular_views.py`: usage events CSV -> `app/data/popular.json` for the "Popular on RacketConnect" tag (20+ city opens in 30 days, rounded down, views only; ADR 0048). Dictionary Sheet row to add by the owner.

## Workflow and agentic strategies
- Twice-monthly runbook; git worktrees per session; one task per session with hand-off in the PR description (`docs/sessions/` is only for the automated routines); `CLAUDE.md` and memory files as persistent guidance.
- Cost control: cheapest path first, narrowest check first, no scheduled tasks or extracts unasked.
- Observe, propose, verify, merge loop; automated gates in place of pre-approval; staged autonomy (ADR 0019): agents open PRs, humans merge, a class auto-merges only after it earns it and the owner switches it on; kill switch and spend cap ($20/month) ([`self_service_plan.md`](self_service_plan.md)).
- Honesty over polish: label inferred data, never present guesses as confirmed.
