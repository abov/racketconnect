"""Build app/data/places.json: every Census place in the covered US regions (ingestion/regions.json), plus Mexican boundary names, (city, town or CDP) as [name, state, lat, lon], so the map search can centre on a city that has no venue pins yet.

Source: US Census Bureau 2023 Gazetteer, places file (public domain), downloaded to a temp folder and deleted:
https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_Gaz_place_national.zip

    python ingestion/build_places_lookup.py

The Gazetteer names carry a legal suffix ("Truckee town", "Fresno city", "Alpine CDP"); it is dropped. The point is the Census internal point (INTPTLAT/INTPTLONG), not a city hall.
Mexico (ADR 0034): `python ingestion/build_places_lookup.py --mx` (offline) replaces the MX rows with the border-pilot cities below, each a city-centre point that must fall inside the Overture
municipio or locality of the same name in census_boundaries_mx.csv in the shared raw folder (a municipio's own centroid is far from its city: Tijuana's is 20 km south). A plain run keeps the MX rows.
British Columbia (ADR 0042): `--ca` (offline) replaces the BC rows with the Overture localities of census_boundaries_ca.csv (`extract_overture_boundaries.py --country CA`); a plain run keeps them.
Ontario and Quebec from Overture (ADR 0060, 0057): `--ca-divisions` (needs network, ~1 min, same S3 access as the places extract) replaces the ON and QC rows with the Overture `locality` divisions of each province (Toronto, Montreal, Ottawa ...); `--ca` still replaces QC from census_boundaries_ca.csv.
Output: app/data/places.json, a JSON list sorted by name (about 70 KB), lazy-loaded by app/index.html only when a typed city matches no venue. Needs network access; run it rarely (the Gazetteer changes once a year).
"""
from __future__ import annotations

import csv
import io
import json
import re
import sys
import zipfile
from pathlib import Path

import requests

import rawdir
from overpass import REGIONS
from useragent import HEADERS as UA

URL = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/2023_Gazetteer/2023_Gaz_place_national.zip"
STATES = set(REGIONS)  # region codes from ingestion/regions.json
SUFFIX = re.compile(r"\s+(city|town|village|borough|municipality|CDP|city and borough|urban county|consolidated government \(balance\)|metropolitan government \(balance\)|unified government \(balance\))$", re.I)
OUT = Path(__file__).resolve().parent.parent / "app" / "data" / "places.json"
# Border-pilot cities (docs/decisions/0034-mexico-scope.md): (display name, boundary name in the Overture file, city-centre lat, lon). Only the pilot's: other Mexican cities stay out until their metro starts.
MX_CITIES = [("Tijuana", "Tijuana", 32.515, -117.038), ("Tecate", "Tecate", 32.572, -116.626), ("Playas de Rosarito", "Playas de Rosarito", 32.361, -117.057),
             ("Rosarito", "Playas de Rosarito", 32.361, -117.057), ("Mexicali", "Mexicali", 32.624, -115.452), ("Ensenada", "Ensenada", 31.867, -116.596),
             ("Hermosillo", "Hermosillo", 29.073, -110.956), ("Nogales", "Nogales", 31.309, -110.946), ("San Luis Río Colorado", "San Luis Río Colorado", 32.456, -114.772)]


def mx_places() -> list:
    """The pilot cities as [name, "MX", lat, lon]; stops if a point is not inside the named Overture municipio or locality (spatial extension of DuckDB)."""
    import duckdb
    con = duckdb.connect()
    try:
        con.execute("load spatial")
    except duckdb.Error:
        con.execute("install spatial")
        con.execute("load spatial")
    con.execute("create table b as select name, st_geomfromtext(wkt) g from read_csv(?) where state_fips like 'MX-%'", [str(rawdir.raw_dir() / "census_boundaries_mx.csv").replace("\\", "/")])
    out = []
    for name, shape, lat, lon in MX_CITIES:
        if not con.execute("select count(*) from b where name = ? and st_contains(g, st_point(?, ?))", [shape, lon, lat]).fetchone()[0]:
            raise SystemExit(f"{name}: ({lat}, {lon}) is not inside the Overture shape '{shape}'")
        out.append([name, "MX", lat, lon])
    return out


def is_places() -> list:
    """Iceland (ADR 0055): every Overture `locality` division as [name, "IS", lat, lon] (the division's own point; needs network, ~20 s, same S3 access as the places extract)."""
    import duckdb
    from extract_overture_places import BUCKET, latest_release, overture_connection
    con = overture_connection()
    con.execute("load spatial")
    rows = con.execute(f"""select names.primary, round(st_y(geometry), 3), round(st_x(geometry), 3)
        from read_parquet('s3://{BUCKET}/release/{latest_release()}/theme=divisions/type=division/*', hive_partitioning=1)
        where country = 'IS' and subtype = 'locality' and names.primary is not null order by population desc nulls last, 1""").fetchall()
    seen, out = set(), []
    for name, lat, lon in rows:
        if name not in seen:   # one row per name (the most populous wins)
            seen.add(name)
            out.append([name, "IS", lat, lon])
    return out


