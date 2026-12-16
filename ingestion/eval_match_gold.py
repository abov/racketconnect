"""Score the Overture place -> OSM facility match against hand-checked pairs.

    python ingestion/eval_match_gold.py            (or: make eval-match)    needs the local DuckDB built by dbt
    python ingestion/eval_match_gold.py --check    validates the gold file only (no database; ci.yml runs this)
    python ingestion/eval_match_gold.py --strict   exit 1 on any WRONG or MISSED MERGE among live pairs (eval-match.yml, on the raw-data release)

Gold file: ci/gold/place_osm_pairs.csv (plan: docs/gold_set_plan.md). One row per pair:
  place_id     Overture place id
  osm_element  one OSM court of the facility being asked about (way/123, node/456)
  label        same       the place is part of the facility that holds that court
               different  that court belongs to another business or facility
  stratum      which part of the sample the pair came from (the sample is stratified, so scores are per stratum)
  evidence     what a public page or the OSM tags say; checked_on = date checked
Keys are place and OSM element ids, not venue_id: venue_id is a hash of the cluster and changes when clusters change.

The model's answer: the place is in the facility when int_place_venue_match links it to the same cluster as the court
(dim_place.matched_venue_id = md5 of the court's cluster_label). Report only by default; --strict fails on any wrong or missed row (stale rows only warn: newer states may be missing from the raw-data release).
Because the strata are not random, never quote one blended number as the project's precision.
Also printed per region (the court's region in dim_court, else the place's), with the regions.json regions that have no gold pair yet:
a region with no labels has no measured match accuracy (docs/new_region_checklist.md stage 1; per-pin rule checks: ci/pin_accuracy.py).
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from dbfile import db_path

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "ci" / "gold" / "place_osm_pairs.csv"
DB = db_path()
LABELS = {"same", "different"}
COLUMNS = ["place_id", "osm_element", "label", "stratum", "evidence", "checked_on"]


def load_gold() -> list[dict]:
    with GOLD.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            sys.exit(f"{GOLD}: columns must be {COLUMNS}")
        rows = list(reader)
    errors, seen = [], set()
    for i, r in enumerate(rows, start=2):
        for c in COLUMNS:
            if not (r[c] or "").strip():
                errors.append(f"line {i}: {c} is empty")
        if r["label"] not in LABELS:
            errors.append(f"line {i}: label must be one of {sorted(LABELS)}")
        key = (r["place_id"], r["osm_element"])
        if key in seen:
            errors.append(f"line {i}: duplicate pair {key}")
        seen.add(key)
    if errors:
        sys.exit("\n".join(errors))
    return rows


def evaluate(rows: list[dict]) -> tuple[dict, list, list, dict]:
    """Compare the gold pairs with the warehouse: (tally per stratum plus 'all', wrong rows, stale rows, tally per region)."""
    import duckdb

    con = duckdb.connect(str(DB), read_only=True)
    # place -> matched venue, court -> cluster venue (same md5 of cluster_label that int_place_venue_match uses)
    place_venue = dict(con.execute("select place_id, venue_id from intermediate.int_place_venue_match").fetchall())
    court_venue = dict(con.execute("select court_id, md5(cluster_label) from intermediate.int_court_clusters").fetchall())
    place_region = dict(con.execute("select place_id, region from core.dim_place").fetchall())
    known_places = set(place_region)
    court_region = dict(con.execute("select court_id, region from core.dim_court").fetchall())

    tally: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    by_region: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    wrong, stale = [], []
    for r in rows:
        if r["place_id"] not in known_places or r["osm_element"] not in court_venue:
            stale.append(r)
            continue
        predicted_same = place_venue.get(r["place_id"]) is not None and place_venue[r["place_id"]] == court_venue[r["osm_element"]]
        truth_same = r["label"] == "same"
        outcome = ("tp" if predicted_same else "fn") if truth_same else ("fp" if predicted_same else "tn")
        for key in (r["stratum"], "all"):
            tally[key][outcome] += 1
        by_region[court_region.get(r["osm_element"]) or place_region.get(r["place_id"]) or "?"][outcome] += 1
        if outcome in ("fp", "fn"):
            wrong.append((outcome, r, place_venue.get(r["place_id"])))
    return tally, wrong, stale, by_region


def print_table(title: str, tally: dict) -> None:
    print(f"{title:<22}{'pairs':>6}{'tp':>5}{'fn':>5}{'fp':>5}{'tn':>5}  precision  recall")
    for key in sorted(tally, key=lambda k: (k == "all", k)):
        t = tally[key]
        n = sum(t.values())
        p = f"{t['tp'] / (t['tp'] + t['fp']):.0%}" if t["tp"] + t["fp"] else "n/a"
        rc = f"{t['tp'] / (t['tp'] + t['fn']):.0%}" if t["tp"] + t["fn"] else "n/a"
        print(f"{key:<22}{n:>6}{t['tp']:>5}{t['fn']:>5}{t['fp']:>5}{t['tn']:>5}  {p:>9}  {rc:>6}")


def step_summary(tally: dict, wrong: list, stale: list) -> None:
    """One short block on the GitHub Actions run page (GITHUB_STEP_SUMMARY); no-op elsewhere."""
    import os
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    t = tally.get("all", {})
    live = sum(t.values())
    lines = [f"### Gold place-match eval: {'FAIL' if wrong else 'pass'}",
             f"{live} live pairs: {t.get('tp', 0)} correct merges, {t.get('tn', 0)} correct splits, "
             f"{t.get('fp', 0)} wrong merges, {t.get('fn', 0)} missed merges; {len(stale)} stale (not in the warehouse, warn only)."]
    for outcome, r, _ in wrong:
        lines.append(f"- {'MISSED MERGE' if outcome == 'fn' else 'WRONG MERGE'} `{r['place_id']}` `{r['osm_element']}` [{r['stratum']}]: {r['evidence']}")
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def score(rows: list[dict], strict: bool = False) -> None:
    tally, wrong, stale, by_region = evaluate(rows)
    print(f"gold pairs: {len(rows)} ({len(stale)} stale: place or court no longer in the warehouse)")
    print_table("stratum", tally)
    print("(strata are not random samples: read each row on its own; 'all' is not the project's precision or recall)")
    print()
    print_table("region", by_region)
    regions = json.loads((ROOT / "ingestion" / "regions.json").read_text(encoding="utf-8"))["regions"]
    unlabelled = [c for c in regions if c not in by_region]
    print(f"regions with no gold pair (match accuracy not measured there): {', '.join(unlabelled) or 'none'}")
    if wrong:
        print("\nwrong rows (fix by a rule change, manual_venue_no_merge.csv or a seed):")
        for outcome, r, matched in wrong:
            kind = "MISSED MERGE" if outcome == "fn" else "WRONG MERGE"
            where = f"matched to another venue" if matched else "unmatched"
            print(f"  {kind:<12} {r['place_id'][:8]} {r['osm_element']:<18} [{r['stratum']}, {where}] {r['evidence']}")
    for r in stale:
        print(f"  stale: {r['place_id'][:8]} {r['osm_element']} (rebuild the warehouse, or retire the row)")
    step_summary(tally, wrong, stale)
    if strict and wrong:
        sys.exit(f"\n--strict: {len(wrong)} wrong or missed row(s) among live gold pairs; fix the match rule or seed, or correct the gold row")


def main() -> None:
    rows = load_gold()
    if "--check" in sys.argv:
        print(f"gold match file ok: {len(rows)} pairs, {len({r['stratum'] for r in rows})} strata")
        return
    score(rows, strict="--strict" in sys.argv)


if __name__ == "__main__":
    main()
