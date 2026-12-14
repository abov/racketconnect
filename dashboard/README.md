# Dashboard prototype (Evidence.dev)

Optional: you do not need this to use the map or edit its data. It is the live data scorecard, published at <https://abov.github.io/racketconnect/dashboard/quality> (landing page for all dashboards at `/dashboard/`).

A one-page BI-as-code scorecard: service-level numbers, venue and name-quality trends, ask-box use, accuracy against popularity, search interest against coverage, ML scores and sport coverage. Markdown plus SQL, built to a static site. **Published at <https://abov.github.io/racketconnect/dashboard/quality> by `pages.yml` (added 2026-11-04): the Pages deploy exports the CSVs from committed files, runs `npm ci --ignore-scripts`, `npm run sources` and `npm run build`, and copies `build/` to `app/dashboard/`. It is not part of the CI check workflow.**

## Pages and where to find them
| Page | Production (GitHub Pages, from main) | Local |
|---|---|---|
| Landing page (links to the three below) | <https://abov.github.io/racketconnect/dashboard/> | <http://localhost:3000/racketconnect/dashboard/> |
| Data quality scorecard | <https://abov.github.io/racketconnect/dashboard/quality> | <http://localhost:3000/racketconnect/dashboard/quality> |
| Operations (PRs, workflows, backlog, flow) | <https://abov.github.io/racketconnect/dashboard/ops> | <http://localhost:3000/racketconnect/dashboard/ops> |
| Usage (GoatCounter counts) | <https://abov.github.io/racketconnect/dashboard/usage> | <http://localhost:3000/racketconnect/dashboard/usage> |

The local address is `npm run dev`'s (port 3000 unless the terminal says otherwise; `npm run build` + a static server uses whatever port you pick). The source is the same files in all three places; only the numbers' freshness differs. Each page shows a stamp under its title: **production** (built by `pages.yml` on main: every relevant push and daily at 11:17 UTC), **testing** (the same workflow run by hand from another branch) or **local** (your machine), with build time, commit and the last day of usage counts. `ingestion/export_dashboard_data.py` writes the stamp (`build_info.csv`); set `DASHBOARD_ENV=testing` to force a label. Pull requests are not built to a preview address: check a branch locally.

The operations page (`pages/ops.md`) is for running the project: service levels (PR merge time: at least 90% of PRs merged within 4 h; main branch green: at least 95% of completed non-cancelled runs on main do not fail, at least 5 runs per workflow for a verdict; proposed defaults 2026-12-11, set as `SLA_*` constants at the top of `ingestion/export_ops_data.py` and carried to the page in `ops_meta.csv`), blocked PRs, failing or stale workflows, open issues by age, PR flow (merges per day, minutes open, share touching `venues.json` or carrying merge/rebase commits) and per-workflow duration and failure rate. `ingestion/export_ops_data.py` reads GitHub's REST API through `gh api` (`make dashboard-data` runs it; locally `gh` must be logged in, in Pages it uses the workflow token with read access to pull requests, actions and checks) and writes `ops_*.csv`. Numbers, ages, labels, branch prefixes and check names only: no titles, bodies or people. It is as fresh as the last Pages build (every push touching the dashboard, plus daily 11:17 UTC), so "now" means build time; if GitHub cannot be read the page says so and shows empty tables. Empty tables are written as one sentinel row (Evidence cannot read a header-only CSV) that the page's queries filter out. Limits: last 30 days of PRs (900 max), the latest 500 workflow runs for the daily charts, each workflow's own last 30 runs for health; conflicts are inferred from commit headlines, as in `docs/ops_metrics.md`. Token cost and live session activity stay local (`make ops-metrics`, `make agent-activity`).

The usage page (`pages/usage.md`) reads the same `events.csv` and `views.csv` as the scorecard's views and ask-box sections, from `docs/usage_events.csv` and `docs/usage_daily.csv`; see `docs/goat_analysis.md` for the events. It never shows the sent ask-box question text (that stays in the local warehouse).

## Run it
```bash
make quality && make stats && make app-data    # the numbers it reads (the Pages deploy re-runs build_stats.py --keep-gold itself, so counts follow the repo)
make dashboard-data                            # copies aggregates to dashboard/sources/courtconnect/*.csv (git-ignored)
cd dashboard
npm install            # once; Node 18+ (built and tested on Node 26.13, npm 11.20)
npm run sources        # load the CSVs
npm run build          # static site in dashboard/build
python -m http.server 8766 --bind 127.0.0.1 --directory build   # this computer only; open http://localhost:8766
```
`npm run dev` gives live reload. Keep the dev server on localhost only (see "Known risks").

`deployment.basePath` in `evidence.config.yaml` is `/racketconnect/dashboard`, so a local `npm run dev` / `preview` serves under that path too.

## Freshness
The page is static, so it is only as new as its last build. `pages.yml` rebuilds it on every relevant push to main and once a day (11:17 UTC); in CI the issue counts come live from the GitHub API (`gh issue list`), everything else from committed files. Site views are pulled live from GoatCounter in that build when the `GOATCOUNTER_API_TOKEN` repo secret is set; without it (or if GoatCounter fails) the committed `docs/usage_daily.csv` is used.

