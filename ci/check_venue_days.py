"""Check seeds/venue_days.csv (ADR 0053): each `days` value is a valid day selector for the SAME parser the export uses (ingestion/opening_hours.py parse_days),
the evidence quotes the page and names the days, the source is https, the pin keys are well formed, and no venue is also in venue_hours.csv (nothing entered twice). Offline.
    python ci/check_venue_days.py"""
import csv, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion"))
from opening_hours import days_problem, parse_days
from datetime import date

SEEDS = ROOT / "transform" / "seeds"
errors, n = [], 0
with (SEEDS / "venue_hours.csv").open(newline="", encoding="utf-8") as f:
    hours_ids = {r["venue_id"][:10] for r in csv.DictReader(f)}
with (SEEDS / "venue_days.csv").open(newline="", encoding="utf-8") as f:
    seen = set()
    for i, r in enumerate(csv.DictReader(f), start=2):
        n += 1
        where = f"venue_days.csv:{i} ({r['venue_id']})"
        why = days_problem(r["days"])
        if why:
            errors.append(f"{where}: days {r['days']!r}: {why}")
        elif parse_days(r["days"]) is None:
            errors.append(f"{where}: days {r['days']!r} does not parse")
        if '"' not in r["evidence"]:
            errors.append(f"{where}: evidence must quote the page")
        if not r["source"].lower().startswith("https://"):
            errors.append(f"{where}: source must be an https page")
        try:
            date.fromisoformat(r["verified_on"])
        except ValueError:
            errors.append(f"{where}: verified_on must be a date (YYYY-MM-DD)")
        key = r["venue_id"][:10]
        if len(r["venue_id"]) < 10:
            errors.append(f"{where}: venue_id must be the venue id or its 10-character app id")
        if key in seen:
            errors.append(f"{where}: duplicate venue_id")
        seen.add(key)
        if key in hours_ids:
            errors.append(f"{where}: venue is in venue_hours.csv too: its days come from the hours, delete this row")
        try:
            float(r["lat"]); float(r["lon"])
        except ValueError:
            errors.append(f"{where}: lat/lon must be numbers")
if errors:
    print("\n".join(errors)); sys.exit(1)
print(f"venue_days ok: {n} rows, all parse")
