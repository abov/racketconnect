"""Bulk OSM extracts from Geofabrik `.osm.pbf` files, filtered locally with pyosmium (no Overpass).

Public Overpass asks automated/high-volume users to run their own instance (overpass-api.de 502 page, 2026-12-15), so the
state-wide courts / parents / walls extracts read one Geofabrik extract per region instead:

    pbf = osm_pbf.ensure("NV")                       # data/raw/pbf/nv.osm.pbf, downloaded when missing or older than 7 days
    els = osm_pbf.elements(pbf, want, "center")      # Overpass-style dicts: type, id, tags, lat/lon or center or bounds

`want(tags) -> bool` is the tag test the old Overpass query made. Geometry follows Overpass `out center` / `out bb`:
a way's centre is the centre of its nodes' bounding box, a relation's box covers its member nodes and ways (members that
are themselves relations are not followed). The border clip (overpass.keep / region_at) stays the real region filter.
Memory: node locations go to a temp disk index next to the PBF (see _locate), so RAM stays small for any state
(Nevada: ~0.35 GB peak, was 1-2 GB); a large state needs a few GB of free disk while a pass runs (estimate).
"""
from __future__ import annotations

import hashlib
import os
import sys
import time
from pathlib import Path
from typing import Callable, NamedTuple

import requests
from rawdir import raw_dir
from useragent import HEADERS

BASE = os.environ.get("GEOFABRIK_URL", "https://download.geofabrik.de")
MAX_AGE_DAYS = float(os.environ.get("PBF_MAX_AGE_DAYS", "7"))   # Geofabrik rebuilds each extract daily; a week matches `make extract`'s skip
# Download backoff (seconds between tries). add-region-raw runs KS 49804943908 and NE 49817397644 (2026-12-16) lost every OSM
# extract to "[Errno 101] Network is unreachable" on download.geofabrik.de: the workflow's 2 quick tries per extract all fell in
# the same short outage. ~7.5 min of waits covers a blip; a longer outage still fails and is rerun with overture off.
RETRY_WAITS = [int(x) for x in os.environ.get("PBF_RETRY_WAITS", "30,60,120,240").split(",") if x.strip()]
RETRYABLE_STATUS = {429, 500, 502, 503, 504}
PROGRESS_BYTES = 100 * 1024 * 1024   # a download log line every 100 MB


def geofabrik_path(code: str) -> str:
    """Geofabrik path of a region's extract: regions.json `geofabrik` (outside the US), else north-america/us/<name>."""
    import overpass
    cfg = overpass.REGIONS[code]
    return cfg.get("geofabrik") or f"north-america/us/{cfg['name'].replace('_', '-')}"


def pbf_dir() -> Path:
    return raw_dir() / "pbf"   # a subfolder: push_data_bundle only publishes the .csv / .wkt files at the top level


def ensure(code: str, max_age_days: float = MAX_AGE_DAYS) -> Path:
    """The region's PBF on disk, downloaded (md5-checked) when missing or older than max_age_days."""
    dest = pbf_dir() / f"{code.lower()}.osm.pbf"
    if dest.exists() and (time.time() - dest.stat().st_mtime) / 86400 < max_age_days:
        return dest
    url = f"{BASE}/{geofabrik_path(code)}-latest.osm.pbf"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    for attempt, wait in enumerate([*RETRY_WAITS, None], 1):
        try:
            _download(url, tmp)
            break
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as e:
            tmp.unlink(missing_ok=True)
            status = getattr(getattr(e, "response", None), "status_code", None)
            if wait is None or (status is not None and status not in RETRYABLE_STATUS):
                raise
            print(f"  try {attempt} failed ({type(e).__name__}{f' {status}' if status else ''}): retrying in {wait}s", flush=True)
            time.sleep(wait)
    tmp.replace(dest)
    print(f"  {dest.stat().st_size / 1e6:,.0f} MB -> {dest}", flush=True)
    return dest


def _download(url: str, tmp: Path) -> None:
    """One try: stream url to tmp and check it against Geofabrik's .md5 (a mismatch is not retried)."""
    print(f"downloading {url}", flush=True)
    md5 = hashlib.md5()
    start = time.monotonic()
    with requests.get(url, headers=HEADERS, stream=True, timeout=(30, 300)) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length") or 0)
        done, next_report = 0, PROGRESS_BYTES
        with tmp.open("wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
                md5.update(chunk)
                done += len(chunk)
                if done >= next_report:   # progress, so a slow Geofabrik download shows in the log (Quebec run, 2026-12-16)
                    next_report += PROGRESS_BYTES
                    print(f"  {_progress(done, total, start)}", flush=True)
    print(f"  downloaded {_progress(done, total, start)}", flush=True)
    want = requests.get(url + ".md5", headers=HEADERS, timeout=60)
    if want.ok and want.text.split()[0] != md5.hexdigest():
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"{url}: md5 mismatch, download dropped")


