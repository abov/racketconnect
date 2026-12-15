"""OSM from a Geofabrik .osm.pbf instead of the public Overpass servers (OSM_SOURCE=geofabrik).

add-region-raw sets it: from GitHub Actions every Overpass mirror failed on 2026-12-15 (429 / 502 / 504 / Errno 101,
runs 49606785747, 49626215328, 49651819355). The extract scripts keep their tiles, checkpoints and CSVs:
overpass.fetch_adaptive hands each tile the elements of the region's pbf that pass the script's `match(tags, osm_type)`,
shaped like Overpass `out center tags bb` JSON (center / bounds = bounding-box centre / box, as Overpass computes them).

Download: https://download.geofabrik.de (public, no key, daily), project User-Agent, md5 checked, cached in data/osm_pbf/
for a day. Reading needs pyosmium (`pip install osmium`; not in requirements.txt, the Overpass path does not use it).
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path

import requests
from useragent import HEADERS

BASE = "https://download.geofabrik.de/"
CACHE = Path(__file__).resolve().parent.parent / "data" / "osm_pbf"
_ELEMENTS: dict = {}   # (region code, match function) -> list of Overpass-shaped elements
_LOCK = threading.Lock()   # the scripts fetch tiles in threads: parse the pbf once, not once per thread


def pbf_path(code: str) -> str:
    """Geofabrik path of a region: regions.json "geofabrik" if set, else north-america/us/<state-name>."""
    import overpass
    c = overpass._CFG["regions"][code]
    return c.get("geofabrik") or "north-america/us/" + c["name"].replace("_", "-")


def download(code: str, max_age_hours: float = 20) -> Path:
    url = BASE + pbf_path(code) + "-latest.osm.pbf"
    out = CACHE / (code.lower() + ".osm.pbf")
    if out.exists() and time.time() - out.stat().st_mtime < max_age_hours * 3600:
        return out
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".part")
    for attempt in range(1, 5):
        try:
            md5 = requests.get(url + ".md5", headers=HEADERS, timeout=60)
            md5.raise_for_status()
            want, h = md5.text.split()[0], hashlib.md5()
            with requests.get(url, headers=HEADERS, stream=True, timeout=120) as r:
                r.raise_for_status()
                with tmp.open("wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
                        h.update(chunk)
            if h.hexdigest() != want:
                raise RuntimeError(f"md5 mismatch for {url}")
            tmp.replace(out)
            print(f"downloaded {url} ({out.stat().st_size / 1e6:,.0f} MB)", flush=True)
            return out
        except (requests.RequestException, RuntimeError) as e:
            print(f"  geofabrik attempt {attempt} failed: {e}", flush=True)
            time.sleep(30 * attempt)
    raise RuntimeError(f"could not download {url}")


def _box(locs):
    lats = [p[0] for p in locs]
    lons = [p[1] for p in locs]
    return {"minlat": min(lats), "minlon": min(lons), "maxlat": max(lats), "maxlon": max(lons)}


def _shape(osm_type: str, osm_id: int, tags: dict, box: dict | None, point=None) -> dict:
    el = {"type": osm_type, "id": osm_id, "tags": tags}
    if point:
        el["lat"], el["lon"] = point
    elif box:
        el["bounds"] = box
        el["center"] = {"lat": round((box["minlat"] + box["maxlat"]) / 2, 7), "lon": round((box["minlon"] + box["maxlon"]) / 2, 7)}
    return el


def load(code: str, match) -> list[dict]:
    """Every node, way and relation of the region's pbf that passes match(tags, osm_type), Overpass-shaped.
    Two passes: matched nodes and ways (way box from its node locations), then the member ways of matched relations."""
    with _LOCK:
        key = (code, match)
        if key not in _ELEMENTS:
            _ELEMENTS[key] = _read(code, match)
        return _ELEMENTS[key]


def _read(code: str, match) -> list[dict]:
    import osmium
    path = str(download(code))
    t0 = time.time()
    out, rels, member_ways = [], [], set()
    fp = osmium.FileProcessor(path).with_locations("flex_mem")
    fp = fp.with_filter(osmium.filter.KeyFilter("sport", "leisure", "club", "landuse", "amenity", "tourism", "tennis"))
    for o in fp:
        tags = {t.k: t.v for t in o.tags}
        if o.is_node():
            if match(tags, "node") and o.location.valid():
                out.append(_shape("node", o.id, tags, None, (o.location.lat, o.location.lon)))
        elif o.is_way():
            if match(tags, "way"):
                locs = [(n.lat, n.lon) for n in o.nodes if n.location.valid()]
                if locs:
                    out.append(_shape("way", o.id, tags, _box(locs)))
        elif o.is_relation() and match(tags, "relation"):
            ways = [m.ref for m in o.members if m.type == "w"]
            rels.append((o.id, tags, ways))
            member_ways.update(ways)
    if rels:
        boxes = {}
        fp = osmium.FileProcessor(path, osmium.osm.NODE | osmium.osm.WAY).with_locations("flex_mem")
        fp = fp.with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.IdFilter(member_ways))
        for w in fp:
            locs = [(n.lat, n.lon) for n in w.nodes if n.location.valid()]
            if locs:
                boxes[w.id] = _box(locs)
        for rid, tags, ways in rels:
            bs = [boxes[w] for w in ways if w in boxes]
            if bs:
                out.append(_shape("relation", rid, tags, {
                    "minlat": min(b["minlat"] for b in bs), "minlon": min(b["minlon"] for b in bs),
                    "maxlat": max(b["maxlat"] for b in bs), "maxlon": max(b["maxlon"] for b in bs)}))
    print(f"{code} pbf: {len(out):,} matching elements ({len(rels)} relations) in {time.time() - t0:,.0f} s", flush=True)
    return out


def in_bbox(codes, match, bbox) -> list[dict]:
    """The elements of a tile: point or box centre inside (south, west, north, east); the scripts de-duplicate by id."""
    s, w, n, e = bbox
    res = []
    for code in codes:
        for el in load(code, match):
            p = el["center"] if "center" in el else el
            if s <= p["lat"] <= n and w <= p["lon"] <= e:
                res.append(el)
    return res


if __name__ == "__main__":   # python ingestion/osm_pbf.py UT: download only, print the path
    import sys
    print(json.dumps(str(download(sys.argv[1].upper()))))
