"""Build one region's border polygon from its OSM relation (regions.json `relation`) on the OSM REST API, for regions with no Census FIPS.

    python ingestion/osm_border.py --region GL            # writes data/raw/<cache> (gl_border.wkt)
    python ingestion/osm_border.py --region IS --out-dir DIR

One request to api.openstreetmap.org (/api/0.6/relation/<id>/full; works when the Overpass mirrors are down): the outer ways are merged
and polygonized, inner rings cut out. Used by `.github/workflows/add-border.yml`, which pushes the file to the raw-data release.
"""
from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import requests
from shapely.geometry import LineString
from shapely.ops import linemerge, polygonize, unary_union

from overpass import REGIONS, _gap_closers
from rawdir import raw_dir
from region_lookup import region_arg
from useragent import HEADERS


def border(relation: int):
    r = requests.get(f"https://api.openstreetmap.org/api/0.6/relation/{relation}/full", headers=HEADERS, timeout=600)
    r.raise_for_status()
    x = ET.fromstring(r.content)
    nodes = {n.get("id"): (float(n.get("lon")), float(n.get("lat"))) for n in x.iter("node")}
    ways = {w.get("id"): [nodes[nd.get("ref")] for nd in w.iter("nd")] for w in x.iter("way")}
    rel = next(e for e in x.iter("relation") if e.get("id") == str(relation))

    def rings(role: str):
        ls = [LineString(ways[m.get("ref")]) for m in rel.iter("member")
              if m.get("type") == "way" and m.get("role") == role and m.get("ref") in ways]
        if not ls:
            return None
        merged = linemerge(ls)
        return unary_union(list(polygonize(unary_union([merged, *_gap_closers(merged)]))))   # Mexico's 17 m gap near the Rio Grande

    g, inner = rings("outer"), rings("inner")
    if g is None or g.is_empty:
        sys.exit(f"relation {relation}: no closed outer ring")
    return g.difference(inner) if inner is not None and not inner.is_empty else g


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", required=True, type=region_arg, help="stored key, id or name (QC, CA-QC, quebec); see ingestion/region_lookup.py")
    ap.add_argument("--out-dir", default=None, help="default: the raw data folder")
    a = ap.parse_args()
    cfg = REGIONS[a.region.upper()]
    if not cfg.get("relation"):
        sys.exit(f"{a.region}: no OSM relation in regions.json")
    g = border(int(cfg["relation"]))
    from shapely.geometry import box
    from shapely.ops import unary_union
    boxes = unary_union([box(w, s, e, n) for s, w, n, e in cfg["bboxes"]])   # one or more boxes (Alaska has two, ADR 0050 multi-box)
    if not boxes.buffer(1).contains(g):
        sys.exit(f"{a.region}: border bounds {g.bounds} fall outside the regions.json bbox {cfg['bboxes']}")
    out = Path(a.out_dir) if a.out_dir else raw_dir()
    out.mkdir(parents=True, exist_ok=True)
    dest = out / Path(cfg["cache"]).name
    dest.write_text(g.wkt, encoding="utf-8")
    print("wrote", dest, g.geom_type, g.bounds)


if __name__ == "__main__":
    main()
