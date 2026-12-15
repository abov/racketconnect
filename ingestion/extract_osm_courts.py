"""Extract racket-sport courts and facilities from OpenStreetMap (the region's Geofabrik PBF, filtered locally: osm_pbf.py).

    python ingestion/extract_osm_courts.py --area la          # one metro (still reads California's PBF)
    python ingestion/extract_osm_courts.py --area california  # whole state

Output: data/raw/osm_courts.csv  (one row per OSM element)
"""
from __future__ import annotations

import argparse
import csv
import re
from datetime import datetime, timezone
from pathlib import Path

import osm_pbf
import overpass
from rawdir import raw_path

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
    """The leisure / club / landuse half of wanted() (also used by osm_snapshot_diff for the sport/leisure check)."""
    return (tags.get("leisure") in LEISURE.split("|") + LEISURE_EXTRA.split("|") or tags.get("club") == "sport"
            or tags.get("landuse") == "recreation_ground")

FIELDS = ["osm_type", "osm_id", "lat", "lon", "name", "sport", "surface", "lit", "access", "fee", "operator",
          "courts", "leisure", "indoor", "covered", "building", "website", "phone", "opening_hours",
          "addr_housenumber", "addr_street", "addr_city", "extracted_at", "region"]


SPORT_RE = re.compile(f"(^|;)({'|'.join(SPORT_KEYS)})($|;)")


def wanted(tags: dict) -> bool:
    """The tag test of the old Overpass query: a racket sport= on a pitch / facility / club / recreation ground."""
    return bool(SPORT_RE.search(tags.get("sport", ""))) and bool(keeps(tags))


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
    ap.add_argument("--resume", action="store_true", help="no-op since the PBF switch (one local pass); kept for old callers")
    ap.add_argument("--max-age-days", type=float, default=7, help="skip a state whose file was extracted fewer days ago (default 7; 0 = always extract)")
    ap.add_argument("--force", action="store_true", help="extract even when the file is fresh")
    args = ap.parse_args()
    args.out = args.out or raw_path(overpass.out_name("osm_courts", args.area))
    if args.area in overpass.STATE_AREAS and not args.force and overpass.is_fresh(args.out, args.max_age_days):
        return

    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    seen: dict[tuple, dict] = {}
    for e in osm_pbf.area_elements(args.area, wanted, "center", keys=("sport",)):
        row = to_row(e, ts)
        if overpass.keep(row["lat"], row["lon"], args.area):   # drop other states / Mexico / ocean
            row["region"] = overpass.region_at(row["lat"], row["lon"])   # CA / NV from the border polygon (ADR 0014)
            seen[(e["type"], e["id"])] = row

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