def ca_division_places(prov: str) -> list:
    """Canada from Overture divisions: every `locality` of one province as [name, prov, lat, lon] (the division's own point; the most populous wins a shared name)."""
    from extract_overture_places import BUCKET, latest_release, overture_connection
    con = overture_connection()
    con.execute("install spatial; load spatial")
    rows = con.execute(f"""select names.primary, round(st_y(geometry), 3), round(st_x(geometry), 3)
        from read_parquet('s3://{BUCKET}/release/{latest_release()}/theme=divisions/type=division/*', hive_partitioning=1)
        where country = 'CA' and region = ? and subtype = 'locality' and names.primary is not null order by population desc nulls last, 1""", [f"CA-{prov}"]).fetchall()
    if not rows:
        raise SystemExit(f"no {prov} localities in the Overture divisions")
    seen, out = set(), []
    for name, lat, lon in rows:
        if name.lower() not in seen:
            seen.add(name.lower())
            out.append([name, prov, lat, lon])
    return out


def ca_places(prov: str) -> list:
    """Canada (BC ADR 0042, QC ADR 0057): every Overture locality of one province in census_boundaries_ca.csv as [name, prov, lat, lon], the point being inside the polygon (offline, spatial extension)."""
    import duckdb
    con = duckdb.connect()
    try:
        con.execute("load spatial")
    except duckdb.Error:
        con.execute("install spatial")
        con.execute("load spatial")
    rows = con.execute("""select name, round(st_y(st_pointonsurface(st_geomfromtext(wkt))), 3), round(st_x(st_pointonsurface(st_geomfromtext(wkt))), 3)
                          from read_csv(?) where state_fips = ? and kind = 'place' order by name""", [str(rawdir.raw_dir() / "census_boundaries_ca.csv").replace("\\", "/"), f"CA-{prov}"]).fetchall()
    if not rows:
        raise SystemExit(f"no {prov} localities in census_boundaries_ca.csv: run extract_overture_boundaries.py --country CA first")
    return [[n, prov, lat, lon] for n, lat, lon in dict(((r[0].lower(), r[0]), r) for r in rows).values()]


# Places whose Census internal point is far from where people mean: San Francisco's lies about 54 km out at sea
# (the city's area takes in the Farallon Islands and ocean water), so "San Francisco, within 25 mi" found almost nothing.
# Pinned to City Hall (37.779, -122.419). Applied on every write, so a rebuild keeps it.
# Corpus Christi (point in the bay, ~23 km off), Goodyear AZ (~21 km south in desert) and Galveston (~18 km down the island) are pinned the same way
# (owner 2026-12-10); City Hall points from OSM Nominatim (project User-Agent), rounded to 3 decimals.
POINT_FIX = {("San Francisco", "CA"): (37.779, -122.419), ("Corpus Christi", "TX"): (27.796, -97.404),
             ("Goodyear", "AZ"): (33.449, -112.359), ("Galveston", "TX"): (29.301, -94.795)}
# Two Gazetteer places in one state can share a name once the suffix is dropped. The rule: keep the incorporated place over a CDP, then the larger ALAND.
# These two come out wrong under it (their venues sit near the other place), so the first Gazetteer row is kept (owner 2026-12-10).
KEEP_FIRST = {("el sobrante", "CA"), ("reno", "TX")}


def write(places: list) -> None:
    places = [[p[0], p[1], *POINT_FIX[(p[0], p[1])]] if (p[0], p[1]) in POINT_FIX else p for p in places]
    places = sorted(places, key=lambda p: (p[0].lower(), p[1]))
    OUT.write_text(json.dumps(places, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"{len(places)} places -> {OUT} ({OUT.stat().st_size / 1024:.0f} KB)")


def main() -> None:
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
    if "--mx" in sys.argv:
        write([p for p in old if p[1] != "MX"] + mx_places())
        return
    if "--is" in sys.argv:   # Iceland (ADR 0055): Overture localities; a plain run keeps these rows
        write([p for p in old if p[1] != "IS"] + is_places())
        return
    if "--ca-divisions" in sys.argv:   # Ontario and Quebec (network, from the Overture divisions); a plain run keeps these rows
        write([p for p in old if p[1] not in ("ON", "QC")] + ca_division_places("ON") + ca_division_places("QC"))
        return
    if "--ca" in sys.argv:   # British Columbia and Quebec (offline, from the Overture localities); a plain run keeps these rows
        write([p for p in old if p[1] not in ("BC", "QC")] + ca_places("BC") + ca_places("QC"))
        return
    r = requests.get(URL, headers=UA, timeout=120)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        name = next(n for n in z.namelist() if n.endswith(".txt"))
        text = z.read(name).decode("utf-8-sig")
    rows = csv.reader(io.StringIO(text), delimiter="\t")
    head = [h.strip() for h in next(rows)]
    ix = {h: head.index(h) for h in ("USPS", "NAME", "ALAND", "INTPTLAT", "INTPTLONG")}
    out = {}
    for row in rows:
        if row[ix["USPS"]] not in STATES:
            continue
        nm = SUFFIX.sub("", row[ix["NAME"]].strip())
        key = (nm.lower(), row[ix["USPS"]])
        rank = (not row[ix["NAME"]].strip().endswith("CDP"), float(row[ix["ALAND"]] or 0))
        if key not in out or (key not in KEEP_FIRST and rank > out[key][0]):
            out[key] = (rank, [nm, row[ix["USPS"]], round(float(row[ix["INTPTLAT"]]), 3), round(float(row[ix["INTPTLONG"]]), 3)])
    write([v[1] for v in out.values()] + [p for p in old if p[1] in ("MX", "BC", "QC", "ON", "IS")])


if __name__ == "__main__":
    main()
