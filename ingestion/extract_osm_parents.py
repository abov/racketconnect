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
from datetime import datetime, timezone
from pathlib import Path

import osm_pbf
import overpass
from rawdir import raw_path

# (osm key, value regex)
KINDS = [
    ("leisure", "park|recreation_ground|sports_centre|stadium|fitness_centre|golf_course|garden"),
    ("amenity", "school|college|university|community_centre|clubhouse"),
    ("club", "sport"),
    ("tourism", "resort|hotel|camp_site"),
]
FIELDS = ["osm_type", "osm_id", "name", "kind", "minlat", "minlon", "maxlat", "maxlon", "extracted_at", "region", "addr_housenumber", "addr_street", "addr_city"]


def wanted(tags: dict) -> bool:
    """The tag test of the old Overpass query: a name plus one of KINDS (exact value)."""
    return "name" in tags and any(tags.get(k) in v.split("|") for k, v in KINDS)


def kind_of(tags: dict) -> str:
    for k, _ in KINDS:
        if tags.get(k):
            return f"{k}={tags[k]}"
    return "other"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--area", choices=[*overpass.BBOXES, *overpass.STATE_AREAS], default="la")
    ap.add_argument("--out", default=None, help="default: data/raw/osm_parents.csv for California, osm_parents_<code>.csv for another state")
    ap.add_argument("--resume", action="store_true", help="no-op since the PBF switch (one local pass); kept for old callers")
    ap.add_argument("--max-age-days", type=float, default=7, help="skip a state whose file was extracted fewer days ago (default 7; 0 = always extract)")
    ap.add_argument("--force", action="store_true", help="extract even when the file is fresh")
    args = ap.parse_args()
    args.out = args.out or raw_path(overpass.out_name("osm_parents", args.area))
    if args.area in overpass.STATE_AREAS and not args.force and overpass.is_fresh(args.out, args.max_age_days):
        return

    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    seen: dict[tuple, dict] = {}
    for e in osm_pbf.area_elements(args.area, wanted, "bounds", keys=("name",), types="wr"):
        b = e["bounds"]
        lat, lon = (b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2
        if not overpass.keep(lat, lon, args.area):
            continue
        seen[(e["type"], e["id"])] = {
            "osm_type": e["type"], "osm_id": e["id"], "name": e["tags"]["name"], "kind": kind_of(e["tags"]),
            "minlat": b["minlat"], "minlon": b["minlon"], "maxlat": b["maxlat"], "maxlon": b["maxlon"],
            "extracted_at": ts,
            # tier 1b of address fill (int_venue_address): the street address mapped on the park / school / club itself
            "addr_housenumber": e["tags"].get("addr:housenumber", ""), "addr_street": e["tags"].get("addr:street", ""),
            "addr_city": e["tags"].get("addr:city", ""),
            "region": overpass.region_at(lat, lon),   # ADR 0014
        }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")   # written whole, then renamed: a killed run never leaves a half file
    with tmp.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(seen.values())
    tmp.replace(out)
    print(f"Wrote {len(seen):,} rows to {out}")


if __name__ == "__main__":
    main()
