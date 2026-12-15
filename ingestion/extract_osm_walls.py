"""Extract hitting walls (handball courts, tennis backboards, practice walls) from OpenStreetMap (the region's Geofabrik PBF, filtered locally: osm_pbf.py).

    python ingestion/extract_osm_walls.py --area la          # quick, one metro
    python ingestion/extract_osm_walls.py --area metros      # LA, San Diego and the Bay Area (what the map currently has)
    python ingestion/extract_osm_walls.py --area california  # whole state

Output: data/raw/osm_walls.csv (one row per OSM element). Walls are separate from courts: see transform/models/core/dim_wall.sql.
The output file is MERGED, not overwritten: rows from this run replace the same OSM elements, rows outside the area just
queried are kept (so `--area metros` never shrinks a statewide file), and rows inside the area that OSM no longer returns
are dropped (deleted or retagged in OSM).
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

# LA, San Diego, San Francisco, and the south and east Bay (San Jose to Oakland): the boxes the metro pass used
METROS = [overpass.BBOXES["la"], overpass.BBOXES["sd"], overpass.BBOXES["sf"], (37.2, -122.3, 37.6, -121.7), (37.6, -122.35, 38.0, -122.0)]

FIELDS = ["osm_type", "osm_id", "lat", "lon", "name", "sport", "surface", "lit", "access", "fee", "operator", "leisure",
          "tennis", "addr_city", "extracted_at", "region"]


WALL_SPORT = re.compile(r"(^|;)(american_handball|wallball)($|;)")


def wanted(tags: dict) -> bool:
    """The tag test of the old Overpass query (exact tags; no name regex)."""
    return (tags.get("leisure") == "practice_wall" or tags.get("tennis") == "hitting_wall"
            or bool(WALL_SPORT.search(tags.get("sport", ""))))


def to_row(el: dict, ts: str) -> dict:
    t = el.get("tags", {})
    c = el.get("center", {})
    return {
        "osm_type": el["type"], "osm_id": el["id"], "lat": el.get("lat", c.get("lat")), "lon": el.get("lon", c.get("lon")),
        "name": t.get("name"), "sport": t.get("sport"), "surface": t.get("surface"), "lit": t.get("lit"),
        "access": t.get("access"), "fee": t.get("fee"), "operator": t.get("operator"), "leisure": t.get("leisure"),
        "tennis": t.get("tennis"), "addr_city": t.get("addr:city"), "extracted_at": ts,
    }


def read_existing(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def in_tile(row: dict, tiles) -> bool:
    lat, lon = float(row["lat"]), float(row["lon"])
    return any(s <= lat <= n and w <= lon <= e for s, w, n, e in tiles)


def merge_rows(old: list[dict], new: dict[tuple, dict], tiles, area: str, any_failed: bool) -> list[dict]:
    """Rows of this run, plus old rows this run did not cover. An old row is dropped only if this run queried its place
    (inside a tile and in a state the area keeps) and did not see it again, and no tile failed."""
    kept = [r for r in old
            if (r["osm_type"], int(r["osm_id"])) not in new
            and (any_failed or not (in_tile(r, tiles) and r.get("region") in overpass.AREA_REGIONS[area]))]
    return [*kept, *new.values()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--area", choices=[*overpass.BBOXES, "metros", *overpass.STATE_AREAS], default="la")
    ap.add_argument("--out", default=raw_path("osm_walls.csv"))
    ap.add_argument("--resume", action="store_true", help="no-op since the PBF switch (one local pass); kept for old callers")
    ap.add_argument("--force", action="store_true", help="no-op: walls have no freshness skip (same flags as the courts / parents extracts)")
    args = ap.parse_args()

    area = "california" if args.area == "metros" else args.area
    tiles = (METROS if args.area == "metros" else overpass.area_tiles(args.area))   # the boxes this run covers (merge_rows)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    seen: dict[tuple, dict] = {}
    for e in osm_pbf.area_elements(area, wanted, "center", keys=("leisure", "tennis", "sport")):
        row = to_row(e, ts)
        if in_tile(row, tiles) and overpass.keep(row["lat"], row["lon"], area):
            row["region"] = overpass.region_at(row["lat"], row["lon"])   # CA / NV from the border polygon (ADR 0014)
            seen[(e["type"], e["id"])] = row

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = merge_rows(read_existing(out), seen, tiles, area, False)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows):,} rows to {out} ({len(seen):,} from this run)")


if __name__ == "__main__":
    main()
