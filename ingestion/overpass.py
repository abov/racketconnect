"""Region config (regions.json), area tiles and the border clip (region_at / keep).

No Overpass client any more (2026-12-15: public Overpass asks automated users to run their own server): every OSM extract reads
the region's Geofabrik PBF (osm_pbf.py) and borders come from the OSM REST API (osm_border.py). The module keeps its old name
because two dozen scripts import its region helpers."""
from __future__ import annotations

import json
import time
from pathlib import Path

from rawdir import raw_path

# The covered area lives in regions.json (docs/fork_guide.md). REGIONS: code -> bbox (south, west, north, east),
# OSM border relation (the real filter; the bbox only bounds the tiles) and border cache file.
_CFG = json.loads((Path(__file__).parent / "regions.json").read_text(encoding="utf-8"))
REGIONS = {code: {"name": c["name"], "bbox": tuple(c["bbox"]), "bboxes": [tuple(b) for b in [c["bbox"], *c.get("extra_bboxes", [])]],
                  "relation": c["relation"], "fips": c.get("fips", ""), "cache": raw_path(c["cache"]), "defer": c.get("defer", False),
                  "country": c.get("country", "US"), "geofabrik": c.get("geofabrik"),
                  "light_outline": c.get("light_outline", False)}
           for code, c in _CFG["regions"].items()}
# bboxes: every box of a region (south, west, north, east). Alaska's Aleutians cross 180 degrees, so it has a second box (extra_bboxes);
# every other region has just `bbox`. `bbox` stays the main box (home view, metro checks); the tiles, SQL pre-filter and region_at use all of them.


def region_dbt_var(code: str) -> dict:
    """The regions var entry for one region in transform/dbt_project.yml (ci/check_regions.py and region_parity compare them)."""
    cfg = REGIONS[code]
    out = dict(zip(("south", "west", "north", "east"), cfg["bbox"]))
    if len(cfg["bboxes"]) > 1:
        out["extra_bboxes"] = [list(b) for b in cfg["bboxes"][1:]]
    return out
STATE_AREAS = {c["name"]: code for code, c in _CFG["regions"].items()}  # --area value -> region code
DEFAULT_AREAS = [c["name"] for c in _CFG["regions"].values() if not c.get("defer")]  # the --area values `make extract` loops over
BBOXES = {k: tuple(m["bbox"]) for k, m in _CFG["metros"].items()}  # named metros, south, west, north, east

# Which region(s) a named area may keep rows from (the polygon clip decides, per point).
AREA_REGIONS = {**{name: (code,) for name, code in STATE_AREAS.items()},
                **{k: tuple(m["states"]) for k, m in _CFG["metros"].items()}}


def out_name(stem: str, area: str) -> str:
    """Default raw file for an extract: the first region's rows (California) live in <stem>.csv, every other state's in
    <stem>_<code>.csv (osm_courts_nv.csv), which load_raw appends. A metro follows its state when it has just one."""
    codes = AREA_REGIONS[area]
    return f"{stem}_{codes[0].lower()}.csv" if len(codes) == 1 and codes[0] != next(iter(REGIONS)) else f"{stem}.csv"


def is_fresh(out: str | Path, max_age_days: float) -> bool:
    """True when <out> was extracted less than max_age_days ago, so `make extract` can skip that state. The age comes from
    the first row's extracted_at (a downloaded raw-data bundle keeps it; the file's mtime would be the download time),
    else the file's mtime. 0 or less: never fresh."""
    p = Path(out)
    if max_age_days <= 0 or not p.exists():
        return False
    import csv
    from datetime import datetime
    with p.open(newline="", encoding="utf-8") as f:
        row = next(csv.DictReader(f), None)
    try:
        at = datetime.fromisoformat(row["extracted_at"]).timestamp()
    except (TypeError, KeyError, ValueError):
        at = p.stat().st_mtime
    age = (time.time() - at) / 86400
    if age < max_age_days:
        print(f"{p.name} extracted {age:.1f} days ago (< {max_age_days:g}), skipping (--force or --max-age-days 0 to re-extract)")
        return True
    return False


