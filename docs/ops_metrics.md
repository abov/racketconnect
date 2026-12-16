# Delivery and workflow metrics (`make ops-metrics`, added 2026-11-14)

Answers "what is slowing the project down?" with data the other monitors do not hold. Read-only: it prints a report and writes nothing, so there is no generated file to go stale. Needs `gh` logged in for the first two sections. Elementary ([`data_observability.md`](data_observability.md)) covers data health; this covers delivery and cost.

**On the web:** the same questions, read from GitHub on every Pages build, are on the [operations dashboard](https://abov.github.io/racketconnect/dashboard/ops) (`dashboard/pages/ops.md`, `ingestion/export_ops_data.py`): blocked PRs and failing or stale workflows first, then flow and backlog. This script stays the deeper local report (dbt node timings, Claude token use).

**Service levels** (ops dashboard, top section): PR merge time (>= 90% of merged PRs within 4 h of opening) and main branch green (>= 95% of completed, non-cancelled runs on main do not fail). Targets are proposals until the owner confirms; they are the `SLA_*` constants in `ingestion/export_ops_data.py`.

```bash
python ingestion/ops_metrics.py                         # last 14 days, all sections (about 5 min: one gh call per merged PR, plus session logs)
python ingestion/ops_metrics.py --days 7 --only runs    # sections: prs, runs, build, tokens
```

## What each section answers
- **prs**: merged PRs per day, how many carried a merge-of-main, rebase, conflict or "regenerate `venues.json`" commit, how many touched `venues.json`, median minutes open.
- **runs**: per workflow (ci, pages, PR unstick): runs, failures, cancellations, median/p90/max minutes, failed runs per day, and the slowest steps of the latest successful ci and pages runs.
- **build**: slowest dbt nodes of the last local invocation (`transform/target/run_results.json`).
- **tokens**: per day and per session, from this machine's Claude Code logs: fresh input, cache re-reads, output, peak context per session, and which tools return the most text into context.

## First reading (2026-11-07 to 2026-11-14)
- **Conflicts:** 42 of 100 merged PRs needed a merge, rebase or regenerate commit; most of those also touched `venues.json`, the one generated file every PR collides on.
- **CI is not the bottleneck:** ci median 1.3 min, pages 2.7 min, 11 failures in 214 ci runs. The `venues.json` rebuild-after-rebase loop costs more than any workflow.
- **Local dbt:** a full build is about 2 min; `stg_osm_courts`, `int_venue_sport_nearby_15mi` and Elementary's on-run-end hook are the slowest nodes.
- **Tokens:** cache re-reads dominate (hundreds of millions per day); the heaviest sessions peaked at 200-330k context, past the fresh-session point in `CLAUDE.md`.

## Baseline 2026-12-04, before the export-release and path-aware-CI changes
Computed with `gh api` REST (the script's `gh pr list` / `gh run list` are GraphQL, blocked in cloud sessions). PRs: merged 2026-11-20 to 2026-12-04; ci runs: the latest 500 (2026-11-26 to 2026-12-04, the API cap).
- **Throughput:** 206 merged PRs, 14.7 per day; median 2.6 min open (bot 3.3, other 2.5).
- **Collisions:** 63 of 206 (31%) touched `venues.json`; 16 (8%) were bot "Export venues.json" PRs, so 47 of the 190 other PRs (25%) carried the generated file.
- **ci:** 475 finished runs, 35 failed, 24 cancelled; median 1.5 min, p90 2.1 min (PR runs median 1.5, p90 1.8; main pushes median 1.6, p90 2.4). A typical PR run is 78 s: dbt build 33 s, `pip install` 16 s, setup/checkout 14 s, the 40 Python/node checks and tests about 15 s together.

## After path-aware CI (2026-12-04)
- `ci.yml` skips the build, tests and export checks when a PR only touches `docs/**/*.md` or root `*.md` (`ci/docs_only.py`); the `dbt-build` check still reports. Rerun the same `gh api` figures in a week and compare with the baseline above.

## Reading 2026-12-15 (merged 2026-12-01 to 2026-12-15, `gh api` REST)
- **Throughput:** 350 merged PRs, 25 per day (up from 14.7); 32 bot (28 export, 4 Dependabot); median 2.1 min open.
- **Collisions:** 48 of 318 non-bot PRs (15%, was 25%) carried `venues.json`; 41 (13%, was 42% in November) had a merge, rebase or regenerate commit. Most of the 48 were `social_events`, `venue_hours`/`venue_days` and `watch_events` rows that `ci/check_export_fresh.py` made them export.
- **Churn:** 92 of 318 non-bot PRs (29%) were the 2nd or later PR of a same-title-prefix run within 24 h (19 "ADR N", 9 "Routines: skip <state>", 7 "Minnesota stage N", 8 "Filters").
- **Changes:** `venue_hours`/`venue_days`/`watch_events`/`social_events` rows verified in the last 2 days are export-pending in `check_export_fresh.py` (`--strict` in `export-venues.yml`); `ci/check_theme_runs.py` warns in pre-push and `ship-pr` about open or same-day PRs of the same theme. Re-read both shares after 2026-12-29.

## Limits
- GitHub does not record conflicts. The signal is inferred from commit messages (`CONFLICT_RE` in the script) and can over- or under-count.
- Token counts come from local session logs on the machine that ran the sessions; cloud routines and other machines are not included. Cost in dollars is not computed.
- The PR list is capped at 100 and the Actions list at 500 runs.
