"""Write the aggregate CSVs behind the operations dashboard page (dashboard/pages/ops.md): how the project is run, not what it holds.

    python ingestion/export_ops_data.py        (also run by `make dashboard-data` and the Pages build)

Reads GitHub's REST API through `gh api` (works in cloud sessions and in Actions with GH_TOKEN; GraphQL is not used). Writes to
dashboard/sources/courtconnect/ (git-ignored): ops_prs_daily, ops_open_prs, ops_open_issues, ops_runs_daily, ops_workflows, ops_meta.

Numbers, ages, labels, branch prefixes and check names only: no PR or issue titles, bodies, comments or people.
If `gh` is missing or not logged in, sentinel-row CSVs and an error line in ops_meta.csv are written and the exit code is 0,
so the dashboard build goes on without the page's data. An empty table is written as one sentinel row (see SENTINEL). Limits: the PR list is the last OPS_DAYS days (default 30, 900 PRs max);
the daily run table uses GitHub's latest 500 runs; per-workflow health uses each workflow's own last 30 runs.
"""
from __future__ import annotations

import csv
import json
import os
import re
import statistics
import subprocess
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard" / "sources" / "courtconnect"
REPO = os.environ.get("GITHUB_REPOSITORY", "abov/racketconnect")
DAYS = int(os.environ.get("OPS_DAYS", "30"))
DEFAULT_BRANCH = "main"
GENERATED = "app/data/venues.json"
# Same signal as ingestion/ops_metrics.py: GitHub does not record conflicts, so infer them from commit headlines.
CONFLICT_RE = re.compile(r"^merge (branch|remote|main|origin)|rebase|conflict|(regenerate|rebuild|re-?run)\W+(the\W+)?venues", re.I)
NOW = datetime.now(timezone.utc)
# Service-level targets shown on the ops page (ops_meta carries them, so the page and this file cannot disagree). Proposed defaults, 2026-12-11.
SLA_PR_MINUTES = 240      # a PR should merge within 4 h of opening ...
SLA_PR_SHARE = 0.90       # ... for at least 90% of merged PRs
SLA_GREEN = 0.95          # at least 95% of completed runs on main must not fail (cancelled runs excluded)
SLA_MIN_RUNS = 5          # fewer counted runs than this and a workflow gets no verdict

HEADERS = {
    "ops_prs_daily.csv": ["day", "merged", "bot", "human", "venues_json", "conflict_signal", "flags_unknown", "median_open_min", "p90_open_min", "within_target"],
    "ops_open_prs.csv": ["number", "kind", "author_type", "draft", "age_hours", "idle_hours", "mergeable_state", "checks", "failing_checks", "needs_attention"],
    "ops_open_issues.csv": ["number", "age_days", "idle_days", "comments", "labels"],
    "ops_runs_daily.csv": ["day", "workflow", "scope", "runs", "failed", "cancelled", "median_min", "p90_min"],
    "ops_workflows.csv": ["workflow", "file", "scope", "last_run_at", "last_conclusion", "last_success_at", "hours_since_success",
                          "failure_streak", "runs_recent", "failed_recent", "median_min", "p90_min", "schedule", "expected_hours", "status"],
    "ops_meta.csv": ["generated_at", "repo", "window_days", "prs_merged", "prs_truncated", "runs_seen", "error",
                      "sla_pr_minutes", "sla_pr_share", "sla_green", "sla_min_runs"],
}


class ApiError(Exception):
    pass


def api(path: str, retries: int = 2):
    for attempt in range(retries + 1):
        try:
            r = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.SubprocessError) as e:
            raise ApiError(str(e)[:200])
        if r.returncode == 0:
            return json.loads(r.stdout)
        if attempt == retries:
            raise ApiError((r.stderr or r.stdout).strip()[:200])
        time.sleep(2 * (attempt + 1))


def ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def minutes(a: str, b: str) -> float:
    return (ts(b) - ts(a)).total_seconds() / 60


def pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    v = sorted(values)
    return v[min(len(v) - 1, int(round(q * (len(v) - 1))))]


