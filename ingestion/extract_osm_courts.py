"""Extract racket-sport courts and facilities from OpenStreetMap (Overpass API).

    python ingestion/extract_osm_courts.py --area la          # quick, one metro
    python ingestion/extract_osm_courts.py --area california  # whole state, in tiles (several minutes)

Output: data/raw/osm_courts.csv  (one row per OSM element, de-duplicated across tiles)
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import overpass
from rawdir import raw_path

WORKERS = int(os.environ.get("OVERPASS_WORKERS", "3"))   # parallel tiles (public Overpass allows a few slots per IP; add-region-raw sets 1: 3 got 429s from the .fr mirror, 2026-12-15)

# OSM `sport=` values we search for. Keep in sync with transform/seeds/osm_sport_map.csv.
SPORT_KEYS = [
    "tennis", "table_tennis", "tennis_table", "pickleball", "padel", "badminton", "squash",
    "racquetball", "outdoor_racquetball", "paddle_tennis", "paddletennis", "pop_tennis", "poptennis", "platform_tennis", "beach_tennis", "beachtennis",
    "pelota", "fronton", "basque_pelota", "frontenis", "paddleball",
    "tamburello", "real_tennis", "jai_alai", "jeu_de_paume", "soft_tennis", "touchtennis", "swingball",
]

# leisure types that are a court ('pitch') or a facility that contains/names courts
LEISURE = "pitch|sports_centre|sports_hall|fitness_centre|stadium"
# Also kept when the feature carries a racket sport= tag (2026-11-24: Larsen Pickleball Courts SF is landuse=recreation_ground +
# sport=pickleball, so it never reached the extract). Stored as leisure=recreation_ground / park etc.; stg_osm_courts treats
# every non-pitch as a facility. Shops and unlabelled nodes stay out (they need one of these tags).
# Checked against real extracts 2026-11-24 (AZ full, SF bbox): few rows, no noise; park = 0 in AZ, 1 in SF (Helen Wills Park, real tennis courts).
LEISURE_EXTRA = "park|recreation_ground|pitch_area|court"


def keeps(tags: dict) -> bool:
    """Tag test the Overpass query below applies (also used by osm_snapshot_diff for the sport/leisure check)."""
    return (tags.get("leisure") in LEISURE.split("|") + LEISURE_EXTRA.split("|") or tags.get("club") == "sport"
            or tags.get("landuse") == "recreation_ground")

def match(tags: dict, osm_type: str) -> bool:
    """build_query's filter in Python, for the Geofabrik source (OSM_SOURCE=geofabrik, osm_pbf.py)."""
    return bool(re.search(f"(^|;)({'|'.join(SPORT_KEYS)})($|;)", tags.get("sport", ""))) and (
        tags.get("leisure") in LEISURE.split("|") + LEISURE_EXTRA.split("|") or tags.get("club") == "sport"
        or tags.get("landuse") == "recreation_ground")


FIELDS = ["osm_type", "osm_id", "lat", "lon", "name", "sport", "surface", "lit", "access", "fee", "operator",
          "courts", "leisure", "indoor", "covered", "building", "website", "phone", "opening_hours",
          "addr_housenumber", "addr_street", "addr_city", "extracted_at", "region"]


def build_query(bbox) -> str:
    sports = "|".join(SPORT_KEYS)
    sport_re = f"(^|;)({sports})($|;)"
    return f"""
    {overpass.header(bbox)}
    (
      nwr["sport"~"{sport_re}"]["leisure"~"^({LEISURE})$"];
      nwr["sport"~"{sport_re}"]["club"="sport"];
      nwr["sport"~"{sport_re}"]["leisure"~"^({LEISURE_EXTRA})$"];
      nwr["sport"~"{sport_re}"]["landuse"="recreation_ground"];
    );
    out center tags;
    """


