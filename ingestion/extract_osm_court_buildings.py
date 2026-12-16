"""Which untagged OSM racket pitches sit INSIDE a mapped building (indoor INFERRED, never confirmed).

Indoor courts are often drawn as a plain pitch inside a building outline, with no indoor=* tag on the pitch, so they read as
'likely_outdoor'. This pass reads the region's Geofabrik PBF (osm_pbf.py, cached 7 days; no Overpass): pitches with no indoor /
covered / building tag, then every closed building way whose first node lies within ~1 km of one, and keeps a pitch when its
centre lies inside a building polygon. dbt (stg_osm_courts) then calls it 'likely_indoor'.

    python ingestion/extract_osm_court_buildings.py --area california
Output: data/raw/osm_court_buildings.csv (osm_court_buildings_<code>.csv for another state; load_raw appends them)

Rules: building=roof / carport (covered, not enclosed), building=no and ruins are left out. Only closed building WAYS are tested:
multipolygon building relations are rare around courts and skipped (a pitch inside one stays likely_outdoor). The smallest
containing building wins. Pitches are matched by the same sport list as extract_osm_courts.py. Node locations are held in
memory while the PBF is read (about 16 bytes a node: ~3 GB for California, ~0.3 GB for Nevada).
"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from pathlib import Path

import osm_pbf
import overpass
from extract_osm_courts import SPORT_RE
from rawdir import raw_path

NOT_ENCLOSED = {"roof", "carport", "no", "ruins"}
CELL = 0.01   # degrees (~1 km): a building is tested when its first node is in a pitch's grid cell or a neighbour
FIELDS = ["osm_type", "osm_id", "lat", "lon", "building_osm_id", "building", "building_area_m2", "extracted_at", "region"]


def is_pitch(tags: dict) -> bool:
    """An untagged racket pitch: leisure=pitch with a racket sport= and no indoor / covered / building tag."""
    return (tags.get("leisure") == "pitch" and bool(SPORT_RE.search(tags.get("sport", "")))
            and not any(k in tags for k in ("indoor", "covered", "building")))


def pitches(area: str) -> list[dict]:
    """The untagged pitches of an --area, as Overpass-style elements with lat/lon or center (osm_pbf.area_elements)."""
    return osm_pbf.area_elements(area, is_pitch, "center", keys=("leisure",))


def _cell(lat: float, lon: float) -> tuple[int, int]:
    return int(lat // CELL), int(lon // CELL)


def buildings(pbf: Path, near: set[tuple[int, int]]) -> list[dict]:
    """Closed building ways (not roof / carport / no / ruins) whose first node is in one of the `near` grid cells, as
    Overpass `out geom` elements (type, id, tags, geometry)."""
    import osmium
    from osmium.osm import NODE, WAY
    out = []
    fp = osmium.FileProcessor(str(pbf), NODE | WAY).with_locations().with_filter(osmium.filter.KeyFilter("building"))
    for o in fp:
        if not o.is_way() or o.tags.get("building") in NOT_ENCLOSED or len(o.nodes) < 4:
            continue
        first = o.nodes[0].location
        if not first.valid() or _cell(first.lat, first.lon) not in near:
            continue
        geom = [{"lat": n.location.lat, "lon": n.location.lon} for n in o.nodes if n.location.valid()]
        if len(geom) == len(o.nodes):
            out.append({"type": "way", "id": o.id, "tags": {"building": o.tags.get("building")}, "geometry": geom})
    return out


def inside(lat: float, lon: float, ring: list[tuple[float, float]]) -> bool:
    """Ray casting; ring is [(lat, lon), ...], closed or not."""
    hit, j = False, len(ring) - 1
    for i in range(len(ring)):
        yi, xi = ring[i]
        yj, xj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def area_m2(ring: list[tuple[float, float]]) -> float:
    """Shoelace on a local equirectangular projection (good enough to rank buildings by size)."""
    import math
    lat0 = sum(p[0] for p in ring) / len(ring)
    kx, ky = 111_320 * math.cos(math.radians(lat0)), 110_540
    s = 0.0
    for (y1, x1), (y2, x2) in zip(ring, ring[1:] + ring[:1]):
        s += (x1 * kx) * (y2 * ky) - (x2 * kx) * (y1 * ky)
    return abs(s) / 2


def match(els: list[dict]) -> list[dict]:
    """One row per pitch whose centre is inside a building way (smallest building wins)."""
    pitches, buildings = [], []
    for e in els:
        if e["type"] == "way" and "geometry" in e and "building" in e.get("tags", {}):
            ring = [(g["lat"], g["lon"]) for g in e["geometry"]]
            if len(ring) >= 4 and ring[0] == ring[-1]:
                b = e.get("bounds") or {"minlat": min(p[0] for p in ring), "maxlat": max(p[0] for p in ring),
                                        "minlon": min(p[1] for p in ring), "maxlon": max(p[1] for p in ring)}
                buildings.append((e["id"], e["tags"]["building"], ring, b))
        else:
            lat, lon = e.get("lat", e.get("center", {}).get("lat")), e.get("lon", e.get("center", {}).get("lon"))
            if lat is not None and lon is not None and "building" not in e.get("tags", {}):
                pitches.append((e["type"], e["id"], lat, lon))
    grid: dict[tuple[int, int], list] = {}   # each building under every grid cell its box touches
    for bl in buildings:
        b = bl[3]
        (y0, x0), (y1, x1) = _cell(b["minlat"], b["minlon"]), _cell(b["maxlat"], b["maxlon"])
        for cy in range(y0, y1 + 1):
            for cx in range(x0, x1 + 1):
                grid.setdefault((cy, cx), []).append(bl)
    out = []
    for typ, pid, lat, lon in pitches:
        best = None
        for bid, bval, ring, b in grid.get(_cell(lat, lon), []):
            if b["minlat"] <= lat <= b["maxlat"] and b["minlon"] <= lon <= b["maxlon"] and inside(lat, lon, ring):
                a = area_m2(ring)
                if best is None or a < best[2]:
                    best = (bid, bval, a)
        if best:
            out.append({"osm_type": typ, "osm_id": pid, "lat": lat, "lon": lon, "building_osm_id": best[0],
                        "building": best[1], "building_area_m2": round(best[2])})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--area", choices=[*overpass.BBOXES, *overpass.STATE_AREAS], default="la")
    ap.add_argument("--out", default=None, help="default: data/raw/osm_court_buildings.csv for California, osm_court_buildings_<code>.csv elsewhere")
    args = ap.parse_args()
    args.out = args.out or raw_path(overpass.out_name("osm_court_buildings", args.area))

    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    els = pitches(args.area)
    near = set()
    for e in els:
        lat, lon = e.get("lat", e.get("center", {}).get("lat")), e.get("lon", e.get("center", {}).get("lon"))
        cy, cx = _cell(lat, lon)
        near |= {(cy + dy, cx + dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1)}
    for code in overpass.AREA_REGIONS[args.area]:
        els += buildings(osm_pbf.ensure(code), near)
    seen: dict[tuple, dict] = {}
    for row in match(els):
        if overpass.keep(row["lat"], row["lon"], args.area):
            row |= {"extracted_at": ts, "region": overpass.region_at(row["lat"], row["lon"])}
            seen[(row["osm_type"], row["osm_id"])] = row
    print(f"{args.area}: {sum(e.get('geometry') is None for e in els):,} untagged pitches, "
          f"{sum(e.get('geometry') is not None for e in els):,} nearby buildings, {len(seen):,} pitches in buildings", flush=True)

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
