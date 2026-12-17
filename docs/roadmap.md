# Roadmap: every open plan, decision and date in one place

Date: 2026-12-17. One index of what is open, what is due, and where each detail lives. It points to the existing documents and does not repeat their detail: `status.md` keeps the ranked priority list, `decisions/` keeps one file per ADR, and each `*_plan.md` keeps its own design. Update this page in the same PR as any change to a plan's status, an ADR's status, or a date below. Keep it short: one line per item.

## 1. Due now or past due

- **Friends beta (overdue).** Replies were due 2026-10-28 and findings 10-29 to 11-01 (`feedback.md`). The round was postponed with no date (owner, 2026-12-04). The start date is still unpicked. Nothing in "After beta" below can be ranked until it runs.
- **Minnesota stage 1 (unfinished since 2026-12-15).** The `venues.json` export needs the Colorado raw files, which the cloud checkout lacks; `make push-data ARGS=--push` for the MN raw files is still to run (`status.md`, item 0). Run it from a machine that has the raw files, or after pushing CO and MN.
- **Colorado data (unfinished).** The `raw-data` release lacks `osm_courts_co.csv`, `osm_parents_co.csv` and `osm_walls.csv`, because the cloud proxy refused the upload (2026-12-15). Needs an upload from the owner's machine. Then the CO parity research passes.
- **Quebec extract (status unknown).** Approved and "running" on 2026-12-16 (ADR 0057). Confirm it finished and that the pins are in `venues.json`.
- **Cloud routine first real run (unconfirmed).** The 2026-12-15 test of the twice-monthly routines was not recorded as done (`cloud_routines.md`, "Not yet proven"). Check the run on the ops page before the 2027-01-01 run.

## 2. Owner dates ahead

- **2026-12-18 to 12-24: support link decision (ADR 0063, proposed).** The owner's steps: read and decide tips-only or not (Dec 18); settle hosting (Dec 19); check the city licence rule and tip tax (Dec 20); create the Ko-fi page and project contact (Dec 21); ask for the PR (Dec 22); review and merge (Dec 23); pick when to revisit ads, listings and going private (Dec 24).
- **2027-01-01 and 01-15: twice-monthly routines** (`cloud_routines.md`). Parts 4c and 4d run on the 1st only.
- **2027-01-15: recheck pause ends** (`tournament_run_parts.md`, "Recheck pause"). Until then no routine rechecks.
- **January 2027: rechecks parked for the new year** (each in its own doc): Mexico City Open and FEMEPA (`event_group_search.md`); BC and Canadian federation calendars (`event_group_search.md`, `tournament_run_parts.md`); Texas MLP and PPA 2027 calendars (`event_group_search.md`); the Iceland BSÍ 2027 PDF, read by hand (`event_group_search.md`); Utah 2027 calendars; Whistler and Chic Pádel from 2027-01-16; Boston padel openings (`padel_scan.md`).
- **January 2027: events age filter rework** (ADR 0021; `player_finding_plan.md`). Removed 2026-12-14; decide what the control promises first.
- **February 2027: quarterly recheck of the Padel Pingpong sport page** (`sport_directories.md`).
- **Quarterly: search interest refresh** at home with `make interest-refresh` (`search_interest_plan.md`). The cloud routine is retired.

## 3. Decisions waiting on the owner

- **Proposed ADRs with no owner pick yet:** 0024 (social phase B), 0025 (favorites email), 0059 (skill levels, "keep as ADR for now"), 0061 (AI query parser; code merged but off until `CC_PARSER_URL` is set), 0062 (project inbox still open; `mailto:` chosen 2026-12-17), 0063 (above).
- **Global scale plan (draft, 2026-12-17):** the owner ranks six workstreams, each with a draft ADR: 0064 source registry and page reader, 0065 seed provenance, 0066 per-region build, 0067 vector tiles, 0068 country-neutral regions. Nothing built. See `global_scale_plan.md`.
- **Deferred:** ADR 0023 (read-only MCP server), until the beta shows demand.
- **Parked owner rulings:** walls as venues (ADR 0032 and `status.md`), resort and casino courts (ADR 0028), Hawaii resorts (ask first), Basque Pelota (public sources only).
- **Open owner rule for ADR 0053:** slice 3 (days open, no times) is open; exact hours stay a gradual effort (ADR 0048).