def to_row(el: dict, ts: str) -> dict:
    t = el.get("tags", {})
    c = el.get("center", {})
    return {
        "osm_type": el["type"], "osm_id": el["id"],
        "lat": el.get("lat", c.get("lat")), "lon": el.get("lon", c.get("lon")),
        "name": t.get("name"), "sport": t.get("sport"), "surface": t.get("surface"), "lit": t.get("lit"),
        "access": t.get("access"), "fee": t.get("fee"), "operator": t.get("operator"), "courts": t.get("courts"),
        "leisure": t.get("leisure") or ("club" if t.get("club") else None) or ("recreation_ground" if t.get("landuse") == "recreation_ground" else None),
        "indoor": t.get("indoor"), "covered": t.get("covered"), "building": t.get("building"),
        "website": t.get("website") or t.get("contact:website"),
        "phone": t.get("phone") or t.get("contact:phone"),
        "opening_hours": t.get("opening_hours"),
        "addr_housenumber": t.get("addr:housenumber"), "addr_street": t.get("addr:street"),
        "addr_city": t.get("addr:city"), "extracted_at": ts,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--area", choices=[*overpass.BBOXES, *overpass.STATE_AREAS], default="la")
    ap.add_argument("--out", default=None, help="default: data/raw/osm_courts.csv for California, osm_courts_<code>.csv for another state")
    ap.add_argument("--resume", action="store_true", help="continue from <out>.progress.jsonl (tiles already fetched are skipped)")
    ap.add_argument("--finalize", action="store_true", help="write <out> from the progress file only, no fetching (partial extract; tiles not done are listed)")
    ap.add_argument("--max-minutes", type=float, default=None, help="stop starting new tiles after this many minutes, keep the checkpoint, write nothing; rerun with --resume until it finishes")
    ap.add_argument("--max-age-days", type=float, default=7, help="skip a state whose file was extracted fewer days ago (default 7; 0 = always extract)")
    ap.add_argument("--force", action="store_true", help="extract even when the file is fresh")
    args = ap.parse_args()
    deadline = time.time() + args.max_minutes * 60 if args.max_minutes else None
    overpass.DEADLINE = deadline
    args.out = args.out or raw_path(overpass.out_name("osm_courts", args.area))
    if (args.area in overpass.STATE_AREAS and not (args.force or args.resume or args.finalize)
            and overpass.is_fresh(args.out, args.max_age_days)):
        return

    tiles = overpass.area_tiles(args.area)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    failed: list = []
    # Checkpoint: one JSON line per finished tile, so a dropped connection or killed run loses nothing (2026-11-26, Mexico run died at tile 123/192).
    ck = overpass.Checkpoint(args.out, args.resume, args.finalize)
    seen, done = ck.seen, ck.done
    if done:
        print(f"resumed {len(done)}/{len(tiles)} tiles, {len(seen):,} unique rows from {ck.path}")
    todo = []
    skipped = 0
    for i, bbox in enumerate(tiles, 1):
        if args.finalize or i in done:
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
                row = to_row(e, ts)
                if overpass.keep(row["lat"], row["lon"], args.area):   # drop other states / Mexico / ocean
                    row["region"] = overpass.region_at(row["lat"], row["lon"])   # CA / NV from the border polygon (ADR 0014)
                    seen[(e["type"], e["id"])] = row
                    tile_rows.append(row)
            if not tfailed:   # only fully fetched tiles are checkpointed, so --resume retries failed ones
                ck.add(i, tile_rows)
            print(f"tile {i}/{len(tiles)} {bbox}: {len(els):>6,} elements (running unique: {len(seen):,})", flush=True)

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
    if args.finalize:
        print(f"PARTIAL: tiles not done: {[i for i in range(1, len(tiles) + 1) if i not in done]}")
        return
    if failed:
        print(f"WARNING: {len(failed)} tile(s) failed and are MISSING from the output: {failed}")
        raise SystemExit(2)


if __name__ == "__main__":
    main()