def _progress(done: int, total: int, start: float) -> str:
    secs = max(time.monotonic() - start, 0.001)
    of = f" of {total / 1e6:,.0f}" if total else ""
    return f"{done / 1e6:,.0f}{of} MB in {secs:,.0f} s ({done / 1e6 / secs:,.1f} MB/s)"


class Query(NamedTuple):
    """One extract's tag test over a PBF: see elements()."""
    want: Callable[[dict], bool]
    geom: str = "center"
    keys: tuple[str, ...] = ()
    types: str = "nwr"


def elements(pbf: Path, want, geom: str = "center", keys: tuple[str, ...] = (), types: str = "nwr") -> list[dict]:
    """Every element of <types> (n, w, r) whose tags pass want(tags), as Overpass JSON elements.

    geom 'center': nodes get lat/lon, ways and relations 'center'; 'bounds': ways and relations get 'bounds'
    (nodes are skipped, as with Overpass `wr ... out bb`). keys: a cheap C++ pre-filter, the element must carry one of them."""
    return multi_elements(pbf, {"q": Query(want, geom, keys, types)})["q"]


def multi_elements(pbf: Path, queries: dict[str, Query]) -> dict[str, list[dict]]:
    """elements() for several queries in ONE read of the PBF plus ONE node-location pass (_locate), instead of two reads per
    query: courts, parents and walls together read a big state's PBF twice, not six times (extract_osm_all.py)."""
    import osmium
    from osmium.osm import NODE, RELATION, WAY

    t0 = time.monotonic()
    types = "".join(t for t in "nwr" if any(t in q.types for q in queries.values()))
    bits = [b for t, b in (("n", NODE), ("w", WAY), ("r", RELATION)) if t in types]
    mask = bits[0]
    for b in bits[1:]:
        mask |= b
    fp = osmium.FileProcessor(str(pbf), mask)
    if all(q.keys for q in queries.values()):
        fp = fp.with_filter(osmium.filter.KeyFilter(*sorted({k for q in queries.values() for k in q.keys})))
    nodes: dict[str, list] = {name: [] for name in queries}
    ways: dict[str, dict[int, dict]] = {name: {} for name in queries}
    rels: dict[str, dict[int, dict]] = {name: {} for name in queries}
    members: dict[int, list] = {}         # relation id -> [(type, ref), ...]
    for o in fp:   # pass 1: the matching elements (tags, relation members)
        tags = dict(o.tags)
        t = "n" if o.is_node() else "w" if o.is_way() else "r"
        for name, q in queries.items():
            if t not in q.types or (q.keys and not any(k in tags for k in q.keys)) or not q.want(tags):
                continue
            if t == "n":
                if q.geom == "center":
                    nodes[name].append({"type": "node", "id": o.id, "lat": o.location.lat, "lon": o.location.lon, "tags": tags})
            elif t == "w":
                ways[name][o.id] = tags
            else:
                rels[name][o.id] = tags
                members.setdefault(o.id, [(m.type, m.ref) for m in o.members])
    t1 = time.monotonic()

    # pass 2: boxes of the matching ways and the relations' member ways, and the relations' member nodes
    want_ways = {i for w in ways.values() for i in w} | {ref for ms in members.values() for t, ref in ms if t == "w"}
    want_nodes = {ref for ms in members.values() for t, ref in ms if t == "n"}
    way_box, loc = _locate(pbf, want_ways, want_nodes) if want_ways or want_nodes else ({}, {})

    result: dict[str, list[dict]] = {}
    for name, q in queries.items():
        out = list(nodes[name])
        for i, tags in ways[name].items():
            if i in way_box:
                out.append(_el("way", i, tags, way_box[i], q.geom))
        for i, tags in rels[name].items():
            boxes = [way_box[ref] for t, ref in members.get(i, []) if t == "w" and ref in way_box]
            boxes += [loc[ref] * 2 for t, ref in members.get(i, []) if t == "n" and ref in loc]
            if boxes:
                out.append(_el("relation", i, tags, (min(b[0] for b in boxes), min(b[1] for b in boxes),
                                                     max(b[2] for b in boxes), max(b[3] for b in boxes)), q.geom))
        result[name] = out
    counts = ", ".join(f"{name} {len(v):,}" for name, v in result.items())
    print(f"  {pbf.name}: {counts} matching elements (tags {t1 - t0:,.0f} s, locations {time.monotonic() - t1:,.0f} s)",
          file=sys.stderr, flush=True)
    return result


