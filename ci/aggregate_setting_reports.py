"""Count players' indoor / outdoor reports and propose reviewed seed rows: `make setting-reports` (ADR 0008, update 2026-12-01).

Reports come from the map popup's "Indoor or outdoor? Tell us" control, which opens the GitHub issue form `report-a-setting.yml` (label `setting-report`),
and, once the owner adds the question to the community Google Form, from approved form rows (column "Courts setting"). Nothing is read one by one: only the
structured fields count (map id, sport, setting); the free-text note never reaches a seed.

Rules (the threshold is the owner's call: MIN_REPORTS, `--min-reports`):
  - one vote per reporter per venue+sport (a later report replaces that reporter's earlier one; form rows in the same minute count once);
  - a row is proposed only when at least MIN_REPORTS different reporters chose the same setting and nobody chose another;
  - disagreement goes to the review list, nothing is proposed;
  - a pin whose setting a tag, an official page or a venue_setting row already states is left alone and listed for review (reports never override those);
  - rows are appended to transform/seeds/venue_setting_reports.csv with evidence "community report ..." and dates; the PR goes through the normal gates (dbt-build).

    python ci/aggregate_setting_reports.py                       # fetch issues with `gh`, print the plan, change nothing
    python ci/aggregate_setting_reports.py --form-file y.csv     # approved form rows from a file; without it, REPORTS_CSV_URL (from the credentials file, as in sync_reports.py) is fetched when set
    python ci/aggregate_setting_reports.py --write               # append the proposed rows (then make build, make app-data, PR)
    python ci/aggregate_setting_reports.py --issues-file x.json --form-file y.csv --review-out review.md
"""
import csv, io, json, re, subprocess, sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import issue_to_pr as ip  # noqa: E402

MIN_REPORTS = 2
SETTINGS = {"indoor": "indoor", "outdoor": "outdoor", "covered": "covered", "both": "both"}
SEED = "venue_setting_reports.csv"
HEADER = ["venue_id", "lat", "lon", "sport", "setting", "reports", "first_report_on", "last_report_on", "evidence", "verified_on", "source_kind", "added_by"]
FORM_TYPE = "the setting of the courts"   # start of the form's "What are you reporting?" option for this report
STATED = 1 | 256 | 2048   # export sport bits: indoor, outdoor confirmed (tag / page / hand entry), covered
REPO = "abov/racketconnect"


def reports_from_issues(issues):
    """Votes from `setting-report` issues (the GitHub API's JSON): map id, sport, setting, reporter (login), date."""
    out = []
    for it in issues:
        if "pull_request" in it or "setting-report" not in [l["name"] for l in it.get("labels", [])]:
            continue
        form = ip.parse_form(it.get("body") or "")
        out.append({"map_id": ip.field(form, "Map ID").strip().lower(), "sport": ip.clean(ip.field(form, "Sport"), 60),
                    "setting": ip.field(form, "What did you see").strip().lower(), "reporter": "gh:" + (it.get("user") or {}).get("login", "?"),
                    "date": (it.get("created_at") or "")[:10]})
    return out


def reports_from_form(rows):
    """Votes from approved community-form rows whose report type is the setting question; one per minute."""
    out = []
    for r in rows:
        if not (r.get("What are you reporting?") or "").strip().lower().startswith(FORM_TYPE):
            continue
        stamp = (r.get("Timestamp") or "").strip()
        m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4}) (\d{1,2}:\d{2})", stamp)
        day = f"{m[3]}-{int(m[1]):02d}-{int(m[2]):02d}" if m else stamp[:10]
        out.append({"map_id": (r.get("Map ID") or "").strip().lower(), "sport": ip.clean(r.get("Sport", ""), 60),
                    "setting": (r.get("Courts setting") or "").strip().lower(), "reporter": "form:" + stamp[:16], "date": day})
    return out


def load_pins(path=None):
    data = json.loads((path or ip.VENUES_JSON).read_text(encoding="utf-8"))
    names = [s["n"] for s in data["sports"]]
    return {v["i"]: {"lat": v["y"], "lon": v["x"], "masks": {names[p[0]]: p[2] for p in v["p"]}, "wall": v.get("kd") == "w"} for v in data["venues"]}


