"""Build app/data/is_gl_outline.json: a light line around each of Iceland's 8 regions and Greenland's 5 municipalities (13 features; Greenland's 5 are dropped once `GL` is in regions.json, which draws its own country line, ADR 0054).

    python ingestion/build_is_gl_outline.py                  # newest Overture release
    python ingestion/build_is_gl_outline.py --release 2026-11-18.0

Outline only (docs/greenland_iceland_plan.md, step 1): no pins, no region in regions.json. Source: Overture divisions `division_area`,
subtype `region`, class `land` (CDLA-Permissive, same bucket as build_us_ca_outline.py). Each feature has `name` and `code` (ISO 3166-2, e.g.
IS-1, GL-SM). Iceland keeps every island (Westman Islands, Grimsey) and is simplified to about 0.02 degrees (2 km); Greenland is simplified to
0.1 degrees with islands under 0.3 deg2 dropped (as for Nunavut) so the file stays small. Pituffik (the US Space Force base) has no ISO code
in Overture and is dropped. Needs DuckDB's spatial extension and network access (range reads of the public bucket; no API key).
(`overture_connection` clears the cloud sandbox's placeholder AWS keys, which the public bucket rejects with 403.)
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
IS_SIMPLIFY_DEG = 0.02    # about 2 km; no islands dropped (Westman Islands, Grimsey stay)
GL_SIMPLIFY_DEG = 0.1     # like Nunavut: Greenland alone would pass 50 KB at the finer tolerance
GL_MIN_AREA_DEG2 = 0.3    # drops Greenland's small islands; a light line does not need them
COVERED = {cfg["country"] for cfg in REGIONS.values()}   # a country that joined regions.json (GL, 2026-12-15) has its own line in state_outline.json: its municipality lines are dropped here
EXPECT = {c: n for c, n in {"IS": 8, "GL": 5}.items() if c not in COVERED}


def rnd(c):
    return [round(c[0], 2), round(c[1], 2)] if isinstance(c[0], (int, float)) else [rnd(x) for x in c]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default=None)
    args = ap.parse_args()
    if not EXPECT:
        sys.exit("both Iceland and Greenland are covered regions: no outline file is needed")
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
        where country in ({', '.join(repr(c) for c in EXPECT)}) and subtype = 'region' and class = 'land'
          and region is not null   -- Pituffik (US base) has no ISO code: dropped
        order by country, region""").fetchall()
    feats = []
    for country, code, name, w in rows:
        g = wkt.loads(w)
        if country == "GL":
            tol = GL_SIMPLIFY_DEG
            if g.geom_type == "MultiPolygon":
                keep = [p for p in g.geoms if p.area >= GL_MIN_AREA_DEG2]
                g = MultiPolygon(keep or [max(g.geoms, key=lambda p: p.area)])
        else:
            tol = IS_SIMPLIFY_DEG
        geom = mapping(g.simplify(tol, preserve_topology=True))
        feats.append({"type": "Feature", "properties": {"name": name, "code": code},
                      "geometry": {"type": geom["type"], "coordinates": rnd(geom["coordinates"])}})
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Overture {release}: {len(feats)} outlines -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")
    for country, n in EXPECT.items():
        have = [f["properties"]["code"] for f in feats if f["properties"]["code"].startswith(country)]
        if len(have) != n:
            print(f"WARNING: expected {n} {country} regions, got {len(have)}: {sorted(have)}")


if __name__ == "__main__":
    main()
