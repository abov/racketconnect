"""Build app/data/br_state_outline.json: a light line around each of Brazil's 27 federative units (26 states + the Federal District).

    python ingestion/build_br_state_outline.py                  # newest Overture release
    python ingestion/build_br_state_outline.py --release 2026-11-18.0

Same source and method as build_is_gl_outline.py (Overture divisions `division_area`, subtype `region`, class `land`, simplified to about
0.05 degrees, small islands dropped). Each feature has `name` and `code` (ISO 3166-2, e.g. BR-SP). Needs DuckDB's spatial extension and network access.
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

OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "br_state_outline.json"
SIMPLIFY_DEG = 0.05    # about 5 km
MIN_AREA_DEG2 = 0.05    # drops tiny islands
EXPECT = 27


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
        where country = 'BR' and subtype = 'region' and class = 'land'
          and region is not null
        order by country, region""").fetchall()
    feats = []
    for country, code, name, w in rows:
        g = wkt.loads(w)
        if g.geom_type == "MultiPolygon":
            keep = [p for p in g.geoms if p.area >= MIN_AREA_DEG2]
            g = MultiPolygon(keep or [max(g.geoms, key=lambda p: p.area)])
        geom = mapping(g.simplify(SIMPLIFY_DEG, preserve_topology=True))
        feats.append({"type": "Feature", "properties": {"name": name, "code": code},
                      "geometry": {"type": geom["type"], "coordinates": rnd(geom["coordinates"])}})
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Overture {release}: {len(feats)} outlines -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")
    if len(feats) != EXPECT:
        print(f"WARNING: expected {EXPECT} units, got {len(feats)}: {sorted(f['properties']['code'] for f in feats)}")

if __name__ == "__main__":
    main()
