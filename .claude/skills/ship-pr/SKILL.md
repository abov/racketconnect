---
name: ship-pr
description: Take finished RacketConnect work from a branch to a merged, deployed change. Use when the user says "open a PR", "ship it", "merge", or the work is done and needs a PR. Covers pre-flight checks, full build, export, PR, squash merge once dbt-build is green (no confirmation question), Pages deploy and live-site check.
---

# Ship a PR (RacketConnect)

Rules (CLAUDE.md "Merging", owner 2026-11-16): merge once `dbt-build` is green; never ask "Ship it?"; never bypass failing checks. Keep summaries short (PR body 2-4 bullets, commit one line plus at most two).

## 1. Pre-flight (before opening)
1. `git fetch`; `git log origin/main --since=1.day --oneline`; `gh pr list` (cloud: `gh api "repos/abov/racketconnect/pulls?state=open"`). If another PR or commit already did this work, stop and say so. Run `python ci/check_theme_runs.py --title "<your PR title>"`: if it lists an open PR of the same theme, push your commits to that branch instead of opening a new PR; if it lists same-day merged ones, batch the rest of the theme into this one PR.
2. Sync with main (rebase or merge). If `app/data/venues.json` conflicts, never hand-resolve: take main's copy, run `dbt build --full-refresh`, `make app-data`, commit.
3. Pick the narrowest check that proves the change, then ONE full build before the PR:
   `.venv/Scripts/dbt build --project-dir transform --profiles-dir transform` (add `--full-refresh` if a seed gained a column). A new worktree with no `racketconnect.duckdb` needs `python ingestion/fresh_db.py` first.
4. Export (CLAUDE.md `make app-data`): seed and model PRs skip it; `export-venues.yml` runs twice a day and opens an export PR that merges itself once `dbt-build` is green, so the map can be up to 12 h late (`docs/export_workflow.md`). `venue_hours`/`venue_days` rows verified in the last 2 days are export-pending (the check prints them and passes): don't commit the export for them. Commit `app/data/venues.json` (`make app-data`; no make in Git Bash: `python ingestion/export_app_data.py`) for a new region/sport, a new watch event, social series, racket vacation or `sport_also_played` row, or when it must be live today. Always run `python ci/check_export_fresh.py`.
5. Doc added/renamed/removed or a live page/tool link changed: update `docs/README.md` (`python ci/check_docs_hub.py`). Tool/library/service/source added or removed: update the Tool Dictionary row and `docs/tools_and_strategies.md`.
6. Sport names touched: `python ci/check_sport_names.py`. New region: `python ci/region_parity.py --region XX --strict`.
7. Never commit `.env`, `racketconnect.duckdb`, `transform/target`, `transform/logs`.

## 2. Open the PR
- One-line commit(s); PR body 2-4 bullets: what changed, what is not verified, what is next. Hand-off lives in the PR; do not add a session note or edit a shared log.
- Create: `gh pr create`. In a cloud session `gh pr ...` fails (GraphQL is blocked): `gh api -X POST repos/abov/racketconnect/pulls -f title=... -f head=<branch> -f base=main -f body=...`.
- If the `mcp__ccd_pr__*` tools exist (desktop app only): call `mcp__ccd_pr__get_status`; if it does not report the PR, `mcp__ccd_pr__bind_pr`. Read CI there and offer Auto-fix. In a cloud session use `subscribe_pr_activity` instead; CI results arrive as events.
- Do NOT poll CI yourself (no cron, loop, ScheduleWakeup, Monitor or `gh` polling). Where you must read it once: `gh api repos/abov/racketconnect/commits/<head-sha>/check-runs --jq '.check_runs[]|"\(.name) \(.status) \(.conclusion)"'`.

## 3. Merge (as soon as dbt-build is green)
0. Batch deploys (owner 2026-12-10, GitHub's hourly API limit): only `app/**`, `dashboard/**` and `pages.yml` merges deploy; docs/seed/ci-only merges do not. If this PR touches those paths, list the open PRs that do too (`gh api "repos/abov/racketconnect/pulls?state=open"` + each one's files) and check the last deploy (`pages.yml` runs). If another app PR is green or nearly done, merge them back to back so one deploy (a newer run cancels the older) ships both; if the last deploy ran under 30 minutes ago and nothing is urgent, wait for it. Never hold a PR the owner wants live today.
1. Sync with main again right before merging (rebase/merge; on a `venues.json` conflict take main's copy and re-export).
2. `gh pr merge <n> --squash`. No `--admin`: `enforce_admins` is on for `main` (owner 2026-12-04); never switch branch protection off unless the owner asks. Cloud session: `gh api -X PUT repos/abov/racketconnect/pulls/<n>/merge -f merge_method=squash`. If GitHub refuses the merge, leave the PR open and say why.
3. Confirm the PR state is MERGED (`gh pr view <n> --json state`; cloud: `gh api repos/abov/racketconnect/pulls/<n> --jq .merged`). Do not call it shipped before that.
4. If the merge touched `app/**` or `pages.yml`: `gh run list --workflow pages.yml --limit 3` (cloud: `gh api repos/abov/racketconnect/actions/workflows/pages.yml/runs?per_page=3`); a newer run cancels an older one, so check the latest. Run `gh workflow run pages.yml` only if no run started.
5. Check the live site as text (no screenshots): <https://abov.github.io/racketconnect/>, with `get_page_text`/WebFetch for the changed thing.
6. Report in 1-2 lines: merged, deploy status, what you checked live.