def aggregate(reports, pins, existing, min_reports=MIN_REPORTS, today=None):
    """Returns (proposals, review, waiting, ignored). existing = rows already in venue_setting_reports.csv."""
    today = today or date.today().isoformat()
    votes, ignored = {}, 0   # (map id, sport) -> {reporter: (date, setting)}; the latest vote of a reporter wins
    for r in reports:
        sport = ip.canonical_sport(r["sport"]) if r["sport"] else ""
        pin = pins.get(r["map_id"])
        if (r["setting"] not in SETTINGS or not pin or pin["wall"] or sport is None or (sport and sport not in pin["masks"])
                or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["date"])):
            ignored += 1
            continue
        cur = votes.setdefault((r["map_id"], sport), {})
        if r["reporter"] not in cur or cur[r["reporter"]][0] <= r["date"]:
            cur[r["reporter"]] = (r["date"], SETTINGS[r["setting"]])
    seeded = {(e["venue_id"], e["sport"]): e["setting"] for e in existing}
    proposals, review, waiting = [], [], []
    for (mid, sport), by in sorted(votes.items()):
        pin, tally = pins[mid], Counter(s for _, s in by.values())
        label = f"{mid} {sport or '(every sport)'}"
        if (mid, sport) in seeded:
            if set(tally) - {seeded[(mid, sport)]}:
                review.append((label, f"new reports {dict(tally)} disagree with the seeded setting '{seeded[(mid, sport)]}'"))
            continue
        masks = [pin["masks"][sport]] if sport else list(pin["masks"].values())
        if any(m & STATED and not m & 8192 for m in masks):
            review.append((label, f"the pin already has a stated setting (tag, official page or hand entry); {dict(tally)} reported and not applied"))
        elif len(tally) > 1:
            review.append((label, f"conflicting reports {dict(tally)} from {len(by)} reporters"))
        elif len(by) < min_reports:
            waiting.append((label, f"{len(by)} of {min_reports} reports for {next(iter(tally))}"))
        else:
            setting, dates = next(iter(tally)), sorted(d for d, _ in by.values())
            ev = f"community report: {len(by)} different players reported {setting} ({dates[0]} to {dates[-1]}), counted from setting-report issues; not an official page or tag"
            proposals.append([mid, pin["lat"], pin["lon"], sport, setting, len(by), dates[0], dates[-1], ev, today, "community", "aggregate_setting_reports"])
    return proposals, review, waiting, ignored


def fetch_issues():
    out, page = [], 1
    while True:
        res = subprocess.run(["gh", "api", f"repos/{REPO}/issues?labels=setting-report&state=all&per_page=100&page={page}"], capture_output=True, text=True, check=True)
        batch = json.loads(res.stdout)
        out += batch
        if len(batch) < 100:
            return out
        page += 1


def fetch_form_text():
    """The approved community-form CSV from REPORTS_CSV_URL (loaded like sync_reports.py does, never printed); None when unset or the fetch fails (GitHub reports still count)."""
    import os, sync_reports as sr
    sr.load_dotenv_if_any()
    url = os.environ.get("REPORTS_CSV_URL", "").strip()
    if not url:
        print("REPORTS_CSV_URL not set: counting GitHub reports only.")
        return None
    try:
        return sr.fetch(url)
    except (Exception, SystemExit) as e:
        print(f"Form CSV not fetched ({type(e).__name__}); counting GitHub reports only.")
        return None


def main():
    a = sys.argv[1:]
    arg = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    issues = json.loads(Path(arg("--issues-file")).read_text(encoding="utf-8")) if "--issues-file" in a else fetch_issues()
    reports = reports_from_issues(issues)
    if "--form-file" in a:
        reports += reports_from_form(csv.DictReader(Path(arg("--form-file")).open(newline="", encoding="utf-8")))
    else:
        text = fetch_form_text()
        if text:
            reports += reports_from_form(csv.DictReader(io.StringIO(text)))
    if not ip.VENUES_JSON.exists():
        sys.exit("app/data/venues.json is missing.")
    existing = ip.read_seed(SEED)
    props, review, waiting, ignored = aggregate(reports, load_pins(), existing, int(arg("--min-reports", MIN_REPORTS)))
    lines = [f"{len(reports)} reports read, {ignored} ignored (unknown pin, sport or setting), {len(props)} proposed, {len(waiting)} waiting for more reporters, {len(review)} for review."]
    lines += [f"PROPOSE {p[0]} {p[3] or '(every sport)'}: {p[4]} ({p[5]} reporters, {p[6]} to {p[7]})" for p in props]
    lines += [f"WAITING {l}: {why}" for l, why in waiting] + [f"REVIEW {l}: {why}" for l, why in review]
    print("\n".join(lines))
    if "--review-out" in a:
        Path(arg("--review-out")).write_text("# Setting reports needing review\n\n" + "\n".join(f"- {l}: {why}" for l, why in review) + "\n", encoding="utf-8")
    if "--write" in a:
        for p in props:
            ip.append(SEED, p)
        print(f"{len(props)} rows appended to {SEED}. Next: make build, make app-data, PR (title 'Community-reported settings').")


if __name__ == "__main__":
    main()