# Evidence's CSV source cannot read a header-only file, and an empty table is normal (no open issues) or happens when GitHub could not
# be read. An empty table is written as one sentinel row; dashboard/pages/ops.md filters it out (number 0, day 1970-01-01, workflow "(none)").
SENTINEL = {
    "ops_prs_daily.csv": ["1970-01-01", 0, 0, 0, 0, 0, 0, 0, 0, 0],
    "ops_open_prs.csv": [0, "other", "human", 0, 0, 0, "unknown", "none", "", 0],
    "ops_open_issues.csv": [0, 0, 0, 0, "(none)"],
    "ops_runs_daily.csv": ["1970-01-01", "(none)", "main", 0, 0, 0, 0, 0],
    "ops_workflows.csv": ["(none)", "", "main", "", "", "", "", 0, 0, 0, 0, 0, "", "", "no runs"],
}


def write(name: str, rows: list[list]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    n = len(rows)
    if not rows and name in SENTINEL:
        rows = [SENTINEL[name]]
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADERS[name])
        w.writerows(rows)
    print(f"wrote dashboard/sources/courtconnect/{name}: {n} rows")


def is_bot(user: dict | None) -> bool:
    return bool(user) and (user.get("type") == "Bot" or str(user.get("login", "")).endswith("[bot]"))


# ---- merged PRs ---------------------------------------------------------------------------------------------------------------

def merged_prs(since: datetime) -> tuple[list[dict], bool]:
    out: list[dict] = []
    for page in range(1, 10):
        batch = api(f"repos/{REPO}/pulls?state=closed&sort=updated&direction=desc&per_page=100&page={page}")
        if not batch:
            return out, False
        out += [p for p in batch if p.get("merged_at") and ts(p["merged_at"]) >= since]
        if ts(batch[-1]["updated_at"]) < since:
            return out, False
    return out, True


# A merged PR never changes, so its two flags are fetched once and kept (2026-12-10): the Pages build restores this file with
# actions/cache, which turns ~2 API calls per merged PR on every deploy into ~2 per new PR and keeps deploys under GitHub's hourly limit.
FLAGS_CACHE = ROOT / ".ops_cache" / "pr_flags.json"


def load_flags_cache() -> dict[str, list[bool]]:
    try:
        data = json.loads(FLAGS_CACHE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def pr_flags(p: dict, cache: dict[str, list[bool]] | None = None) -> tuple[bool, bool] | None:
    n = p["number"]
    if cache is not None and str(n) in cache:
        return tuple(cache[str(n)])  # type: ignore[return-value]
    try:
        files = api(f"repos/{REPO}/pulls/{n}/files?per_page=100")   # venues.json sorts early in the path list, so page 1 is enough
        commits = api(f"repos/{REPO}/pulls/{n}/commits?per_page=100")
    except ApiError:
        return None
    flags = (any(f["filename"] == GENERATED for f in files),
             any(CONFLICT_RE.search((c["commit"]["message"].splitlines() or [""])[0]) for c in commits))
    if cache is not None:
        cache[str(n)] = list(flags)
    return flags


def pr_rows(prs: list[dict]) -> list[list]:
    cache = load_flags_cache()
    with ThreadPoolExecutor(8) as pool:
        flags = list(pool.map(lambda p: pr_flags(p, cache), prs))
    keep = {str(p["number"]) for p in prs}
    try:
        FLAGS_CACHE.parent.mkdir(exist_ok=True)
        FLAGS_CACHE.write_text(json.dumps({k: v for k, v in cache.items() if k in keep}), encoding="utf-8")
    except OSError:
        pass
    by_day: dict[str, list] = defaultdict(list)
    for p, fl in zip(prs, flags):
        by_day[p["merged_at"][:10]].append((p, fl))
    rows = []
    for day in sorted(by_day):
        items = by_day[day]
        open_min = [minutes(p["created_at"], p["merged_at"]) for p, _ in items]
        bots = sum(is_bot(p.get("user")) for p, _ in items)
        rows.append([day, len(items), bots, len(items) - bots,
                     sum(1 for _, f in items if f and f[0]), sum(1 for _, f in items if f and f[1]),
                     sum(1 for _, f in items if f is None),
                     round(statistics.median(open_min), 1), round(pct(open_min, 0.9), 1),
                     sum(1 for m in open_min if m <= SLA_PR_MINUTES)])
    return rows


# ---- open PRs and issues ------------------------------------------------------------------------------------------------------

def open_pr_row(p: dict) -> list:
    n = p["number"]
    try:
        detail = api(f"repos/{REPO}/pulls/{n}")
        runs = api(f"repos/{REPO}/commits/{p['head']['sha']}/check-runs?per_page=100")["check_runs"]
    except ApiError:
        detail, runs = {}, []
    failing = sorted({r["name"] for r in runs if r["status"] == "completed" and r["conclusion"] in ("failure", "timed_out", "action_required")})
    pending = any(r["status"] != "completed" for r in runs)
    checks = "failing" if failing else "pending" if pending else "passing" if runs else "none"
    state = detail.get("mergeable_state") or "unknown"
    age = (NOW - ts(p["created_at"])).total_seconds() / 3600
    idle = (NOW - ts(p["updated_at"])).total_seconds() / 3600
    attention = int(checks == "failing" or state == "dirty" or (idle > 48 and not p.get("draft")))
    kind = p["head"]["ref"].split("/")[0] if "/" in p["head"]["ref"] else "other"
    return [n, kind, "bot" if is_bot(p.get("user")) else "human", int(bool(p.get("draft"))), round(age, 1), round(idle, 1), state,
            checks, ";".join(failing), attention]


def open_pr_rows() -> list[list]:
    prs = api(f"repos/{REPO}/pulls?state=open&per_page=100")
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(open_pr_row, prs))