## What it reads
Only aggregates: `docs/usage_events.csv` (event counts by day, name and detail: ask box, sport picks, link-outs, venue opens by city; `ingestion/usage_daily.py` writes it with `usage_daily.csv`), `docs/ml_metrics.csv` (the review-queue ranker's score per run, written by `ingestion/rank_review_queue.py`), `docs/review_priority.csv` (queue size by model guess and sport), `docs/reader_pilot_results.csv` (page-reader outcomes), `docs/search_interest_vs_coverage.csv` (Google Trends interest per metro and sport next to venue counts and completeness; `make interest` writes it from the warehouse, commit it after a refresh), `docs/data_quality_trend.csv`, `docs/setting_buckets_trend.csv` (venues per region by indoor/outdoor bucket; `make quality` and `make setting-trend` write it), `docs/feedback_log.csv` (issue open/closed counts by day; no titles), `docs/usage_daily.csv` (GoatCounter page views and events per day; `make usage` refreshes it, commit it), `app/data/build_stats.json` and per-sport venue counts from `app/data/venues.json`. Per-sport and per-city completeness (real name, address, website, hand-checked shares) is computed from the map file, next to demand from the event counts. No venue rows, names, addresses or contacts; the warehouse is never opened. `ingestion/export_dashboard_data.py` writes the CSVs.

## Why the community edition, pinned
Evidence's open-source packages (MIT) are pinned to the versions of the last community template (2026-02-06: `@evidence-dev/evidence` 40.1.8). Evidence's newer "Evidence Studio" CLI needs an Evidence account and a hosted data connection, so it is not used here. The community template has been deprecated in favour of that product (2026-08-20), so treat this as a snapshot: the repository is active and MIT-licensed, but the project's long-term support for the community packages is not something this prototype relies on.

## Known risks (checked 2026-12-02)
- `npm audit` reports 22 findings (0 critical, 6 high) after the 2026-12-02 overrides (tinypool 2, vitest 4, nanoid 3.3.20 / 5.1.16, glob 14.0.6; was 28 with 2 critical). The rest sit in Evidence's build and dev tooling (Vite dev server, SvelteKit server code, Svelte SSR, esbuild dev server, zod config checks) plus echarts. None of these is in the generated static site except echarts, which only charts this project's own CSVs. They matter if the dev server is reachable from a network or fed untrusted input. They need Svelte 5 / Vite 6+ / zod 4 / echarts 6, so Dependabot's security updates for them keep failing until Evidence moves. A zod 4 override breaks the build (`z.function(...).args`). Do not run `npm audit fix --force` (it changes major versions and can break the build); upgrade deliberately when Evidence publishes a release.
- Retried 2026-11-30: `@evidence-dev/evidence` 40.1.8, `core-components` 5.4.2 and `csv` 1.0.16 are already the latest releases, so there is no upgrade. A `@sveltejs/kit` override fails the build (prerender 500) at 2.20.6 and 2.21.x as well as 2.70.4, because Evidence ships Svelte 4.2.19. 2.20.6 is the lowest release with any fix and the other advisories need 2.70.4 or later, so no override helps. Retry only when Evidence moves to Svelte 5.
- Four install scripts (`@sveltejs/kit`, `esbuild`, `svelte-preprocess`) were not auto-approved by npm 11; the build ran without them.
- In Pages the build runs only on GitHub's runner with `npm ci` and the lockfile; the dev server is never started there. Decide who upgrades the dependency tree when Evidence publishes a release.

## Limits of the page
The trend has one point per refresh, so the lines are short. Sport counts include sports inferred as also played on tennis courts (the map labels those inferred); the page says so.

## Looker Studio report (second BI view; merged from docs/looker_studio.md)


A free Google Looker Studio report over the same aggregates as this Evidence.dev dashboard. Two tools on one set of numbers shows the data is not tied to one vendor. Only counts and dates are used: no venue rows, addresses or contacts.

### Data source
A private Google Sheet, "RacketConnect dashboard data (aggregates only)", in the owner's Drive, with three tabs that match `make dashboard-data`:

| Tab | Source CSV | Use |
|---|---|---|
| `trend` | `dashboard/sources/courtconnect/trend.csv` | one row per refresh: venues, name %, SLAs, tests |
| `stats` | `stats.csv` | one row: latest build numbers |
| `sport_coverage` | `sport_coverage.csv` | venues per sport and coverage status |

Looker Studio cannot read a CSV from a URL, which is why the Sheet sits in between.

### Refresh (twice a month, after `make quality`, `make stats`, `make app-data`)
1. `make dashboard-data` (or `python ingestion/export_dashboard_data.py`).
2. In the Sheet, File > Import > Replace current sheet for each tab with its CSV. (Or ask Claude to write the three tabs.)
3. Looker Studio re-reads the Sheet by itself (it caches for a while; the report's refresh button forces it).

### Report layout
Page 1, "Scorecard": scorecard tiles for `venues`, `sports_with_venues`, `named_pct`, `sla_met / sla_total`, `tests_pass` (from `stats`); a time series of `venues` and `named_pct` by `date` (from `trend`); a table of the SLA columns.
Page 2, "Sport coverage": a bar chart of `venues` by `sport` (sort descending, top 25), a donut of sport count by `status`, and a filter control on `status`. Note on the page that sports inferred as also played on tennis courts are labelled inferred on the map.
Match the Evidence palette: blue `#1F5FA8`, gold `#F2B134`, teal `#0a7d6e`.

### Sharing
Share the report as "Anyone with the link can view", never the Sheet. Put the report link in the README only once the owner has published it. Do not embed the report in the map page: Looker Studio loads Google scripts and cookies, which the map's privacy stance (only GoatCounter for usage counts) avoids.
