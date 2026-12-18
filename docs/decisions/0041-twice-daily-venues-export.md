# ADR 0041: A scheduled export commits `venues.json` (twice a day); seed PRs do not

Status: accepted (owner, in chat, 2026-12-09), built in a changed form and in force since 2026-12-02 (drafted 2026-11-18 as "one daily export", PR #853; revised 2026-12-09 to match what runs). Earlier owner approvals: the workflow (2026-12-02, per-push export) and the twice-a-day schedule (2026-12-08, PR #1310). Operating detail: `docs/export_workflow.md`.


- `app/data/venues.json` (5.8 MB, one venue per line) is generated and committed. About 65% of PRs since 2026-11-13 touched it, and it is the file PRs collide on. The merge driver (PR #753) cut PRs needing a merge/rebase/regenerate commit from 42% to about 17% (measured 2026-11-18, PRs after #767), so what is left is the export loop itself: rebuild, re-export, `check_export_fresh`, push again.
- Not generating it at deploy time: CI and Pages only have `ci/fixtures`; the real raw CSVs (1.3 GB) live in the main checkout and, for cloud routines, in the private repo `abov/courtconnect-data`, refreshed by hand. A deploy-time export would need a read token for that repo, and would put the 2026-11-15 failure (stale data repo, 8,300 pins lost) on the live site with no PR gate. `venues.json` is also read by many checks (`check_export_fresh`, `check_venue_drop`, `check_refresh_diff`, `build_changes`, `region_parity`, `check_issues`, `issue_to_pr`, the chatbot tests, `make app`).

## Decision (as built; the original proposal differed where marked)
1. **Seed, model and docs PRs do not commit `venues.json`** (in force: CLAUDE.md `make app-data` bullet, `ship-pr` skill step 4). They run `dbt build` and stop. The export PR also commits `changes.json`; `places.json` and `build_stats.json` were not checked here.
2. **A scheduled GitHub Actions workflow, not a routine** (`.github/workflows/export-venues.yml`): cron `41 1,13 * * *` UTC, plus by hand (always exports). Proposed: one daily PR before the 11:17 UTC Pages rebuild; that cron in `pages.yml` is only the dashboard's daily rebuild and the export is not timed to it. A ~1 min `check` job stops unless seeds, models, macros or `export_app_data.py` changed since the last export, or the `raw-data` release is newer. The export reads this repo's `raw-data` release with the built-in token (proposed: the private repo `abov/courtconnect-data`), runs `dbt build`, `ci/check_venue_drop.py`, `check_export_fresh.py`, `build_changes.py --check`, opens one PR (closing older open export PRs), starts `ci` by hand, and squash-merges only when `dbt-build` is green (not `--auto`; #1307). A failed guard opens nothing. Pages deploys because the PR touches `app/**`. It also dual-writes the pair to the `export` release (`docs/export_workflow.md`).
3. **Exceptions (a PR may still export), as CLAUDE.md lists them:** a new region, a new sport, a new watch event, social series, experience or `sport_also_played` row, a monthly refresh, or any change the owner wants live the same day. The first and last two were in the proposal; the watch/social/experience/also-played cases became exceptions because of decision 4. The merge driver stays.
4. **The freshness check did NOT move as proposed.** `ci/check_export_fresh.py` still runs in `ci.yml`, the pre-push hook and the export workflow on every PR except docs-only diffs (`ci/docs_only.py`); it is not skipped when `venues.json` is absent from the diff, and `pages.yml` has no such step. That is what turns a watch/social/experience/also-played seed row into an exception. The "promise never reaches the export" backstop is `live-events-watch.yml` (every 12 h, `ci/check_live_events.py`).
5. **Checks that read `venues.json`** (`region_parity`, `check_issues`, `issue_to_pr`) see data up to 12 hours old (proposed: 24). `region_parity --strict` for a new region runs on the PR that exports it (decision 3).

## Consequences
- Saves one rebuild, rebase and push loop per PR (the cost found in `docs/ops_metrics.md`) and most `venues.json` merge conflicts.
- The live map lags a seed merge by up to 12 hours (a pin, a link-out, a closure); a PR whose point is "show it today" uses the exception in 3.
- One more scheduled workflow to keep healthy (Actions minutes: ~1 min for a skipped run; `docs/cloudflare_move.md`). It depends on the `raw-data` release being current (`make push-data` after every extract), guarded by `check_venue_drop`.
- Honesty is unaffected: nothing is shown that the seeds do not say, it just appears with the next export.

## Still open from the proposal
- Routine prompt in `docs/cloud_routines.md`: not needed (workflow instead).
- Skipping `check_export_fresh` when `venues.json` is not in the diff, and the `pages.yml` step: not done; decide whether to do them or drop them from this ADR.
- Re-measure with `make ops-metrics` and revert if the lag costs more than the loop did: no result recorded.
- ADR 0043 and 0044 used to cite "ADR 0041 size rules/budget"; this ADR never had one, and no written size limit exists. Fixed 2026-12-09: they now point at the `map.json`/`details.json` description in `docs/architecture.md`.
