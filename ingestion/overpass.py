"""Shared helpers for talking to the Overpass API (OpenStreetMap)."""
from __future__ import annotations

import json
import os
import sys
import threading
import time
from pathlib import Path

import requests
from rawdir import raw_path
from useragent import HEADERS

URLS = [  # ordered by observed reliability; the first healthy one wins
    "https://overpass.openstreetmap.fr/api/interpreter",   # works from the cloud sandbox (2026-12-14)
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",   # reachable when the others time out or 403 (2026-11-29); 504 from the cloud 2026-12-14
    "https://overpass-api.de/api/interpreter",
    "https://z.overpass-api.de/api/interpreter",
]   # not added (2026-12-15): overpass.private.coffee and overpass.kumi.systems answer 200 with an HTML "runtime error: open64 ... osm3s_osm_base" page
if os.environ.get("GITHUB_ACTIONS") == "true":
    # overpass-api.de is blocked only in the cloud sandbox; from Actions the .fr mirror gave Errno 101/429 and mail.ru 504
    # (runs 49626215328, 49651819355, 2026-12-15), so Actions asks the main instances first.
    URLS = URLS[2:] + URLS[:2]
if os.environ.get("OVERPASS_URL"):
    # pick the healthy server for this run (comma-separated, tried in order); the built-in list stays as the fallback
    _pick = [u.strip() for u in os.environ["OVERPASS_URL"].split(",") if u.strip()]
    URLS = _pick + [u for u in URLS if u not in _pick]

# The covered area lives in regions.json (docs/fork_guide.md). REGIONS: code -> bbox (south, west, north, east),
# OSM border relation (the real filter; the bbox only bounds the tiles) and border cache file.
_CFG = json.loads((Path(__file__).parent / "regions.json").read_text(encoding="utf-8"))
REGIONS = {code: {"name": c["name"], "bbox": tuple(c["bbox"]), "relation": c["relation"], "fips": c.get("fips", ""), "cache": raw_path(c["cache"]), "defer": c.get("defer", False), "country": c.get("country", "US")}
           for code, c in _CFG["regions"].items()}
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
    from datetime import datetime, timezone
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
    boxes = [cfg["bbox"] for code, cfg in REGIONS.items() if region == code or (region is None and not cfg["defer"])]
    boxes = [b for b in boxes if not any(o != b and o[0] <= b[0] and o[1] <= b[1] and o[2] >= b[2] and o[3] >= b[3] for o in boxes)]
    return " or ".join(f"({xcol} between {w} and {e} and {ycol} between {s} and {n})" if len(boxes) > 1
                       else f"{xcol} between {w} and {e} and {ycol} between {s} and {n}" for s, w, n, e in boxes)


def tiles(region: str, lat_step: float = 1.6, lon_step: float = 2.1):
    """Cover a region's bounding box with tiles small enough for the free Overpass servers.
    Every query is also clipped to the real state polygon (in_region), so neighbours never leak in."""
    s0, w0, n0, e0 = REGIONS[region]["bbox"]
    out, lat = [], s0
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


_HEALTH: dict = {}   # url -> [consecutive failures, time of last failure]
_HEALTH_LOCK = threading.Lock()
DEAD_AFTER, COOLDOWN = 3, 300   # skip an endpoint for 5 minutes after 3 failures in a row (2026-12-01: 403/504 mirrors cost ~8 s per tile)
DEAD_NOW = (502, 503, 504)   # these mark the endpoint dead at once (2026-12-15: mail.ru 504 on every tile)


def _alive(url: str) -> bool:
    with _HEALTH_LOCK:
        fails, last = _HEALTH.get(url, (0, 0.0))
    return fails < DEAD_AFTER or time.time() - last > COOLDOWN


def _note(url: str, ok: bool) -> None:
    with _HEALTH_LOCK:
        _HEALTH[url] = [0, 0.0] if ok else [_HEALTH.get(url, [0, 0.0])[0] + 1, time.time()]


DEADLINE: float | None = None   # time.time() after which no request starts or retries (set by --max-minutes)


class BudgetExceeded(Exception):
    """The run's time budget is spent; the tile in flight is dropped and left for the next --resume."""


def run(query: str, label: str = "", attempts: int = 4, urls: list[str] | None = None) -> list[dict]:
    last: Exception | None = None
    candidates = urls or URLS
    live = [u for u in candidates if _alive(u)] or candidates   # all marked dead: try them all anyway
    for url in live:
        for attempt in range(attempts):
            if DEADLINE and time.time() >= DEADLINE:
                raise BudgetExceeded()
            try:
                # strict budget: never wait on a response past the deadline (at least 5 s so a healthy answer can land)
                read_to = min(330, max(5, DEADLINE - time.time())) if DEADLINE else 330
                r = requests.post(url, data={"data": query}, timeout=(min(15, read_to), read_to),
                                  headers=HEADERS)
                if r.status_code == 429:   # mirror's slots full: wait once for a free slot before moving on
                    time.sleep(20)
                    r = requests.post(url, data={"data": query}, timeout=(min(15, read_to), read_to), headers=HEADERS)
                r.raise_for_status()
                els = r.json()["elements"]
                _note(url, True)
                return els
            except Exception as err:  # noqa: BLE001 - retry on any transport/parse error
                last = err
                _note(url, False)
                status = getattr(getattr(err, "response", None), "status_code", None)
                # connect timeout, gateway error or a 200 HTML error page (no JSON); a slow READ keeps the normal retries,
                # since a big tile can time out on a healthy server and fetch_adaptive then splits it
                if isinstance(err, (requests.ConnectTimeout, ValueError)) or status in DEAD_NOW:
                    with _HEALTH_LOCK:   # down or overloaded: skip it for COOLDOWN and go straight to the next endpoint
                        _HEALTH[url] = [DEAD_AFTER, time.time()]
                    print(f"  {label} {url.split('/')[2]} failed ({err}); skipping it for {COOLDOWN // 60} min", file=sys.stderr, flush=True)
                    break
                wait = 8 * (attempt + 1) if attempt + 1 < attempts else 0   # no pause before moving on to the next endpoint
                print(f"  {label} {url.split('/')[2]} attempt {attempt + 1} failed ({err})" + (f"; retry in {wait}s" if wait else ""),
                      file=sys.stderr, flush=True)
                time.sleep(wait)
    raise RuntimeError(f"All Overpass endpoints failed for {label}: {last}")


