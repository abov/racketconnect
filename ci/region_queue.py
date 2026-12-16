"""Run the region queue: dispatch the next add-region-raw run, then export-venues, with no Claude session polling.

Called by .github/workflows/region-queue.yml after every add-region-raw / export-venues run and on a schedule.
Reads ingestion/region_queue.json. Does nothing while an add-region-raw or export-venues run is queued or running (checked again 10 s before dispatching, since both share one concurrency group and a pending run is replaced by the next).
Otherwise dispatches the first entry not done (a successful add-region-raw run titled "add-region-raw <REGION>" on or
after its `since` date) and not stuck (max_tries failures). When every entry is done or stuck and a queue run succeeded
after the last export-venues run started, dispatches export-venues. Stuck entries open (or update) one issue.
REST only (`gh api`), so it also works from a cloud session: `python ci/region_queue.py --dry-run`.
"""
import argparse, json, os, pathlib, subprocess, sys, time

REPO = os.environ.get("GITHUB_REPOSITORY", "abov/racketconnect")
QUEUE = pathlib.Path(__file__).resolve().parent.parent / "ingestion" / "region_queue.json"
BUSY = {"queued", "in_progress", "waiting", "pending", "requested"}
ISSUE_TITLE = "Region queue: entries stuck"


def gh(*args, data=None):
    out = subprocess.run(["gh", "api", *args], input=data, capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"gh api {' '.join(args)} failed: {out.stderr.strip()}")
    return json.loads(out.stdout) if out.stdout.strip() else None


def runs(workflow):
    return gh(f"repos/{REPO}/actions/workflows/{workflow}/runs?per_page=100")["workflow_runs"]


def busy_now():
    """Fresh check of the shared concurrency group (add-region-raw and export-venues), right before a dispatch."""
    return any(r["status"] in BUSY for w in ("add-region-raw.yml", "export-venues.yml") for r in runs(w))


def plan(queue, add_runs, export_runs):
    """Return (action, detail, report rows, stuck entries). action: busy | dispatch | export | idle."""
    if any(r["status"] in BUSY for r in add_runs + export_runs):
        return "busy", None, [], []
    rows, stuck, nxt, last_ok = [], [], None, ""
    for e in queue["queue"]:
        mine = [r for r in add_runs if r["display_title"] == f"add-region-raw {e['region']}" and r["created_at"][:10] >= e["since"]]
        ok = [r for r in mine if r["conclusion"] == "success"]
        fails = [r for r in mine if r["conclusion"] in ("failure", "timed_out")]
        if ok:
            state = "done"; last_ok = max(last_ok, max(r["updated_at"] for r in ok))
        elif len(fails) >= queue.get("max_tries", 2):
            state = "stuck"; stuck.append((e, fails[0]["html_url"]))
        else:
            state = f"pending ({len(fails)} failed)"
            nxt = nxt or e
        rows.append((e["region"], state))
    if nxt:
        return "dispatch", nxt, rows, stuck
    last_export = max((r["created_at"] for r in export_runs), default="")
    if last_ok and last_ok > last_export:
        return "export", None, rows, stuck
    return "idle", None, rows, stuck


def report_stuck(stuck, dry):
    found = gh("-X", "GET", f"repos/{REPO}/issues", "-f", "state=open", "-f", "per_page=100")
    issue = next((i for i in found if i["title"] == ISSUE_TITLE and "pull_request" not in i), None)
    if not stuck:
        return
    body = "add-region-raw failed max_tries times for these queue entries (`ingestion/region_queue.json`); fix the cause, then give the entry a new `since` date:\n\n"
    body += "\n".join(f"- {e['region']} (since {e['since']}): last failed run {url}" for e, url in stuck)
    if dry:
        print("would open/update issue:\n" + body); return
    payload = json.dumps({"title": ISSUE_TITLE, "body": body})
    if issue:
        gh("-X", "PATCH", f"repos/{REPO}/issues/{issue['number']}", "--input", "-", data=payload)
    else:
        gh("-X", "POST", f"repos/{REPO}/issues", "--input", "-", data=payload)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true", help="print the plan, dispatch nothing")
    a = ap.parse_args()
    queue = json.loads(QUEUE.read_text(encoding="utf-8"))
    action, entry, rows, stuck = plan(queue, runs("add-region-raw.yml"), runs("export-venues.yml"))
    lines = [f"Region queue: {action}" + (f" {entry['region']}" if entry else "")] + [f"- {r}: {s}" for r, s in rows]
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    if action == "busy":
        return
    report_stuck(stuck, a.dry_run)
    if a.dry_run:
        return
    if action in ("dispatch", "export"):
        time.sleep(10)  # let a run another session just dispatched show up; a pending run is replaced by the next one
        if busy_now():
            print("A run started meanwhile; nothing dispatched, the next queue run retries."); return
    if action == "dispatch":
        inputs = {"region": entry["region"], **{k: str(entry.get(k, True)).lower() for k in ("overture", "osm", "geocode")}}
        gh("-X", "POST", f"repos/{REPO}/actions/workflows/add-region-raw.yml/dispatches", "--input", "-",
           data=json.dumps({"ref": "main", "inputs": inputs}))
    elif action == "export":
        gh("-X", "POST", f"repos/{REPO}/actions/workflows/export-venues.yml/dispatches", "--input", "-",
           data=json.dumps({"ref": "main"}))


if __name__ == "__main__":
    main()
