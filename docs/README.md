# RacketConnect project hub

One free map of every racket sport, from park courts to private clubs. Pick the door that fits you.

**To update:** this page stays short on purpose. Add or rename a doc, fix its one line under All docs and tools, then run `make hub`; CI fails if a doc is unlisted, a link is broken or the web page is stale.

## 1. Use it

For players. Nothing to install, no sign-in.

- [Open the live map](https://abov.github.io/racketconnect/): find a court, an event to watch or a group to play with. Its Ask box answers plain-English questions about places and the data (counts, rankings, how sure the names are).
- Something wrong or missing? Use "Fix or add your listing" in the map's About card, or see [how to contribute](../CONTRIBUTING.md).

## 2. See how it's built

For reviewers and hiring managers: the whole story in about five minutes.

1. [How it's built](https://abov.github.io/racketconnect/how-its-built.html): the pipeline, its checks and live numbers.
2. [Architecture](architecture.md): the layers and how data flows, in one diagram.
3. [Data quality dashboard](https://abov.github.io/racketconnect/dashboard/quality): freshness, coverage and service levels, live.
4. [Decision records](decisions): one short record per design decision.

## 3. Run it

For whoever maintains the project.

- [All docs and tools](#all-docs-and-tools), below: every runbook, monitor, plan and research note.
- [Project README](../README.md): quick start. Editing the data: [data guide](data_guide.md). Then the [twice-monthly refresh](monthly_refresh.md).
- [Roadmap](roadmap.md): every open plan, ADR and dated item in one place, what is due and what is waiting on the owner.
- [Status](status.md): ranked priorities and dated detail.

## All docs and tools

Every doc, runbook, monitor and tool, grouped by purpose, with a search box. Docs open on GitHub; each question has one home here, other pages link instead of repeating it.

### Live pages

[Map](https://abov.github.io/racketconnect/), ["Find my court" questions](https://abov.github.io/racketconnect/start.html) (first visit, ADR 0045, 0058), [project hub](https://abov.github.io/racketconnect/hub.html), [how it's built](https://abov.github.io/racketconnect/how-its-built.html), [privacy](https://abov.github.io/racketconnect/privacy.html) (ADR 0063), [run history](https://abov.github.io/racketconnect/run-history.html), [database docs and lineage](https://abov.github.io/racketconnect/dbt-docs/#!/overview) (dbt docs, built from sample data), and for builders and AI tools the [data dictionary](../app/data-dictionary.md) and [`llms.txt`](../app/llms.txt).

### Understand it
- [Source repository](https://github.com/abov/racketconnect) and [`../README.md`](../README.md): what it is, quick start, how to edit the data. Reports and PRs: [`../CONTRIBUTING.md`](../CONTRIBUTING.md).
- [Decision records](decisions) (ADRs, architecture decision records 0001-0071: one short file per design choice).
- [Start pages mockup](https://github.com/abov/racketconnect/blob/main/docs/mockups/start-v2.html) (clickable, not deployed; for owner review of ADR 0051, superseded by 0058).
- [`architecture.md`](architecture.md) (with `architecture.svg`): layers and flow.
- [`tools_and_strategies.md`](tools_and_strategies.md): tools, sources, governance, ML, CI. The tool dictionary (every tool, lifecycle, license) is a private [Google Sheet](https://docs.google.com/spreadsheets/d/1RWONK-tLDJh5lRNyAISlNMEY4UH9ZHWGSW2ytlo5k1c/edit?gid=0#gid=0) (owner); update its row and this file's in the same task whenever a tool, library, service or data source is added or removed. Date picker (`app/date-pick.js`, ADR 0047): see its row.
- [`data_guide.md`](data_guide.md): sources, seeds and how to edit them.
- [`provenance_audit.csv`](provenance_audit.csv): per fact seed, how much of its provenance is dated, URL-backed or labelled (`ci/provenance_audit.py`, ADR 0065).
- `reader_triage.csv`: each reader candidate vs the seeds (agree / conflict / new), written by `ingestion/apply_reader_candidates.py` (ADR 0064).
- `page_watch_candidates.csv`: facts the rules reader found on changed venue pages, written by the page watch (inferred; ADR 0064).
- [`source_registry.csv`](source_registry.csv): generated inventory of every outside site the seeds cite (`make sources`, ADR 0064).
- [`global_scale_plan.md`](global_scale_plan.md): plan for worldwide growth and many more sources (ADR 0064-0068 drafts).
- [`scale.md`](scale.md): what the extracts read of Overture, and how build time grows with data.
- [`running_costs.md`](running_costs.md): hosting, data, CI and the capped AI agents.

### Data quality and monitoring
- Live: the [data quality dashboard](https://abov.github.io/racketconnect/dashboard/quality), the [usage dashboard](https://abov.github.io/racketconnect/dashboard/usage) (GoatCounter counts: link-out rate, who gets clicks, where people find nothing) and [run history](https://abov.github.io/racketconnect/run-history.html). How the project runs (blocked PRs, failing workflows, backlog, PR flow): the [operations dashboard](https://abov.github.io/racketconnect/dashboard/ops). Site up? UptimeRobot monitors (owner email alerts), [`decisions/0037-uptime-monitoring.md`](decisions/0037-uptime-monitoring.md).
- [`data_quality.md`](data_quality.md): scorecard and SLAs. [`coverage_snapshot.md`](coverage_snapshot.md): generated by `make report`.
- [`setting_buckets_trend.csv`](setting_buckets_trend.csv): indoor / outdoor / unknown venue buckets per region, one line per region per day (`make quality` or `make setting-trend`); the dashboard reads it; swing warnings are printed, not gated.
- [`data_observability.md`](data_observability.md): Elementary pipeline health. [`ops_metrics.md`](ops_metrics.md): delivery and workflow metrics. [`agent_activity.md`](agent_activity.md): live agent activity page.
- [`gold_set_plan.md`](gold_set_plan.md): the Overture/OSM match gold set. [`osm_fix_list.md`](osm_fix_list.md), [`contribute_to_osm.md`](contribute_to_osm.md): fixing OpenStreetMap.
- Usage: the [usage dashboard](https://abov.github.io/racketconnect/dashboard/usage) (public aggregates), [GoatCounter](https://courts.goatcounter.com/) (owner login), [`goat_analysis.md`](goat_analysis.md).

### Run it (runbooks)
- [`monthly_refresh.md`](monthly_refresh.md): the twice-monthly refresh.
- [`merge_conflicts.md`](merge_conflicts.md): how the repo avoids PR merge conflicts (venues.json layout and merge driver, union merges, rerere).
- [`working_practices.md`](working_practices.md), [`commands.md`](commands.md), [`token_efficiency.md`](token_efficiency.md): build and ship practices, every `make` target, and the hooks that keep sessions cheap (moved out of `CLAUDE.md`).
- [`export_workflow.md`](export_workflow.md): the `export-venues` workflow that rebuilds `venues.json` from the full raw data twice a day when data changed, so no local build is needed. Also publishes the pair to the `export` release (`make fetch-export`, `ingestion/fetch_export.py`).
- [`redirect_stub/`](redirect_stub/README.md): redirect stub for the old Pages path, kept forever (rename steps: ADR 0052).
- [`cloudflare_move.md`](cloudflare_move.md): parked backup (2026-12-08): how to move the site to Cloudflare Pages again if the repo ever goes private; GitHub Pages is the live site.
- [`cloud_routines.md`](cloud_routines.md): the scheduled cloud routines and their ids (run at <https://claude.ai/code/routines>, owner login), and the no-model Actions that shadow or replace their scripted parts (the refresh-checks Action runs next to Part 5 for the 2026-12-15 cycle).
- [`tournament_run_parts.md`](tournament_run_parts.md) (the eight parts), [`tournament_refresh.md`](tournament_refresh.md) (tournament steps), [`tournament_sources.md`](tournament_sources.md) (source list and the table tennis/badminton pass), [`event_group_search.md`](event_group_search.md) (events, leagues, groups per state).
- [`dependency_watch.md`](dependency_watch.md): what flags outdated dependencies (Dependabot, the weekly `ci/check_outdated.py` issue for CDN pins and held-back majors).
- [`refresh_agent.md`](refresh_agent.md), [`merge_gate_threat_model.md`](merge_gate_threat_model.md): the agent and the retired merge gate (ADR 0019). The weekly audit digest and the Dependabot config are described in the threat model and [`SECURITY.md`](https://github.com/abov/racketconnect/blob/main/SECURITY.md) (reporting a vulnerability, scope, what is in place).
- [`new_region_checklist.md`](new_region_checklist.md), [`fork_guide.md`](fork_guide.md): new regions and forks.
- Session notes from the automated routines only: [`sessions/`](sessions).

### Plans, market notes and research scans
- Dated plans, market and competitor notes, beta feedback and one-off research passes live in the [docs folder](https://github.com/abov/racketconnect/tree/main/docs); [`status.md`](status.md) has what is current. The CSV and JSON files there are script outputs: do not hand-edit them.
- [`missing_sports_check.md`](missing_sports_check.md): sports not on the sheet (handball, fives, racquets and others), draft rows and a recommendation for the owner.

### ML and AI
- [`ml.md`](ml.md): strategy, plan and discovery in one file.
