# Commands

Most people need three: `make build` (build and test the data), `make app-data` (write the map's data file) and `make app` (serve the map at localhost:8765). The rest are for maintainers.

Moved out of `CLAUDE.md` on 2026-11-17 so every session does not load it (token efficiency). `CLAUDE.md` keeps the five commands used most. Run from Git Bash on Windows (no `make` there: run the script behind the target, see the `Makefile`).

- `make build`      dbt seeds + models + tests (the main check; run after any change to `transform/`)
- `make build-changed`   only what changed since the last good build, plus downstream (`ingestion/build_changed.py`; no `make` in Git Bash: run the script; `--full` or `--dry-run`). Use it for seed, model, macro and test edits. After loading raw data (new state, refresh) it cannot see the change: run `--full`. It skips Elementary's dashboard uploads (~25s; tests still run; `--elementary` keeps them). CI and the last check before a PR are the plain full `dbt build`.
- `make app-data`   export `app/data/venues.json` for the map (a seed-only PR need not commit it: `export-venues.yml` re-exports twice a day, `docs/export_workflow.md`; CI runs `ci/check_export_fresh.py`), then split it into `pins.json` + `map.json` + `details.json` (`ingestion/split_app_data.py`, not committed; the Pages deploy makes them too); it refuses to write when a region lost >20% of its venues vs the committed file (a missing raw file; `--allow-drop` if real); `make app` serves it at localhost:8765
- `make hub`   regenerate `app/hub.html` (the project hub: three doors, then every doc and tool) from `docs/README.md`; run after editing it, CI (`ci/check_docs_hub.py`) fails when it is stale
- `make extract` / `make load`   refresh raw data (extract takes ~15 min; don't run unless asked)
- `make extract` skips what is not due: a state whose OSM courts/parents file was extracted under 7 days ago (`extracted_at`; `--max-age-days N` on the scripts) and an Overture places/addresses file already at the newest release (addresses also re-run when a pin file is newer). `FORCE=1` (scripts: `--force`) re-extracts everything; `--resume`, `--region` and `--release` runs never skip.
- `make extract-osm AREA=texas` / `make extract-walls AREA=texas`   one state at a time; add `RESUME=1` to continue a dropped run from its per-tile checkpoint (`data/raw/*.progress.jsonl`). `make extract RESUME=1` resumes the whole loop.
- `make extract-court-buildings AREA=oregon`   untagged OSM pitches inside a mapped building (`ingestion/extract_osm_court_buildings.py`, per-tile checkpoints, `RESUME=1`); feeds the INFERRED indoor reason `in_building`. Not part of `make extract` yet: run one state first, then `make load` + build + `make app-data`.
- `make fetch-export`   download the published export (the `export` release) into `app/data/`; `TAG=export-YYYY-MM-DD-<sha7>` pins a dated copy (`ingestion/fetch_export.py`, `docs/export_workflow.md`); `make app` runs it when `venues.json` is missing
- `make push-data`   after extract + load: dry-run list of what differs from the `raw-data` release of this repo; `ARGS=--push` uploads the changes (`ingestion/push_data_bundle.py`; refuses files that shrank >10% unless `--force`)
- `make check-links` / `make check-websites`   verify link-outs / flag dead venue sites
- `make check-pages`   list verified pages that changed or vanished since the last look (conditional requests + text hash, no model); recheck only those
- `python ingestion/watch_event_pages.py --list`   the tournament source pages the weekly Action watches (`--snapshot FILE` runs it once; `docs/tools_and_strategies.md`)
- `make reconfirm`   re-read the own pages of hand-added venues confirmed 28+ days ago; re-dates only rows whose page still names the place and its sport, queues the rest in `data/raw/reconfirm_queue.csv` (`ARGS="--dry-run"`; run from a home connection, then build + `make app-data`). GitHub runs it monthly (`venue-recheck.yml`) and opens a PR
- `make setting-recheck`   re-read the own pages behind setting, surface and court rows (oldest 28+ days first, cap 50): re-dates a row only when its page still states the value; leads for pages that no longer say it (`ARGS="--dry-run"`; home connection, then build + `make app-data`)
- `make setting-trend`   append each region's indoor / outdoor / unknown buckets to `docs/setting_buckets_trend.csv` and print swing warnings (after `make build`; warnings only)
- `make sync-reports`   import owner-approved community-form reports as seed edits (needs `REPORTS_CSV_URL` in `.env`; `ARGS=--dry-run` previews)
- `make setting-reports`   count players' indoor/outdoor reports from the popup (GitHub `setting-report` issues, needs `gh`, plus approved form rows from `REPORTS_CSV_URL` when set): prints rows to propose, waiting and conflicting ones; `ARGS=--write` appends agreed rows to `venue_setting_reports.csv`, then build + `make app-data` + PR; runbook step 2b
- `make issues`     read-only check of open GitHub issues (missing info, already in seeds, duplicates, waiting); runbook step 2b
- `make feedback`   sync every GitHub issue (open and closed) into `docs/feedback_log.csv`, list what is open/handled and any comment after close; log non-issue feedback with `ARGS="--add --channel message --reporter <tag> --summary ..."` (no emails/phones; commit the CSV)
- `make usage`      export GoatCounter counts and print the usage metrics + sport demand vs coverage (needs `GOATCOUNTER_API_TOKEN` in `.env`; `docs/goat_analysis.md`)
- `make interest-refresh`   re-read Google Trends in a local browser window, rewrite the search-interest seed (no model)
- `make interest`   Google Trends search interest vs venues per metro (planning signal, `docs/search_interest_plan.md`)
- `make ask-feedback`   after `make usage`: load the ask-box questions visitors chose to send (unanswered ones) into the local warehouse (`mart_ask_feedback`; never commit the text; `docs/goat_analysis.md`)
- `make report`     regenerate `docs/coverage_snapshot.md`
- `make ops-metrics`   merged PRs/day, conflict-commit signal, CI/Pages/dbt durations, Claude token use (`docs/ops_metrics.md`; needs `gh`)
- `make observability`   Elementary data-observability report from the local warehouse (`docs/data_observability.md`; `make build` records the history and installs the package)
