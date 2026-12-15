"""Fail when the committed app/data/venues.json is stale relative to the seeds.

CI only has a small fixture dataset, so it cannot regenerate the full export. Instead this checks what the seeds promise:
every `also_sport` in sport_also_played.csv must be listed with venues, and every watch event that has not ended by the
export date must be present with its dates (editions of one name are matched by dates). If it fails: `make app-data` (or run ingestion/export_app_data.py) after a full build, commit venues.json.

Export-pending (2026-12-15, fewer PRs carrying the generated file): a venue_hours / venue_days / watch_events / social_events row
(owner 2026-12-15 for the last two) the export does not show yet passes
as "pending" while its `verified_on` is at most PENDING_DAYS old; export-venues.yml (twice a day) carries it. Older rows still
fail, so a broken or stopped export is caught within PENDING_DAYS. `--strict` (export-venues.yml, right after exporting) allows none.
"""
import argparse
import csv
import json
import sys
from datetime import date
from datetime import timedelta
from pathlib import Path

PENDING_DAYS = 2  # export-venues runs twice a day, so a row should reach the map within ~12 h; 2 days covers a failed run or two


def pending_ok(row, today, strict):
    """A seed row the export lacks may wait for export-venues.yml while it is new (verified_on within PENDING_DAYS)."""
    try:
        return not strict and date.fromisoformat(row["verified_on"].strip()) >= today - timedelta(days=PENDING_DAYS)
    except ValueError:
        return False


def watch_event_problems(rows, exported_events, generated):
    """Upcoming watch rows (end or start date on/after the export date) the export lacks. Editions of one event share an
    event_name (one row per year), so a row passes when ANY exported event of that name has its start/end dates; otherwise it is
    reported against the nearest exported edition (same idea as compare() in ci/check_live_events.py)."""
    by_name = {}
    for e in exported_events:
        by_name.setdefault(e["n"], []).append(e)
    out = []
    for r in rows:
        if (r["end_date"] or r["start_date"]) < generated:
            continue
        dates = (r["start_date"] or "", r["end_date"] or "")
        editions = by_name.get(r["event_name"])
        if not editions:
            out.append(f"watch event missing from venues.json: {r['event_name']}")
        elif not any((e.get("s") or "", e.get("e") or "") == dates for e in editions):
            near = min(editions, key=lambda e: abs(date.fromisoformat(e["s"]).toordinal() - date.fromisoformat(r["start_date"]).toordinal())
                       if e.get("s") and r["start_date"] else 10**9)
            out.append(f"watch event dates differ in venues.json: {r['event_name']} seed {r['start_date']}..{r['end_date']} "
                       f"exported {near.get('s')}..{near.get('e')} ({r['event_key']})")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="no export-pending grace (use right after exporting)")
    strict = ap.parse_args(argv).strict
    today = date.today()
    pending = []
    seeds = Path("transform/seeds")
    data = json.loads(Path("app/data/venues.json").read_text(encoding="utf-8"))
    generated = data["meta"]["generated"]
    problems = []

    venues_by_sport = {s["n"]: s["v"] for s in data["sports"]}
    with open(seeds / "sport_also_played.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if venues_by_sport.get(row["also_sport"], 0) == 0:
                problems.append(f"{row['also_sport']} (also played on {row['sport']} courts) has no venues in venues.json")

    with open(seeds / "watch_events.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            (pending if pending_ok(r, today, strict) else problems).extend(watch_event_problems([r], data["events"], generated))
    exported = data["events"]

    with open(seeds / "social_events.csv", encoding="utf-8", newline="") as f:
        social_rows = [r for r in csv.DictReader(f) if (r["last_listed_date"] or "9999-12-31") >= generated]
    exported_social = {e["n"] for e in data.get("social", [])}
    for r in sorted(social_rows, key=lambda r: r["series_name"]):
        if r["series_name"] not in exported_social:
            (pending if pending_ok(r, today, strict) else problems).append(f"social series missing from venues.json: {r['series_name']}")

    with open(seeds / "racket_vacations.csv", encoding="utf-8", newline="") as f:
        expected_vac = {r["name"] for r in csv.DictReader(f) if r["status"].strip().lower() == "verified"}
    exported_vac = {v["n"] for v in data.get("vacations", [])}
    for name in sorted(expected_vac - exported_vac):
        problems.append(f"verified racket vacation missing from venues.json: {name}")

    # venue_hours rows (the venue's own page, ADR 0043) must show on the pin: oh text, hs schedule and hv label. Skipped for a row whose pin is not in the export (fixture data).
    with open(seeds / "venue_hours.csv", encoding="utf-8", newline="") as f:
        hour_rows = list(csv.DictReader(f))
    by_id = {v["i"]: v for v in data["venues"]}
    for r in hour_rows:
        v = by_id.get(r["venue_id"][:10])
        if v is not None and (v.get("oh") != " ".join(r["hours"].split()) or "hs" not in v or not v.get("hv")):
            (pending if pending_ok(r, today, strict) else problems).append(f"venue_hours row not exported on its pin: {r['venue_id']} ({v.get('n')})")

    # venue_days rows (the venue's own page, ADR 0053) must show on the pin: dw bitmask of the days and hv label, and no oh (it would read as posted hours). Skipped for a pin not in the export (fixture data).
    sys.path.insert(0, "ingestion")
    from opening_hours import parse_days, days_mask
    with open(seeds / "venue_days.csv", encoding="utf-8", newline="") as f:
        day_rows = list(csv.DictReader(f))
    for r in day_rows:
        v = by_id.get(r["venue_id"][:10])
        week = parse_days(r["days"])
        if v is not None and week is not None and (v.get("dw") != days_mask(week) or not v.get("hv") or "oh" in v or "hs" in v):
            (pending if pending_ok(r, today, strict) else problems).append(f"venue_days row not exported on its pin: {r['venue_id']} ({v.get('n')})")

    if pending:
        print(f"export-pending (verified within {PENDING_DAYS} days; export-venues.yml will carry them, no need to commit venues.json):\n  "
              + "\n  ".join(pending))
    if problems:
        print("app/data/venues.json is stale (generated " + generated + "):\n  " + "\n  ".join(problems))
        return 1
    print(f"venues.json is consistent with the seeds ({len(exported)} events).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
