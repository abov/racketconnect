"""Subregion (Mexican federal entity, Icelandic landshluti, Brazilian or Indian state) for every pin of a country region, by boundary lookup (ADR 0034, 0055, 0071).

For each pin with region MX, find the Overture municipio (raw.census_boundaries, kind `county`, state_fips = ISO 3166-2 code such as
MX-BCN) whose land polygon contains it; a pin just off the simplified coast takes the nearest municipio within about 5 km. Results go
to transform/seeds/venue_subregion.csv (one row per pin, lat/lon = the pin looked up), so the dbt model needs no spatial SQL and CI
needs no boundary data. `core.dim_venue.subregion` reads it, and only while the pin is still where it was looked up.

    python ingestion/subregion_from_boundaries.py [--region MX|IS|BR|IU]

Iceland (IS, ADR 0055), Brazil (BR, ADR 0071; codes BR-SP ...) and India (IU, ADR 0071; codes IN-MH ..., the region code is IU, the Overture country is IN): the shapes are Overture divisions `region` land polygons (IS-1 to IS-8, BR-AC to BR-TO, IN-AN to IN-WB) read from S3 (needs network, ~20 s); rows of other regions in the seed are left alone.

Needs a built racketconnect.duckdb with raw.census_boundaries loaded (`make load` appends census_boundaries_mx.csv) and DuckDB's spatial
extension. Nothing runs it automatically: run it after adding or moving Mexican pins and after every Mexican extract, then rebuild.
Rows of unchanged pins are kept as they are. Nothing is downloaded. Seeds keep CRLF.
"""
from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path

import duckdb
from dbfile import db_path
from region_lookup import region_arg
from extract_overture_places import BUCKET, latest_release, overture_connection

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "transform" / "seeds" / "venue_subregion.csv"
FIELDS = ["venue_id", "lat", "lon", "subregion", "source", "checked_on"]
NEAR_DEG = 0.05   # ~5 km: the municipio shapes are simplified land polygons, so a shore pin can fall just outside every one
SAME_DEG = 0.0003  # dim_venue reads a row only while the pin is this close to where it was looked up
SOURCE = "Overture Maps divisions municipio boundary (CDLA-Permissive)"   # Iceland rows: "... region boundary"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", default="MX", type=region_arg, choices=["MX", "IS", "BR", "IU"], help="MX, IS, BR or India (IU, id IN, name india)")
    region = ap.parse_args().region
    # region code in dim_venue -> Overture country and ISO 3166-2 prefix (IU is India's region code; its entities are IN-*)
    country, prefix = {"IU": ("IN", "IN"), "MX": ("MX", "MX"), "IS": ("IS", "IS"), "BR": ("BR", "BR")}[region]
    con = duckdb.connect(str(db_path()), read_only=True)
    try:
        con.execute("load spatial")
    except duckdb.Error:
        con.execute("install spatial")
        con.execute("load spatial")
    pins = con.execute("select venue_id, lat, lon from core.dim_venue where region = ? and lat is not null and lon is not null", [region]).fetchall()
    print(f"{len(pins)} {region} pins")
    if not pins:
        return
    con.execute("create temp table pin as select * from (values " + ",".join("(?, ?, ?)" for _ in pins) + ") t(venue_id, lat, lon)",
                [x for p in pins for x in p])
    con.execute("create temp table pin_geom as select *, st_point(lon, lat) as g from pin")
    if region == "MX":
        con.execute("""create temp table shape as select state_fips as subregion, st_geomfromtext(wkt) as geom
                       from raw.census_boundaries where kind = 'county' and state_fips like 'MX-%'""")
    else:   # Iceland (8 landshlutar), Brazil (27 states, BR-SP ...) and India (36 states and UTs, IN-MH ...): Overture divisions `region` polygons (CDLA-Permissive), the same polygons the outline layer was built from
        oc = overture_connection()
        oc.execute("load spatial")
        rows = oc.execute(f"""select region, st_astext(geometry) from read_parquet('s3://{BUCKET}/release/{latest_release()}/theme=divisions/type=division_area/*', hive_partitioning=1)
                              where country = '{country}' and subtype = 'region' and class = 'land' and region is not null""").fetchall()
        con.execute("create temp table shape(subregion varchar, geom geometry)")
        for sub, wkt_ in rows:
            con.execute("insert into shape values (?, st_geomfromtext(?))", [sub, wkt_])
    if not con.execute("select count(*) from shape").fetchone()[0]:
        raise SystemExit(f"no {region} subregion shapes: MX needs extract_overture_boundaries.py then load_raw.py; IS reads Overture over the network")
    found = dict(con.execute("select p.venue_id, any_value(s.subregion) from pin_geom p join shape s on st_contains(s.geom, p.g) group by 1").fetchall())
    near = {}
    for vid, sub in con.execute(
        f"""select venue_id, arg_min(subregion, d) from (
                select p.venue_id, s.subregion, st_distance(s.geom, p.g) as d
                from pin_geom p join shape s on st_dwithin(s.geom, p.g, {NEAR_DEG})) group by venue_id"""
    ).fetchall():
        if vid not in found:
            near[vid] = sub
    today = date.today().isoformat()
    with SEED.open(newline="", encoding="utf-8") as f:
        all_old = {r["venue_id"]: r for r in csv.DictReader(f)}
    # rows of other regions (another subregion prefix, MX-, IS-, BR- or IN-) are left alone; rows of this region whose pin is gone drop out
    others = {k: r for k, r in all_old.items() if not r["subregion"].startswith(prefix + "-")}
    old = {k: r for k, r in all_old.items() if k not in others}
    rows = []
    kept = 0
    for vid, lat, lon in pins:
        sub = found.get(vid) or near.get(vid)
        if not sub:
            continue
        prev = old.get(vid)
        # an unchanged pin keeps its row (and checked_on): same entity, still within the distance dim_venue accepts
        if prev and prev["subregion"] == sub and abs(lat - float(prev["lat"])) < SAME_DEG and abs(lon - float(prev["lon"])) < SAME_DEG:
            rows.append(prev)
            kept += 1
            continue
        rows.append({"venue_id": vid, "lat": round(lat, 6), "lon": round(lon, 6), "subregion": sub,
                     "source": (SOURCE if region == "MX" else SOURCE.replace("municipio", "region")) + (", nearest shape (pin just off the simplified coast)" if vid in near else ""), "checked_on": today})
    print(f"rows kept unchanged {kept}, new or changed {len(rows) - kept}, dropped (pin gone) {len(old.keys() - {r['venue_id'] for r in rows})}")
    with SEED.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\r\n")
        w.writeheader()
        w.writerows(sorted(rows + list(others.values()), key=lambda r: r["venue_id"]))
    print(f"inside a shape {len(found)}, nearest shape {len(near)}, none {len(pins) - len(rows)} -> {SEED}")


if __name__ == "__main__":
    main()