def sql_bbox(xcol: str, ycol: str, region: str | None = None) -> str:
    """A SQL condition for 'inside any region's bounding box' (Overture's bbox.xmin / bbox.ymin), skipping boxes
    that lie inside another one; with region, just that region's box (a deferred region only when asked for by code). A cheap pre-filter for the parquet read;
    region_at() is the real filter."""
    boxes = [b for code, cfg in REGIONS.items() if region == code or (region is None and not cfg["defer"]) for b in cfg["bboxes"]]
    boxes = [b for b in boxes if not any(o != b and o[0] <= b[0] and o[1] <= b[1] and o[2] >= b[2] and o[3] >= b[3] for o in boxes)]
    return " or ".join(f"({xcol} between {w} and {e} and {ycol} between {s} and {n})" if len(boxes) > 1
                       else f"{xcol} between {w} and {e} and {ycol} between {s} and {n}" for s, w, n, e in boxes)


def tiles(region: str, lat_step: float = 1.6, lon_step: float = 2.1):
    """Cover a region's bounding box with tiles (extract_osm_walls.py merges its rows per tile). Rows are still clipped to
    the real state polygon (in_region), so neighbours never leak in."""
    out = []
    for s0, w0, n0, e0 in REGIONS[region]["bboxes"]:
        lat = s0
        while lat < n0:
            lon = w0
            while lon < e0 - 0.01:
                out.append((round(lat, 3), round(lon, 3),
                            round(min(lat + lat_step, n0), 3), round(min(lon + lon_step, e0), 3)))
                lon += lon_step
            lat += lat_step
    return out


def area_tiles(area: str):
    """Tiles for an --area value: a region name from regions.json (e.g. california) or a BBOXES metro key."""
    return tiles(STATE_AREAS[area]) if area in STATE_AREAS else [BBOXES[area]]


def tile_touches_area(bbox, area: str) -> bool:
    """False when a tile lies wholly outside the area's border polygon(s) (open ocean, the US side), so it need not be fetched.
    A named metro (one tile) always counts."""
    if area not in STATE_AREAS:
        return True
    from shapely.geometry import box
    s, w, n, e = bbox
    tile = box(w, s, e, n)
    return any(border(code).intersects(tile) for code in AREA_REGIONS[area])


def keep(lat, lon, area: str) -> bool:
    """True if the point lies inside one of the states allowed for this --area."""
    return region_at(lat, lon) in AREA_REGIONS[area]


_BORDERS: dict = {}


def _gap_closers(merged, max_gap: float = 0.005):
    """Short segments that close open rings whose two ends lie within max_gap degrees (about 500 m): Mexico's OSM relation
    leaves a 17 m gap near the Rio Grande mouth, so its mainland never polygonizes. Larger gaps stay open (a real error)."""
    from shapely.geometry import LineString, Point
    out = []
    for part in getattr(merged, "geoms", [merged]):
        a, b = part.coords[0], part.coords[-1]
        if a != b and Point(a).distance(Point(b)) <= max_gap:
            out.append(LineString([b, a]))
    return out


def border(region: str):
    """A region's border as a shapely (prepared) polygon, built from its OSM relation and cached on disk."""
    if region in _BORDERS:
        return _BORDERS[region]
    from pathlib import Path

    from shapely import wkt
    from shapely.prepared import prep

    cfg = REGIONS[region]
    path = Path(cfg["cache"])
    if path.exists():
        poly = wkt.loads(path.read_text(encoding="utf-8"))
    else:
        if not cfg["relation"]:
            raise RuntimeError(f"{region} is a stage-1 region (ADR 0050): no OSM relation ID is recorded yet, so there is no real border. "
                               "Record the ID from the owner's Overpass session in regions.json before any extract.")
        # The OSM REST API (osm_border.py), not Overpass: bulk/automated Overpass use is no longer welcome (2026-12-15).
        import osm_border
        poly = osm_border.border(int(cfg["relation"]))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(poly.wkt, encoding="utf-8")
    _BORDERS[region] = prep(poly)
    return _BORDERS[region]


def in_region(lat, lon, region: str) -> bool:
    from shapely.geometry import Point
    return lat is not None and lon is not None and border(region).contains(Point(lon, lat))


def region_at(lat, lon):
    """A region code from regions.json ('CA', 'NV') or None (none). Cheap bbox pre-check, then the polygon."""
    if lat is None or lon is None:
        return None
    for code, cfg in REGIONS.items():
        if not cfg["relation"] and not Path(cfg["cache"]).exists():
            continue   # stage-1 region (ADR 0050): no border yet, so no polygon test
        if any(s <= lat <= n and w <= lon <= e for s, w, n, e in cfg["bboxes"]) and in_region(lat, lon, code):
            return code
    return None
