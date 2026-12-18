# RacketConnect

Racket-sport venue finder for the western US, Texas, British Columbia and a Mexico pilot (region list: `ingestion/regions.json`; ADR 0014, 0028): Python ingestion -> dbt (DuckDB, the only warehouse) -> static MapLibre map in `app/`. Product name RacketConnect (ADR 0029); the repo, DB file, dbt project and env vars keep the `courtconnect` names.
README.md has the full story; read it only if you need background. Mission (ADR 0015): one map for every racket sport in every region covered: find a court, watch a match, try a new sport, find people to play with. Long-term goal: run itself with as little human review as possible, agents working behind automated gates (`docs/status.md`).
Decisions are in `docs/decisions/` (numbered ADRs, one file each, status in its header; read only the one you need).

## Commands (run from Git Bash on Windows; full list with every `make` target: `docs/commands.md`)
- `make build`      dbt seeds + models + tests (the main check; run after any change to `transform/`)
- `make build-changed`   only what changed since the last good build, plus downstream (`ingestion/build_changed.py`; no `make` in Git Bash: run the script; `--full` or `--dry-run`). For seed, model, macro and test edits. After loading raw data it cannot see the change: run `--full`. CI and the last check before a PR are the full build.
- `make app-data`   export `app/data/venues.json` and its uncommitted split `pins.json` + `map.json` + `details.json`, which the map loads; `make app` serves it at localhost:8765. Commit `venues.json` for a new region/sport, Experiences (`racket_vacations.csv`) or `sport_also_played` row (CI `ci/check_export_fresh.py` fails without it; new `venue_hours`/`venue_days`/`watch_events`/`social_events` rows verified within 2 days pass as export-pending, owner 2026-12-15), or when it must be live today. Other seed/model PRs skip it: `export-venues.yml` re-exports twice a day and opens a PR, so the map can trail main by up to 12 h (`docs/export_workflow.md`).
- `make extract` / `make load`   refresh raw data (extract ~15 min; don't run unless asked)
- `dashboard` skill: usage and data-quality dashboards, production links and the local run (`cd dashboard && npm run dev`, then `localhost:3000/racketconnect/dashboard/usage`)
- `make check-pages`   verified pages that changed or vanished since the last look (no model); recheck only those

## Rules
- NEVER read, print or commit `.env` (credentials; a hook blocks it). `.env.example` shows the keys.
- Never put the owner's email or any personal contact in request headers, query strings or forms sent to outside services (geocoders, APIs, scrapers). Identify requests with the project contact only: `User-Agent: racketconnect/0.1 (+https://github.com/abov/racketconnect)`.
- Never hand-edit `transform/seeds/all_racquet.csv`: the Google Sheet is the source, `make sync-sports` overwrites it. Run `make sync-sports` at every project sync (twice a month, `docs/monthly_refresh.md` step 2) and carry renames/new sports through seeds, scripts and the app.
- Data edits go in seeds, then `make build`. Rows that assert a fact keep `evidence` + `verified_on`; the seed list and per-seed keys (`manual_venues`, `venue_actions`, `watch_events` (https only), `place_sport_overrides`, `sport_aliases`, `closed_places`, `venue_court_counts`, `venue_setting`, `venue_surface`, ...) are in `docs/working_practices.md`.
- DuckDB only (ADR 0018): keep the existing `adapter.dispatch` macros, don't add engine-specific SQL without need.
- Courts not open yet: when the venue's own or an official page says courts are coming, still pin it: `manual_venues/manual_venues_<region>.csv` + a `venue_opening_status.csv` row (hollow pin, "Opening soon"; press/directory-only = "Reported: opening soon" + `venue_leads.csv`). At an existing venue: keep the pin, put "Planned: N <sport> courts, source, date" in its `rules`. Delete the row/note when it opens (`assert_opening_status_fresh` flags rows over 90 days old).
- Honesty over polish: label inferred data as inferred, never present guesses as confirmed. RacketConnect links out; it takes no bookings or payments.
- One rule for every region (owner 2026-11-12, ADR 0034): automatic pins show labelled inferred, including unnamed home-like ones (no inferred street); hide nothing by region or home-likeness without the owner's explicit ruling.
- Online sources only (owner 2026-12-17): never require a phone call, email or visit to confirm a fact, and don't write "call/email to confirm" as a next step. If no public page states it, the row stays unconfirmed or a lead (say so) until one appears; recheck online.
- NEVER use the owner's logins (Playtomic, PlayByPoint, Padel Up, etc.) or read logged-in pages; use public pages and what the owner reports (ADR 0007).
- Don't use Google Places data (terms forbid storing it); Overture + OSM only (ADR 0005). The Google place-ID layer (`stg_google_place_ids.sql`, `ingestion/google_place_ids.py`) stays dormant (owner 2026-10-22): don't delete it, don't run it.
- No partnership or data-license emails (Pickleheads, USA Pickleball/Places2Play, other court apps) until the owner is ready to socialize or monetize (2026-10-16); their data is off limits. Sources are public pages and community reports.
- Operator is not venue (owner 2026-10-17): name a pin after the place where the courts are; put the operator (e.g. Taktika) in `rules` and its booking links in `venue_actions.csv`; never credit an operator at a place that does not list it. Where brand = place (Padel Up, Bay Padel), the brand location is the venue (`docs/padel_scan.md`).
- Merging (owner 2026-11-16, every PR): the session itself merges once `dbt-build` is green; no "Ship it?" question. Plain squash, never bypass failing checks; `enforce_admins` is on for `main` (owner 2026-12-04), so no `--admin`, and never switch branch protection off unless the owner asks. Afterwards confirm MERGED, the Pages deploy (if `app/**` or the workflow changed) and the live site. Steps: `ship-pr` skill.

## Working practices (full text and reasons: `docs/working_practices.md`)
- Build: `.venv/Scripts/dbt build --project-dir transform --profiles-dir transform`. New worktree: `python ingestion/fresh_db.py` (~1 min), never copy a DB. Seed column changes need `--full-refresh`.
- Before a task: `git fetch`, rebase the working branch onto `origin/main` (or branch fresh from it) before the first edit, `git log origin/main --since=1.day --oneline`, `gh pr list` (don't redo landed work).
- Before EVERY push: fetch, rebase onto `origin/main`, run build + `check_export_fresh` + `check_docs_hub` (docs-only diff, `*.md` in `docs/` or root: just the hub check; CI and pre-push skip the rest), fix, then push. Once per clone: `python ingestion/setup_git.py`. `venues.json` conflict: take main's copy, rebuild, `make app-data`, commit (`docs/merge_conflicts.md`).
- One PR per theme, not per region or follow-up (#1232/#1235/#1239; #1244/#1246).
- After extract / OSM refresh: reverse-geocode and parents scripts, `make eval-match` (`docs/working_practices.md`). Home-like pins never get an inferred street.
- New region = full CA parity: `docs/new_region_checklist.md`, done only when `python ci/region_parity.py --region XX --strict` passes. No new-state sessions now (owner 2026-11-13); existing-state passes are fine.
- Priorities, dated detail, parked items: `docs/status.md` (edit only when priorities change). Hand-off is the PR description and `git log`; only automated routines write `docs/sessions/` notes. Never add lines to a shared log.
- Resorts and hotels with courts (all states, ADR 0028): case by case; add what non-guests can book with access stated, flag guests/members-only; Hawaii resorts: ask the owner first.
- Closed, don't redo: City of Sparks, the Google place-ID layer, NAIP aerial pilot, partnership emails. Basque Pelota only from public online sources.
- Project hub: `docs/README.md` lists every doc, page and tool. Add, rename or remove a doc there in the same task, then `make hub` (`ci/check_docs_hub.py`). Tool changes also update the tool dictionary row (`docs/tools_and_strategies.md`).
- Layout: `ingestion/` (outside requests use `ingestion/useragent.py`), `transform/` (dbt), `app/` (static map), `chatbot/`, `ci/` (checks; `ci/fixtures` = sample data).

## Keeping usage low (hooks block bulky reads, ask before images/screenshots, warn on long sessions: `docs/token_efficiency.md`)
- No browser screenshots and no image reads unless I ask; read pages as text (`get_page_text` / `read_page`). Read `app/index.html` only by line range. Prefer `WebFetch` with a specific question over dumping pages.
- Cheapest path that does the job, said in one line: Grep/Read/Edit directly; no subagents, deep-research or extended web search unless asked; narrowest check first, full build once at the end (required before a PR, after raw loads and seed column changes); batch tool calls; stop when done. Lighter model for simple edits.
- Never start `make extract`/`make load`, or loops/scheduled tasks, without asking. If a task looks expensive (many pages, big refactor), propose the scoped version first.
- One task per session (research passes: one region or sport in one region). At ~250k context (a hook warns) finish the step and put the hand-off in the PR description; cloud sessions then start their successor session themselves; local ones write `.claude/handoff.md`, which the next session (after `/clear`) loads itself.
- Short everywhere (owner 2026-10-22): replies lead with the result, at most ~5 bullets; recaps 1-2 sentences; PR descriptions 2-4 bullets; commits one line plus at most two. No tables unless asked.
