"""Build app/data/is_gl_outline.json: a light line around Iceland's 8 regions and Greenland's 5 municipalities that are not a covered region yet.

    python ingestion/build_is_gl_outline.py                  # newest Overture release
    python ingestion/build_is_gl_outline.py --release 2026-11-18.0

Sibling of build_us_ca_outline.py (same source, style and rules; plan and reasons: docs/greenland_iceland_plan.md). Source: Overture divisions
`division_area`, subtype `region`, class `land` (CDLA-Permissive). Each feature has `name` (Overture's primary name: Icelandic or Greenlandic) and
`code` (ISO 3166-2: IS-1 to IS-8, GL-AV, GL-KU, GL-QE, GL-QT, GL-SM). Pituffik (the US Space Force base, no ISO code) is dropped. When `GL` or `IS`
joins regions.json its features are left out (the covered region draws its own line), so rerun this script then; `ci/check_regions.py` checks the count.
Needs DuckDB's spatial extension and network access (range reads of the public bucket; no API key).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import duckdb
from shapely import wkt
from shapely.geometry import MultiPolygon, mapping

from extract_overture_places import BUCKET, latest_release, overture_connection
from overpass import REGIONS

OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "is_gl_outline.json"
# Greenland is huge and ragged: a coarse line (like Nunavut in us_ca_outline) and no small islands. Iceland keeps its island groups (Westman Islands, Grimsey).
SIMPLIFY_DEG = {"IS": 0.01, "GL": 0.1}
MIN_AREA_DEG2 = {"IS": 0.0003, "GL": 0.3}
EXPECT = {"IS": 8, "GL": 5}


def rnd(c):
    return [round(c[0], 2), round(c[1], 2)] if isinstance(c[0], (int, float)) else [rnd(x) for x in c]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default=None)
    args = ap.parse_args()
    release = args.release or latest_release()
    con = overture_connection()
    try:
        con.execute("load spatial")
    except duckdb.Error:
        con.execute("install spatial")
        con.execute("load spatial")
    path = f"s3://{BUCKET}/release/{release}/theme=divisions/type=division_area/*"
    rows = con.execute(f"""
        select country, region, names.primary, st_astext(geometry)
        from read_parquet('{path}', hive_partitioning=1)
        where country in ('IS', 'GL') and subtype = 'region' and class = 'land' and region is not null
        order by region""").fetchall()
    have = set(REGIONS) & set(EXPECT)   # a covered country draws its own line
    seen = {c: set() for c in EXPECT}
    feats = []
    for country, code, name, w in rows:
        seen[country].add(code)
        if country in have:
            continue
        g = wkt.loads(w)
        if g.geom_type == "MultiPolygon":   # drop specks (small islands) the light line does not need
            keep = [p for p in g.geoms if p.area >= MIN_AREA_DEG2[country]]
            g = MultiPolygon(keep or [max(g.geoms, key=lambda p: p.area)])
        geom = mapping(g.simplify(SIMPLIFY_DEG[country], preserve_topology=True))
        feats.append({"type": "Feature", "properties": {"name": name, "code": code},
                      "geometry": {"type": geom["type"], "coordinates": rnd(geom["coordinates"])}})
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Overture {release}: {len(feats)} outlines -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")
    for country, n in EXPECT.items():
        if len(seen[country]) != n:
            print(f"WARNING: expected {n} {country} regions, got {len(seen[country])}: {sorted(seen[country])}")


if __name__ == "__main__":
    main()
