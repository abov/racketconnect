"""OSM courts, parents and walls for one area in ONE read of the region's Geofabrik PBF (osm_pbf.multi_elements).

Each extract script alone reads the whole PBF twice (tags, then node locations); run one after another that is six reads,
most of the time for a big region (Quebec, Mexico). Here the three tag tests share one read and one location pass, then
each script writes its file exactly as it does alone (same flags, same outputs, walls still merged).

    python ingestion/extract_osm_all.py --area texas                       # courts, parents, walls
    python ingestion/extract_osm_all.py --area texas --kinds parents --force
"""
from __future__ import annotations

import argparse
import time

import extract_osm_courts
import extract_osm_parents
import extract_osm_walls
import osm_pbf
import overpass
from rawdir import raw_path

FRESH_SKIP = {"courts": "osm_courts", "parents": "osm_parents"}   # file stems the scripts skip when under 7 days old
MODULES = {"courts": extract_osm_courts, "parents": extract_osm_parents, "walls": extract_osm_walls}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--area", required=True, choices=list(overpass.STATE_AREAS))
    ap.add_argument("--kinds", default="courts parents walls", help="space-separated subset of: courts parents walls")
    ap.add_argument("--force", action="store_true", help="extract even when a courts / parents file is fresh")
    args = ap.parse_args(argv)
    kinds = args.kinds.split()
    unknown = [k for k in kinds if k not in MODULES]
    if unknown or not kinds:
        ap.error(f"unknown --kinds: {' '.join(unknown) or '(none)'}")

    kinds = [k for k in dict.fromkeys(kinds) if args.force or k not in FRESH_SKIP
             or not overpass.is_fresh(raw_path(overpass.out_name(FRESH_SKIP[k], args.area)), 7)]   # the scripts' own skip
    if not kinds:
        return
    start = time.monotonic()
    osm_pbf.prefetch(args.area, [MODULES[k].QUERY for k in kinds])
    print(f"read the PBF once for {' '.join(kinds)} in {time.monotonic() - start:,.0f} s", flush=True)
    for k in kinds:
        MODULES[k].main(["--area", args.area, *(["--force"] if args.force else [])])
    print(f"done in {time.monotonic() - start:,.0f} s", flush=True)


if __name__ == "__main__":
    main()