def open_issue_rows() -> list[list]:
    rows: list[list] = []
    for page in range(1, 6):
        batch = api(f"repos/{REPO}/issues?state=open&per_page=100&page={page}")
        for i in batch:
            if "pull_request" in i:
                continue
            labels = ";".join(sorted(lb["name"] for lb in i.get("labels", []))) or "(none)"
            rows.append([i["number"], round((NOW - ts(i["created_at"])).total_seconds() / 86400, 1),
                         round((NOW - ts(i["updated_at"])).total_seconds() / 86400, 1), i.get("comments", 0), labels])
        if len(batch) < 100:
            break
    return rows


# ---- workflow runs ------------------------------------------------------------------------------------------------------------

def run_minutes(r: dict) -> float:
    return max(0.0, minutes(r.get("run_started_at") or r["created_at"], r["updated_at"]))


def runs_daily() -> tuple[list[list], int]:
    runs: list[dict] = []
    for page in range(1, 6):
        batch = api(f"repos/{REPO}/actions/runs?per_page=100&page={page}")["workflow_runs"]
        runs += batch
        if len(batch) < 100:
            break
    since = NOW - timedelta(days=DAYS)
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in runs:
        if r["status"] == "completed" and ts(r["created_at"]) >= since:
            groups[(r["created_at"][:10], r["name"], "main" if r["head_branch"] == DEFAULT_BRANCH else "branch")].append(r)
    rows = []
    for (day, name, scope), rs in sorted(groups.items()):
        mins = [run_minutes(r) for r in rs if r["conclusion"] in ("success", "failure")]
        rows.append([day, name, scope, len(rs), sum(r["conclusion"] in ("failure", "timed_out") for r in rs),
                     sum(r["conclusion"] == "cancelled" for r in rs), round(statistics.median(mins), 1) if mins else 0, round(pct(mins, 0.9), 1) if mins else 0])
    return rows, len(runs)


def expected_hours(cron: str) -> float:
    """Rough hours between runs of a cron line, enough to say "this should have run by now"."""
    try:
        _, hour, dom, _, dow = cron.split()[:5]
    except ValueError:
        return 0.0
    if dom != "*":
        return 744 / len(dom.split(",")) if re.fullmatch(r"[\d,]+", dom) else 744
    if dow != "*":
        return 168 / len(dow.split(",")) if re.fullmatch(r"[\d,]+", dow) else 24
    step = re.fullmatch(r"\*/(\d+)", hour)
    return int(step.group(1)) if step else 1 if hour == "*" else 24


