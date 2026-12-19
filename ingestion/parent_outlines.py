"""Courts that sit inside a large golf course / resort / hotel BOUNDING BOX but outside its real OSM outline.

int_court_parent joins each court to the smallest named feature whose bounding box contains it. A golf course's box is
far bigger than the course: it swallows the houses between the fairways, whose backyard courts then take the club's name
(Gleneagles CC, Plano TX: chains of bare courts along residential streets). This script reads the real outlines of those
parents from the region's Geofabrik PBF (pyosmium assembles ways and multipolygon relations into areas) and lists every
(court, parent) pair where the court is in the box but not in the outline. dbt drops those matches (stg_osm_court_parent_outside),
so the court falls back to the next enclosing feature or stays unnamed. No spatial SQL in DuckDB (ADR 0018).

    python ingestion/parent_outlines.py --region TX
Reads data/raw/osm_parents_<code>.csv + osm_courts_<code>.csv (California: osm_parents.csv / osm_courts.csv) and the PBF
(downloaded by osm_pbf.ensure when missing). Writes data/raw/osm_court_parent_outside_<code>.csv.
"""
from __future__ import annotations

import argparse
import csv
import sys

import osm_pbf
from region_lookup import region_arg
from rawdir import raw_path

KINDS = {"leisure=golf_course", "tourism=resort", "tourism=hotel", "tourism=camp_site"}   # kind_group resort_or_other
MIN_AREA_DEG2 = 0.00003   # same as dbt var large_resort_parent_area_deg2: smaller boxes hug their feature well enough
FIELDS = ["court_osm_type", "court_osm_id", "parent_osm_type", "parent_osm_id", "region"]


def _csv(name: str, code: str) -> str:
    return f"{name}.csv" if code == "CA" else f"{name}_{code.lower()}.csv"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--region", required=True, type=region_arg, help="region: stored key, id or name (TX, US-TX, texas); see ingestion/region_lookup.py")
    args = ap.parse_args()
    code = args.region.upper()

    import osmium
    from shapely import wkb
    from shapely.geometry import Point
    from shapely.prepared import prep

    parents = {}
    with open(raw_path(_csv("osm_parents", code)), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            box = tuple(float(r[k]) for k in ("minlat", "minlon", "maxlat", "maxlon"))
            if r["kind"] in KINDS and (box[2] - box[0]) * (box[3] - box[1]) > MIN_AREA_DEG2:
                parents[(r["osm_type"], int(r["osm_id"]))] = box
    courts = []
    with open(raw_path(_csv("osm_courts", code)), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            courts.append((r["osm_type"], r["osm_id"], float(r["lat"]), float(r["lon"])))
    print(f"  {code}: {len(parents):,} large golf/resort parents, {len(courts):,} courts", file=sys.stderr, flush=True)

    # pyosmium area ids: way -> 2*id, relation -> 2*id + 1
    want_ways = {i for t, i in parents if t == "way"}
    want_rels = {i for t, i in parents if t == "relation"}
    shapes = {}
    factory = osmium.geom.WKBFactory()
    pbf = osm_pbf.ensure(code)
    fp = osmium.FileProcessor(str(pbf)).with_areas().with_filter(osmium.filter.KeyFilter("leisure", "tourism"))
    for o in fp:
        if not o.is_area():
            continue
        key = ("way", o.orig_id()) if o.from_way() else ("relation", o.orig_id())
        if (key[0] == "way" and key[1] not in want_ways) or (key[0] == "relation" and key[1] not in want_rels):
            continue
        try:
            shapes[key] = prep(wkb.loads(factory.create_multipolygon(o), hex=True))
        except Exception as e:   # broken multipolygon: keep the box match (no row written)
            print(f"  skip {key}: {e}", file=sys.stderr)
    print(f"  outlines built: {len(shapes):,} of {len(parents):,}", file=sys.stderr, flush=True)

    rows = []
    for key, (s, w, n, e) in parents.items():
        shape = shapes.get(key)
        if shape is None:
            continue
        for ct, cid, lat, lon in courts:
            if s <= lat <= n and w <= lon <= e and not shape.contains(Point(lon, lat)):
                rows.append({"court_osm_type": ct, "court_osm_id": cid, "parent_osm_type": key[0],
                             "parent_osm_id": key[1], "region": code})
    out = raw_path(f"osm_court_parent_outside_{code.lower()}.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"  {len(rows):,} court/parent pairs outside the outline -> {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
