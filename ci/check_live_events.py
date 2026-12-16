"""Alert when an upcoming watch event in the seeds is not on the live map (2026-12-04).

Why: the CaliClub Christmas tournament (Dec 12) was seeded on Nov 23-24 but its export reached the live map only on Dec 3, so
for about nine days the Events list for Beach Tennis showed nothing. CI checks the committed export; nothing checked what
visitors actually load. This compares `transform/seeds/watch_events.csv` on main with the deployed `data/venues.json`:

  - missing: an upcoming row (end or start date today or later) whose name is not in the live events,
  - dates:   the live event has other dates than the seed row (a date fix that never shipped).

A row younger than --grace-hours (default 30) is skipped: the export PR and the Pages deploy are still on their way.
Exit code 1 when something is overdue, so the workflow run fails and GitHub emails the owner. `--post` also opens ONE issue
(or comments on the open one) listing the rows. No model, no secrets, public URL only. Offline test: ci/test_check_live_events.py.
"""
import argparse, csv, json, subprocess, sys, time, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIVE_URL = "https://abov.github.io/racketconnect/data/venues.json"
ISSUE_TITLE = "Live map is missing upcoming events from the seeds"
UA = "racketconnect/0.1 (+https://github.com/abov/racketconnect)"


def upcoming_seed_rows(seed_path, today):
    with open(seed_path, encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if (r["end_date"] or r["start_date"] or "9999") >= today]


def compare(rows, live_events):
    """Return (missing, changed). Live events are matched on name, like ci/check_export_fresh.py. Editions of one event share a
    name (one row per year), so a row is fine when ANY live event of that name has its dates; otherwise it is compared with the
    nearest-starting live edition (a plain name -> event dict let the 2027 edition mask the 2026 one, issue 1289)."""
    by_name = {}
    for e in live_events:
        by_name.setdefault(e["n"], []).append(e)
    missing, changed = [], []
    for r in rows:
        dates = (r["start_date"] or "", r["end_date"] or "")
        editions = by_name.get(r["event_name"])
        if not editions:
            missing.append(r)
        elif not any((e.get("s") or "", e.get("e") or "") == dates for e in editions):
            near = min(editions, key=lambda e: abs(date.fromisoformat(e["s"]).toordinal() - date.fromisoformat(r["start_date"]).toordinal())
                       if e.get("s") and r["start_date"] else 10**9)
            changed.append((r, near))
    return missing, changed


def age_hours(event_key, root=ROOT):
    """Hours since the row's key first appeared in watch_events.csv; None when git cannot say (shallow clone), treated as old.
    No --diff-filter=A: that keeps only the commit that added the FILE, so every later row read as old and the grace never applied
    (2026-12-16, issue 1758: 19 same-day rows reported)."""
    try:
        out = subprocess.run(["git", "log", "-S" + event_key + ",", "--format=%ct", "--", "transform/seeds/watch_events.csv"],
                             capture_output=True, text=True, cwd=root, timeout=60).stdout.split()
        return (time.time() - int(out[-1])) / 3600 if out else None
    except Exception:
        return None


def fetch_live(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def report(missing, changed):
    lines = []
    for r in missing:
        lines.append(f"- missing on the live map: {r['event_name']} ({r['sport']}, {r['start_date']}, {r['city']}) `{r['event_key']}`")
    for r, e in changed:
        lines.append(f"- dates differ: {r['event_name']} seed {r['start_date']}..{r['end_date']} live {e.get('s')}..{e.get('e')} `{r['event_key']}`")
    return "\n".join(lines)


def post(body):
    def gh(*a):
        out = subprocess.run(["gh", *a], capture_output=True, text=True, timeout=120, cwd=ROOT)
        if out.returncode:
            raise RuntimeError(f"gh {a[0]} {a[1]} failed: {out.stderr.strip()[:200]}")
        return out.stdout.strip()
    found = json.loads(gh("issue", "list", "--state", "open", "--search", f'"{ISSUE_TITLE}" in:title', "--json", "number,title") or "[]")
    found = [i for i in found if i["title"] == ISSUE_TITLE]
    text = body + "\n\nCheck: `python ci/check_live_events.py`. Usual causes: the export-venues run failed or its PR is not merged, or the Pages deploy failed (`docs/export_workflow.md`)."
    print(gh("issue", "comment", str(found[0]["number"]), "--body", text) if found else gh("issue", "create", "--title", ISSUE_TITLE, "--body", text))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--url", default=LIVE_URL)
    ap.add_argument("--seed", default=str(ROOT / "transform" / "seeds" / "watch_events.csv"))
    ap.add_argument("--grace-hours", type=float, default=30)
    ap.add_argument("--post", action="store_true", help="open or update one GitHub issue (needs issues: write)")
    args = ap.parse_args()
    try:
        live = fetch_live(args.url)["events"]
    except Exception as e:  # the site itself being unreachable is also worth a red run
        print(f"could not read the live export: {e}")
        return 1
    missing, changed = compare(upcoming_seed_rows(args.seed, date.today().isoformat()), live)
    keep = lambda r: (age_hours(r["event_key"]) or 1e9) >= args.grace_hours
    missing, changed = [r for r in missing if keep(r)], [(r, e) for r, e in changed if keep(r)]
    if not missing and not changed:
        print(f"live map has every upcoming seed event ({len(live)} live events)")
        return 0
    text = report(missing, changed)
    print(text)
    if args.post:
        post(text)
    return 1


if __name__ == "__main__":
    sys.exit(main())
