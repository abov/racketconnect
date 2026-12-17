"""City fill by boundary lookup (docs/archive/session_digest.md follow-up).

For pins that still have no city after every other source in `int_venue_address`, find the US Census place (incorporated city or
census-designated place) whose boundary contains the pin; if none does, the county. Results go to transform/seeds/venue_place_boundary.csv
(one row per pin, lat/lon = the pin looked up), so the dbt model needs no spatial SQL and CI needs no boundary data.

The boundaries are the reference table raw.census_boundaries (Census 2023, public domain; `ingestion/extract_census_boundaries.py` writes
data/raw/census_boundaries.csv, `make load` loads it). Pins outside the US use the Overture rows that `extract_overture_boundaries.py` adds to the
same table for every non-US region in regions.json (ADR 0068; state_fips = ISO code like MX-BCN or CA-BC; a county-level unit is named
without " County"). Nothing is downloaded here.

    python ingestion/place_from_boundaries.py

Needs a built racketconnect.duckdb with raw.census_boundaries loaded, and DuckDB's spatial extension (INSTALL spatial). A pin that moved gets
a new row; rows for pins that now have a city from elsewhere stay harmless (the model reads them only for pins still cityless). Seeds keep CRLF.
"""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import duckdb
from dbfile import db_path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "transform" / "seeds" / "venue_place_boundary.csv"
FIELDS = ["venue_id", "lat", "lon", "place_name", "place_kind", "source", "checked_on"]
NEAR_NOTE = ", nearest shape (pin just offshore of the simplified coastline)"
NEAR_PLACE_DEG = 0.005   # ~500 m: the 1:500k files cut the coast by tens of metres, so a shore pin can fall just outside every shape
NEAR_COUNTY_DEG = 0.01


def main() -> None:
    con = duckdb.connect(str(db_path()), read_only=True)
    try:
        con.execute("load spatial")
    except duckdb.Error:
        con.execute("install spatial")
        con.execute("load spatial")
    pins = con.execute(
        """select a.venue_id, v.lat, v.lon from intermediate.int_venue_address a join core.dim_venue v using (venue_id)
           where (a.city is null or trim(a.city) = '') and v.lat is not null and v.lon is not null"""
    ).fetchall()
    print(f"{len(pins)} pins still have no city")
    if not pins:
        return
    con.execute("create temp table pin (venue_id varchar, lat double, lon double)")
    con.executemany("insert into pin values (?, ?, ?)", pins)
    con.execute("create temp table pin_geom as select *, st_point(lon, lat) as g from pin")
    # county label: "<name> County" for a US Census county (numeric FIPS), the plain name for an Overture county-level unit (ISO code: MX-BCN municipio, CA-BC regional district)
    con.execute("""create temp table shape as select kind, state_fips, source,
                          case when kind = 'county' and regexp_full_match(state_fips, '[0-9]+') then name || ' County' else name end as label,
                          st_geomfromtext(wkt) as geom from raw.census_boundaries""")
    if not con.execute("select count(*) from shape").fetchone()[0]:
        raise SystemExit("raw.census_boundaries is empty: run extract_census_boundaries.py, then load_raw.py")
    found: dict[str, tuple[str, str, str]] = {}   # venue_id -> (place name, kind, source)
    for vid, name, src in con.execute(
        "select p.venue_id, s.label, s.source from pin_geom p join shape s on s.kind = 'place' and st_contains(s.geom, p.g)"
    ).fetchall():
        found[vid] = (name, "place", src)
    for vid, name, src in con.execute(
        "select p.venue_id, s.label, s.source from pin_geom p join shape s on s.kind = 'county' and st_contains(s.geom, p.g)"
    ).fetchall():
        found.setdefault(vid, (name, "county", src))
    near: set[str] = set()
    for kind, limit in (("place", NEAR_PLACE_DEG), ("county", NEAR_COUNTY_DEG)):
        for vid, name, src in con.execute(
            f"""select venue_id, arg_min(label, d), arg_min(source, d) from (
                    select p.venue_id, s.label, s.source, st_distance(s.geom, p.g) as d
                    from pin_geom p join shape s on s.kind = '{kind}' and st_dwithin(s.geom, p.g, {limit})) group by venue_id"""
        ).fetchall():
            if vid not in found:
                found[vid] = (name, kind, src)
                near.add(vid)
    old = {}
    if SEED.exists():
        with SEED.open(newline="", encoding="utf-8") as f:
            old = {r["venue_id"]: r for r in csv.DictReader(f)}
    today = date.today().isoformat()
    for vid, lat, lon in pins:
        if vid in found:
            name, kind, src = found[vid]
            old[vid] = {"venue_id": vid, "lat": round(lat, 6), "lon": round(lon, 6), "place_name": name, "place_kind": kind,
                        "source": src + NEAR_NOTE if vid in near else src, "checked_on": today}
    with SEED.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\r\n")
        w.writeheader()
        # names holding a quote first: dbt-duckdb seeds via COPY, whose sniffer reads only the first ~2k rows to detect the "" escape
        w.writerows(sorted(old.values(), key=lambda r: ('"' not in r["place_name"], r["venue_id"])))
    kinds = [k for _, k, _ in found.values()]
    print(f"place {kinds.count('place')}, county only {kinds.count('county')} (of these {len(near)} by nearest shape), none {len(pins) - len(found)}")


if __name__ == "__main__":
    main()
