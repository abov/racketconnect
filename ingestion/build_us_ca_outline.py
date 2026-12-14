"""Build app/data/us_ca_outline.json: a light line around every US state (and DC) and Canadian province or territory that is not a covered region yet.

    python ingestion/build_us_ca_outline.py                  # newest Overture release
    python ingestion/build_us_ca_outline.py --release 2026-11-18.0

The covered regions (ingestion/regions.json) keep their stronger line in state_outline.json; this file draws the rest of the two countries
so the map shows where each state and province ends before it is covered. Source: Overture divisions `division_area`, subtype `region`,
class `land` (CDLA-Permissive, the same bucket as build_mx_state_outline.py). Simplified to about 0.03 degrees (3 km), islands under about
200 km2 dropped (0.1 degrees and 0.3 deg2 north of 55 N), rounded to 2 decimals. Each feature has `name` and `code` (ISO 3166-2, e.g. US-NY, CA-ON). Needs DuckDB's spatial extension
and network access (range reads of the public bucket; no API key). The script clears AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY itself:
the cloud sandbox's proxy injects placeholders the public bucket rejects with 403.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import duckdb
from shapely import wkt
from shapely.geometry import MultiPolygon, mapping

from extract_overture_places import BUCKET, latest_release
from overpass import REGIONS

OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "us_ca_outline.json"
SIMPLIFY_DEG = 0.03   # about 3 km: the line is light and drawn under the pins
MIN_AREA_DEG2 = 0.02  # about 200 km2
NORTH_LAT = 55        # regions whose centre is north of this draw coarser: Nunavut, the Northwest Territories, Yukon, Alaska, Quebec and Labrador
NORTH_SIMPLIFY_DEG = 0.1
NORTH_MIN_AREA_DEG2 = 0.3   # drops the Arctic archipelago's small islands; a light line does not need them (Nunavut alone was 128 KB at 3 km)
EXPECT = {"US": 51, "CA": 13}   # 50 states + DC; 10 provinces + 3 territories (before the covered ones are left out)
NAMES = {"CA-NU": "Nunavut", "CA-QC": "Quebec"}   # Overture's primary names are syllabics / accented; the app writes plain English


def rnd(c):
    return [round(c[0], 2), round(c[1], 2)] if isinstance(c[0], (int, float)) else [rnd(x) for x in c]


def covered() -> set[str]:
    """ISO 3166-2 codes of the regions in regions.json that are US states or Canadian provinces (they have their own line)."""
    out = set()
    for code, cfg in REGIONS.items():
        country = cfg.get("country", "US")
        if code != "MX":
            out.add(f"{country}-{code}")
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default=None)
    args = ap.parse_args()
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):   # the cloud sandbox injects placeholders the public bucket rejects (403); read it anonymously
        os.environ.pop(k, None)
    release = args.release or latest_release()
    con = duckdb.connect()
    con.execute("install httpfs; load httpfs; set s3_region='us-west-2';")
    try:
        con.execute("load spatial")
    except duckdb.Error:
        con.execute("install spatial")
        con.execute("load spatial")
    path = f"s3://{BUCKET}/release/{release}/theme=divisions/type=division_area/*"
    rows = con.execute(f"""
        select country, region, names.primary, st_astext(geometry)
        from read_parquet('{path}', hive_partitioning=1)
        where country in ('US', 'CA') and subtype = 'region' and class = 'land' and region is not null
        order by region""").fetchall()
    have = covered()
    seen = {"US": set(), "CA": set()}
    feats = []
    for country, code, name, w in rows:
        seen[country].add(code)
        if code in have:
            continue
        g = wkt.loads(w)
        north = g.centroid.y >= NORTH_LAT
        tol, min_area = (NORTH_SIMPLIFY_DEG, NORTH_MIN_AREA_DEG2) if north else (SIMPLIFY_DEG, MIN_AREA_DEG2)
        if g.geom_type == "MultiPolygon":   # drop specks (small islands): a light line does not need them
            keep = [p for p in g.geoms if p.area >= min_area]
            g = MultiPolygon(keep or [max(g.geoms, key=lambda p: p.area)])
        geom = mapping(g.simplify(tol, preserve_topology=True))
        feats.append({"type": "Feature", "properties": {"name": NAMES.get(code, name), "code": code},
                      "geometry": {"type": geom["type"], "coordinates": rnd(geom["coordinates"])}})
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Overture {release}: {len(feats)} outlines -> {OUT} ({OUT.stat().st_size / 1024:.1f} KB)")
    for country, n in EXPECT.items():
        if len(seen[country]) != n:
            print(f"WARNING: expected {n} {country} regions, got {len(seen[country])}: {sorted(seen[country])}")


if __name__ == "__main__":
    main()