def _locate(pbf: Path, want_ways: set[int], want_nodes: set[int]) -> tuple[dict, dict]:
    """Bounding boxes of want_ways and locations of want_nodes, with node locations in a disk-backed index.

    Memory: osmium.IdTracker (and IdFilter on node ids) allocate dense bitmaps over the node id range, ~1.6 GB whatever the
    state; the default in-memory location index is ~16 bytes a node (GBs for California). Here every node location goes to a
    temp .nodeidx file next to the PBF (sparse_file_array, deleted afterwards) and only way ids are filtered (smaller range).
    Runs in a child process: libosmium never closes that file, and Windows deletes it only after the child exits."""
    import tempfile
    from concurrent.futures import ProcessPoolExecutor
    fd, idx = tempfile.mkstemp(prefix=f"{pbf.stem}.", suffix=".nodeidx", dir=pbf.parent)
    os.close(fd)
    try:
        with ProcessPoolExecutor(max_workers=1) as ex:
            return ex.submit(_locate_child, str(pbf), idx, want_ways, want_nodes).result()
    finally:
        Path(idx).unlink(missing_ok=True)


def _locate_child(pbf: str, idx: str, want_ways: set[int], want_nodes: set[int]) -> tuple[dict, dict]:
    import osmium
    from osmium.osm import NODE, WAY
    store = osmium.index.create_map("sparse_file_array," + idx)
    way_box: dict[int, tuple[float, float, float, float]] = {}
    fp = osmium.FileProcessor(pbf, NODE | WAY).with_locations(store).with_filter(osmium.filter.IdFilter(want_ways))
    for o in fp:   # sorted file: every node location is stored before the first way; nodes sharing a way id pass too
        if o.is_way() and o.id in want_ways:
            pts = [(n.location.lat, n.location.lon) for n in o.nodes if n.location.valid()]
            if pts:
                way_box[o.id] = _box(pts)
    loc = {}
    for i in want_nodes:
        try:
            p = store.get(i)
        except KeyError:
            continue
        if p.valid():
            loc[i] = (p.lat, p.lon)
    return way_box, loc

def _box(pts) -> tuple[float, float, float, float]:
    lats, lons = [p[0] for p in pts], [p[1] for p in pts]
    return min(lats), min(lons), max(lats), max(lons)


def _el(typ: str, i: int, tags: dict, b, geom: str) -> dict:
    s, w, n, e = b
    if geom == "center":
        return {"type": typ, "id": i, "tags": tags, "center": {"lat": round((s + n) / 2, 7), "lon": round((w + e) / 2, 7)}}
    return {"type": typ, "id": i, "tags": tags, "bounds": {"minlat": s, "minlon": w, "maxlat": n, "maxlon": e}}


def area_elements(area: str, want, geom: str = "center", keys: tuple[str, ...] = (), types: str = "nwr") -> list[dict]:
    """elements() over the PBF of every region an --area keeps rows from (a metro: its state's PBF, cut to the metro box)."""
    import overpass
    q = Query(want, geom, tuple(keys), types)
    if (area, q) in _PREFETCHED:   # read already by prefetch() (extract_osm_all.py)
        return _PREFETCHED.pop((area, q))
    out: list[dict] = []
    for code in overpass.AREA_REGIONS[area]:
        out += elements(ensure(code), want, geom, keys, types)
    if area in overpass.BBOXES:
        s, w, n, e = overpass.BBOXES[area]
        out = [el for el in out if s <= _point(el)[0] <= n and w <= _point(el)[1] <= e]
    return out


_PREFETCHED: dict[tuple[str, Query], list[dict]] = {}


def prefetch(area: str, queries: list[Query]) -> None:
    """Run several area_elements() queries in one read per PBF (multi_elements) and keep the results, so each extract
    script's own area_elements() call returns them without reading the PBF again."""
    import overpass
    named = {str(i): q for i, q in enumerate(queries)}
    got: dict[str, list[dict]] = {name: [] for name in named}
    for code in overpass.AREA_REGIONS[area]:
        for name, els in multi_elements(ensure(code), named).items():
            got[name] += els
    for name, q in named.items():
        out = got[name]
        if area in overpass.BBOXES:
            s, w, n, e = overpass.BBOXES[area]
            out = [el for el in out if s <= _point(el)[0] <= n and w <= _point(el)[1] <= e]
        _PREFETCHED[(area, q)] = out


def _point(el: dict) -> tuple[float, float]:
    if "lat" in el:
        return el["lat"], el["lon"]
    if "center" in el:
        return el["center"]["lat"], el["center"]["lon"]
    b = el["bounds"]
    return (b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2