def _quadrants(b):
    s, w, n, e = b
    ms, mw = round((s + n) / 2, 4), round((w + e) / 2, 4)
    return [(s, w, ms, mw), (s, mw, ms, e), (ms, w, n, mw), (ms, mw, n, e)]


SOURCE = os.environ.get("OSM_SOURCE", "overpass")   # "geofabrik": read the region's .osm.pbf instead (osm_pbf.py; add-region-raw)


def fetch_adaptive(build_query, bbox, label: str, failed: list, depth: int = 0, max_depth: int = 3,
                   match=None, area: str | None = None) -> list[dict]:
    """Run build_query(bbox). If the public servers time out, retry as four smaller tiles (recursively).
    Tiles that still fail at the smallest size are appended to `failed` so the caller can report them.
    With OSM_SOURCE=geofabrik, match(tags, osm_type) (the same tag test as the query) picks the tile's elements from the
    Geofabrik pbf of the area's region(s) instead; a metro area reads its state's file."""
    if SOURCE == "geofabrik":
        import osm_pbf
        return osm_pbf.in_bbox(AREA_REGIONS[area], match, bbox)
    try:
        return run(build_query(bbox), label, attempts=1)
    except RuntimeError:
        if depth >= max_depth:
            failed.append(bbox)
            print(f"  GIVING UP on {bbox} after splitting {depth}x", file=sys.stderr, flush=True)
            return []
        print(f"  {label}: splitting {bbox} into 4", file=sys.stderr, flush=True)
        out: list[dict] = []
        for i, q in enumerate(_quadrants(bbox), 1):
            out += fetch_adaptive(build_query, q, f"{label}.{i}", failed, depth + 1, max_depth)
            time.sleep(1)
        return out


def header(bbox: tuple[float, float, float, float], timeout: int = 300) -> str:
    """Overpass settings line restricting the whole query to a bounding box (south, west, north, east).
    NOTE: we deliberately do NOT use Overpass `area` filters. Some public mirrors silently return zero
    elements for them. We fetch by bbox and clip to the real state border locally (in_region)."""
    s, w, n, e = bbox
    return f"[out:json][timeout:{timeout}][bbox:{s},{w},{n},{e}];"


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
    from shapely.geometry import LineString
    from shapely.ops import linemerge, polygonize, unary_union
    from shapely.prepared import prep

    cfg = REGIONS[region]
    path = Path(cfg["cache"])
    if path.exists():
        poly = wkt.loads(path.read_text(encoding="utf-8"))
    else:
        if not cfg["relation"]:
            raise RuntimeError(f"{region} is a stage-1 region (ADR 0050): no OSM relation ID is recorded yet, so there is no real border. "
                               "Record the ID from the owner's Overpass session in regions.json before any extract.")
        # A mirror can serve a stale copy of the relation (the .fr one returned 248 of Arizona's 255 border ways), so the ways
        # leave a gap and polygonize gives nothing: never cache an empty border, ask the next mirror.
        for url in URLS:
            try:
                rel = run(f"[out:json][timeout:120];rel({cfg['relation']});out geom;", f"{region} border", attempts=1, urls=[url])[0]
            except RuntimeError:   # this mirror is down: ask the next one (run() raises after one URL)
                continue
            lines = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
                     for m in rel["members"] if m["type"] == "way" and m.get("role") == "outer" and m.get("geometry")]
            lines += _gap_closers(linemerge(unary_union(lines)))
            poly = unary_union(list(polygonize(unary_union(lines))))
            if not poly.is_empty:
                break
        else:
            raise RuntimeError(f"No Overpass mirror returned a closed {region} border (relation {cfg['relation']})")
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
        s, w, n, e = cfg["bbox"]
        if s <= lat <= n and w <= lon <= e and in_region(lat, lon, code):
            return code
    return None


class Checkpoint:
    """Per-tile progress file (<out>.progress.jsonl) so a dropped connection or killed run loses at most one tile.

    One JSON line per fully fetched tile. `resume` keeps and reuses the file, `finalize` only reads it, otherwise it starts empty.
    Rows must carry osm_type + osm_id (they are the dedupe key)."""

    def __init__(self, out: str, resume: bool = False, finalize: bool = False):
        self.path = Path(out + ".progress.jsonl")
        self.done: set[int] = set()
        self.seen: dict[tuple, dict] = {}
        if (resume or finalize) and self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                rec = json.loads(line)
                self.done.add(rec["tile"])
                for row in rec["rows"]:
                    self.seen[(row["osm_type"], row["osm_id"])] = row
        elif not finalize:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text("", encoding="utf-8")

    def add(self, tile: int, rows: list[dict]) -> None:
        self.done.add(tile)
        with self.path.open("a", encoding="utf-8") as pf:
            pf.write(json.dumps({"tile": tile, "rows": rows}) + "\n")
