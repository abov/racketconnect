"""Extract NAMED parent features (parks, schools, clubs, sports centres...) with bounding boxes.

Courts are usually unnamed; the park, school or club they sit inside usually has a name. dbt joins each court
to the smallest named feature whose bounding box contains it (see int_court_parent).

    python ingestion/extract_osm_parents.py --area california
Output: data/raw/osm_parents.csv (`--area nevada --out data/raw/osm_parents_nv.csv` for NV; load_raw appends it)
OSM address tags (addr:housenumber / street / city) are kept: dbt uses them for venues inside the feature.
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import overpass
from rawdir import raw_path

WORKERS = int(os.environ.get("OVERPASS_WORKERS", "3"))   # parallel tiles (public Overpass allows a few slots per IP; add-region-raw sets 1: 3 got 429s from the .fr mirror, 2026-12-15)

# (osm key, value regex)
KINDS = [
    ("leisure", "park|recreation_ground|sports_centre|stadium|fitness_centre|golf_course|garden"),
    ("amenity", "school|college|university|community_centre|clubhouse"),
    ("club", "sport"),
    ("tourism", "resort|hotel|camp_site"),
]
FIELDS = ["osm_type", "osm_id", "name", "kind", "minlat", "minlon", "maxlat", "maxlon", "extracted_at", "region", "addr_housenumber", "addr_street", "addr_city"]


def build_query(bbox) -> str:
    clauses = "\n".join(f'      wr["{k}"~"^({v})$"]["name"];' for k, v in KINDS)
    return f"""
    {overpass.header(bbox)}
    (
{clauses}
    );
    out tags bb;
    """


def match(tags: dict, osm_type: str) -> bool:
    """build_query's filter in Python (ways and relations with a name), for OSM_SOURCE=geofabrik (osm_pbf.py)."""
    return osm_type != "node" and "name" in tags and any(re.fullmatch(v, tags.get(k, "")) for k, v in KINDS)


def kind_of(tags: dict) -> str:
    for k, _ in KINDS:
        if tags.get(k):
            return f"{k}={tags[k]}"
    return "other"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--area", choices=[*overpass.BBOXES, *overpass.STATE_AREAS], default="la")
    ap.add_argument("--out", default=None, help="default: data/raw/osm_parents.csv for California, osm_parents_<code>.csv for another state")
    ap.add_argument("--resume", action="store_true", help="continue from <out>.progress.jsonl (tiles already fetched are skipped)")
    ap.add_argument("--max-minutes", type=float, default=None, help="stop starting new tiles after this many minutes, keep the checkpoint, write nothing; rerun with --resume until it finishes")
    ap.add_argument("--max-age-days", type=float, default=7, help="skip a state whose file was extracted fewer days ago (default 7; 0 = always extract)")
    ap.add_argument("--force", action="store_true", help="extract even when the file is fresh")
    args = ap.parse_args()
    deadline = time.time() + args.max_minutes * 60 if args.max_minutes else None
    overpass.DEADLINE = deadline
    args.out = args.out or raw_path(overpass.out_name("osm_parents", args.area))
    if (args.area in overpass.STATE_AREAS and not (args.force or args.resume)
            and overpass.is_fresh(args.out, args.max_age_days)):
        return

    tiles = overpass.area_tiles(args.area)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    failed: list = []
    ck = overpass.Checkpoint(args.out, args.resume)
    seen = ck.seen
    if ck.done:
        print(f"resumed {len(ck.done)}/{len(tiles)} tiles, {len(seen):,} unique rows from {ck.path}")
    todo, skipped = [], 0
    for i, bbox in enumerate(tiles, 1):
        if i in ck.done:
            continue
        if not overpass.tile_touches_area(bbox, args.area):   # open ocean / other country: nothing to fetch
            ck.add(i, [])
            skipped += 1
            continue
        todo.append((i, bbox))
    print(f"{len(todo)} tile(s) to fetch ({skipped} outside the border skipped)", flush=True)

    def fetch(item):
        i, bbox = item
        if deadline and time.time() > deadline:   # budget spent: leave this tile for the next --resume
            return i, bbox, None, []
        tfailed: list = []
        try:
            els = overpass.fetch_adaptive(build_query, bbox, f"tile {i}/{len(tiles)}", tfailed, match=match, area=args.area)
        except overpass.BudgetExceeded:   # dropped mid-tile: not checkpointed, retried by --resume
            return i, bbox, None, []
        if overpass.SOURCE != "geofabrik":
            time.sleep(1)   # be polite to the free public API
        return i, bbox, els, tfailed

    postponed = 0
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:   # tiles in parallel; the main thread alone writes rows and checkpoints
        for i, bbox, els, tfailed in pool.map(fetch, todo):
            if els is None:
                postponed += 1
                continue
            failed += tfailed
            tile_rows = []
            for e in els:
                b = e.get("bounds")
                if not b or not overpass.keep((b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2, args.area):
                    continue
                row = {
                    "osm_type": e["type"], "osm_id": e["id"], "name": e["tags"]["name"], "kind": kind_of(e["tags"]),
                    "minlat": b["minlat"], "minlon": b["minlon"], "maxlat": b["maxlat"], "maxlon": b["maxlon"],
                    "extracted_at": ts,
                    # tier 1b of address fill (int_venue_address): the street address mapped on the park / school / club itself
                    "addr_housenumber": e["tags"].get("addr:housenumber", ""), "addr_street": e["tags"].get("addr:street", ""),
                    "addr_city": e["tags"].get("addr:city", ""),
                    "region": overpass.region_at((b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2),   # ADR 0014
                }
                seen[(e["type"], e["id"])] = row
                tile_rows.append(row)
            if not tfailed:   # only fully fetched tiles are checkpointed, so --resume retries failed ones
                ck.add(i, tile_rows)
            print(f"tile {i}/{len(tiles)} {bbox}: {len(els):>6,} features (running unique: {len(seen):,})", flush=True)

    if postponed:
        print(f"TIME BUDGET ({args.max_minutes} min) reached: {postponed} tile(s) left, {len(ck.done)} done; output not written. Rerun with --resume.", flush=True)
        raise SystemExit(3)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(seen.values())
    print(f"Wrote {len(seen):,} rows to {out}")
    if failed:
        print(f"WARNING: {len(failed)} tile(s) failed and are MISSING from the output: {failed}")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