## 4. Regions and scopes in progress

- **Stage 2 and parity:** New York and Massachusetts (ADR 0056; MA walls, events and Pop/Beach Tennis sweep done 2026-12-16, street addresses open); Louisiana (ADR 0050, stage 2 started 2026-12-16); Iowa, Missouri and Wyoming (open items in `status.md`, item 0); Idaho and Utah (leads in `venue_leads.csv`).
- **Stage 1 only, automatic pins waiting for research:** Arkansas, Kansas, Nebraska, Oklahoma, South Dakota, North Dakota, Montana (ADR 0050). Alaska's OSM relation and real borders are open (`status.md`, item 0).
- **New countries and provinces:** Greenland (ADR 0054) and Iceland (ADR 0055) in progress; Quebec (ADR 0057) extract running; Ontario stage 1 (ADR 0060) with a Toronto pass requested 2026-12-17. Mexico is in `mexico_metro_trial.md` and ADR 0034.
- **Checks:** `python ci/region_parity.py --region XX --strict` (ADR 0014, `new_region_checklist.md`). The owner must run CA, NV, OR, WA and HI locally, since the cloud run lacked `osm_walls.csv` (`status.md`, item 1).

## 5. Plans (one line each; detail in the file)

- `global_scale_plan.md`: draft to rank; ADRs 0064-0068 (see 3).
- `self_service_plan.md`: the path to unattended merges; ADR 0019 stage 0 only. The auto-merge gate was retired 2026-12-01.
- `ml.md`: ML and agents strategy; phase 0 waits for the owner's OK. The LLM page reader runs only on the free rules engine until an API key and spend cap exist. The NAIP pilot was dropped.
- `recheck_queue_plan.md`: rank rechecks by expected harm; `make rank-rechecks`. Paused with the recheck pause.
- `gold_set_plan.md`: match gold set, 127 pairs; re-run `make eval-match` after each OSM refresh.
- `sport_discovery_plan.md`: plan only; starts after the beta.
- `sport_recommendation_plan.md`: steps 1 and 3 built; "Get started" guide built; sport card waits for beta question 9.
- `player_finding_plan.md`: plan only; ranked with beta question 8.
- `community_reports_plan.md`: steps 1-3 built; one-time `REPORTS_CSV_URL` setup pending.
- `court_usage_plan.md`: demand counts built; opt-in use reports and public data not started.
- `search_interest_plan.md`: built; quarterly by hand (see 2).
- `racket_vacations_plan.md`: data layer and chip built; more verified rows as found.
- `greenland_iceland_plan.md`: in progress (ADRs 0054, 0055).
- `monetization_ideas.md`: ideas only; revisit after the beta, ADR first.
- `ux_polish.md`: marked "proposal, no code changed", but `status.md` says visual polish is DONE (2026-10-23). The owner needs to confirm which is true.
- `mexico_metro_trial.md`: ADR 0034 trial, six border metros.
- `cloudflare_move.md`: parked 2026-12-08; GitHub Pages stays.
- `beach_tennis_watch.md`, `website_finder.md`, `gym_chain_scan.md`, `padel_scan.md`, `public_facility_scan.md`, `event_group_search.md`: scan logs and recheck lists, not plans; their "Recheck" lines feed section 2.

## 6. Where the rest lives

- Priority list with dated detail: `status.md`. Past history: `archive/session_digest.md`.
- Decisions: `decisions/` (each ADR header has its status).
- Doc hub, one line per doc: `README.md` in this folder.