def workflow_rows() -> list[list]:
    rows = []
    for wf in api(f"repos/{REPO}/actions/workflows?per_page=100")["workflows"]:
        wid, fname = wf["id"], Path(wf["path"]).name
        # GitHub's own built-in workflows (path "dynamic/...", e.g. pages-build-deployment from "Deploy from a branch") are not ours:
        # the site deploys through pages.yml, and two stray Jekyll runs on 2026-12-08 kept that one "failing" on the dashboard for good.
        if not wf["path"].startswith(".github/workflows/"):
            continue
        try:
            recent = api(f"repos/{REPO}/actions/workflows/{wid}/runs?branch={DEFAULT_BRANCH}&status=completed&per_page=30")["workflow_runs"]
            scope = "main"
            if not recent:
                recent = api(f"repos/{REPO}/actions/workflows/{wid}/runs?status=completed&per_page=30")["workflow_runs"]
                scope = "any branch"
            last_ok = api(f"repos/{REPO}/actions/workflows/{wid}/runs?branch={DEFAULT_BRANCH}&status=success&per_page=1")["workflow_runs"]
        except ApiError:
            continue
        text = (ROOT / ".github" / "workflows" / fname).read_text(encoding="utf-8") if (ROOT / ".github" / "workflows" / fname).exists() else ""
        crons = re.findall(r"cron:\s*['\"]([^'\"]+)['\"]", text)
        expected = min((expected_hours(c) for c in crons), default=0)
        counted = [r for r in recent if r["conclusion"] in ("success", "failure", "timed_out")]
        streak = 0
        for r in counted:
            if r["conclusion"] == "success":
                break
            streak += 1
        mins = [run_minutes(r) for r in counted]
        success_at = last_ok[0]["updated_at"] if last_ok else ""
        since_ok = round((NOW - ts(success_at)).total_seconds() / 3600, 1) if success_at else ""
        last = recent[0] if recent else None
        if not last:
            status = "no runs"
        elif wf["state"] != "active":
            status = "disabled"
        elif streak:
            status = "failing"
        elif expected and (since_ok == "" or since_ok > 2 * expected + 12):
            status = "stale"
        else:
            status = "ok"
        rows.append([wf["name"], fname, scope, last["created_at"] if last else "", last["conclusion"] if last else "", success_at, since_ok, streak,
                     len(counted), sum(r["conclusion"] != "success" for r in counted),
                     round(statistics.median(mins), 1) if mins else 0, round(pct(mins, 0.9), 1) if mins else 0,
                     "; ".join(crons), round(expected, 1) if expected else "", status])
    return rows


def main() -> None:
    since = NOW - timedelta(days=DAYS)
    meta = {"prs_merged": 0, "prs_truncated": 0, "runs_seen": 0, "error": ""}
    out: dict[str, list[list]] = {k: [] for k in HEADERS if k != "ops_meta.csv"}
    try:
        prs, truncated = merged_prs(since)
        meta["prs_merged"], meta["prs_truncated"] = len(prs), int(truncated)
        out["ops_prs_daily.csv"] = pr_rows(prs)
        out["ops_open_prs.csv"] = open_pr_rows()
        out["ops_open_issues.csv"] = open_issue_rows()
        out["ops_runs_daily.csv"], meta["runs_seen"] = runs_daily()
        out["ops_workflows.csv"] = workflow_rows()
    except (ApiError, KeyError, ValueError) as e:
        meta["error"] = f"{type(e).__name__}: {e}"[:200].replace("\n", " ")
        print("ops export incomplete:", meta["error"])
    for name, rows in out.items():
        write(name, rows)
    write("ops_meta.csv", [[NOW.strftime("%Y-%m-%d %H:%M UTC"), REPO, DAYS, meta["prs_merged"], meta["prs_truncated"], meta["runs_seen"], meta["error"],
                            SLA_PR_MINUTES, SLA_PR_SHARE, SLA_GREEN, SLA_MIN_RUNS]])


if __name__ == "__main__":
    main()
