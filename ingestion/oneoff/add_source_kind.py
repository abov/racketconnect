"""One-off (ADR 0065 step 2, owner 2026-12-17): add a `source_kind` column to the pilot seeds and fill it from each row's evidence text.

    python ingestion/oneoff/add_source_kind.py            # rewrite manual_walls.csv and place_sport_overrides.csv in place
    python ingestion/oneoff/add_source_kind.py --dry-run  # print the counts only

source_kind says what KIND of source backs the row (ADR 0065): page (an official or venue web page), dataset (OpenStreetMap, Overture,
a city open-data set), owner (the project owner's own report or imagery check), community (a public user report: Reddit, Yelp, a form),
imagery (satellite / street imagery), derived (a rule or hold-out decided from other data), unknown (blank evidence on old rows).
The first matching rule wins; rows already carrying a source_kind keep it. New rows set it by hand (ci/check_seed_evidence.py).
"""
import argparse
import csv
import re
from pathlib import Path

SEEDS = Path(__file__).resolve().parents[2] / "transform" / "seeds"
PILOT = ["manual_walls.csv", "place_sport_overrides.csv", "osm_wall_overrides.csv", "venue_address_official.csv", "venue_court_counts.csv", "venue_setting_reports.csv"]
RULES = [  # (kind, regex on the lower-cased evidence); order matters: a named page beats the dataset it corrects
    ("unknown", r"^\s*$"),
    ("owner", r"project owner|owner (ruling|decision|report|counted|visit)|reported by the owner"),
    ("derived", r"^held out|^name-only|\bhold-out\b|padel guard"),
    ("imagery", r"^(aerial|satellite|street ?view)? ?imagery"),
    ("page", r"https?://|\b[a-z0-9-]+\.(com|org|gov|net|us|ca|mx|edu|info|club|life)\b|\bpage\b|website|own site|park finder|listing|brochure|pdf"),
    ("community", r"reddit|yelp|community report|tripadvisor|google review|user report|suggest-a-change"),
    ("imagery", r"imagery|satellite|street ?view|aerial"),
    ("dataset", r"openstreetmap|\bosm\b|overture|open data|athletic facilities data|data set|dataset|arcgis|socrata"),
]


def kind_of(evidence: str) -> str:
    e = (evidence or "").lower()
    return next((k for k, rx in RULES if re.search(rx, e)), "derived")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    for name in PILOT:
        path = SEEDS / name
        with path.open(newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            cols, rows = list(rd.fieldnames), list(rd)
        if "source_kind" not in cols:
            cols.append("source_kind")
        counts = {}
        for r in rows:
            r["source_kind"] = r.get("source_kind") or kind_of(r.get("evidence", ""))
            counts[r["source_kind"]] = counts.get(r["source_kind"], 0) + 1
        print(name, dict(sorted(counts.items())))
        if not a.dry_run:
            with path.open("w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
                w.writeheader()
                w.writerows(rows)


if __name__ == "__main__":
    main()
