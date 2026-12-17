"""Extract city + county boundaries from Overture divisions for every non-US region in ingestion/regions.json, as a reference table (raw.census_boundaries, ADR 0034, ADR 0068).

ADR 0068 (owner 2026-12-17): outside the US the boundaries come from Overture divisions; US regions keep Census places
(`extract_census_boundaries.py`), since Overture has no polygon for most unincorporated Census places (NV/OR measure in the ADR).
Overture's `divisions` theme (CDLA-Permissive, same S3 bucket and release as the places) has a polygon per county-level unit
(subtype `county`: Mexican municipio, BC regional district, ...) and per named locality (subtype `locality`, sparse: Tijuana
itself has none, only its municipio). Same shape as the US file so `place_from_boundaries.py` reads both:
kind `place` = locality, kind `county` = county-level unit (the "Municipio de " prefix is dropped), state_fips = the ISO 3166-2 code
(MX-BCN, CA-BC) instead of a Census FIPS, geoid = the Overture division id. Land areas only, simplified to about 100 m.
Which areas: every region whose `country` is not US. A region with `subdivision` (CA-BC) is read for that subdivision only;
one without it (MX, GL, IS) for the whole country. One file per country.

    python ingestion/extract_overture_boundaries.py                  # newest release, every non-US country in regions.json
    python ingestion/extract_overture_boundaries.py --country MX     # one country (CA = the Canadian provinces in regions.json)
    python ingestion/extract_overture_boundaries.py --release 2026-10-21.0

Output: data/raw/census_boundaries_<cc>.csv (`make load` appends every census_boundaries_??.csv to raw.census_boundaries, like the
per-state extras of the other raw files). Needs DuckDB's spatial extension and network access (range reads of the public bucket; no API key).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import duckdb

from extract_overture_places import BUCKET, latest_release, overture_connection
from rawdir import raw_path

SIMPLIFY_DEG = 0.001   # about 100 m; the US files are 1:500k
REGIONS = Path(__file__).resolve().parent / "regions.json"


def countries() -> dict[str, list[str]]:
    """{country: [ISO 3166-2 subdivisions]} for every non-US region in regions.json; an empty list = the whole country."""
    regions = [c for c in json.loads(REGIONS.read_text(encoding="utf-8"))["regions"].values() if c.get("country", "US") != "US"]
    whole = {c["country"] for c in regions if not c.get("subdivision")}   # a whole-country region (MX) covers any subdivision of it
    out: dict[str, list[str]] = {cc: [] for cc in sorted({c["country"] for c in regions})}
    for c in regions:
        if c.get("subdivision") and c["country"] not in whole:
            out[c["country"]].append(c["subdivision"])
    return {cc: sorted(subs) for cc, subs in out.items()}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default=None)
    todo = countries()
    ap.add_argument("--country", default=None, choices=sorted(todo), help="one country (default: every non-US country in regions.json)")
    ap.add_argument("--out", default=None, help="output file (only with --country)")
    args = ap.parse_args()
    if args.out and not args.country:
        ap.error("--out needs --country")
    release = args.release or latest_release()
    print(f"Overture release {release}")

    con = overture_connection()
    try:
        con.execute("load spatial")
    except duckdb.Error:
        con.execute("install spatial")
        con.execute("load spatial")
    path = f"s3://{BUCKET}/release/{release}/theme=divisions/type=division_area/*"
    source = f"Overture Maps divisions {release} (CDLA-Permissive), simplified to ~100 m"
    for country in [args.country] if args.country else sorted(todo):
        subs = todo[country]
        where = f"and region in ({', '.join(repr(r) for r in subs)})" if subs else ""
        out = Path(args.out or raw_path(f"census_boundaries_{country.lower()}.csv"))
        out.parent.mkdir(parents=True, exist_ok=True)
        con.execute(f"""
            copy (
                select case subtype when 'locality' then 'place' else 'county' end as kind,
                       region as state_fips, division_id as geoid,
                       trim(regexp_replace(names.primary, '^Municipio de ', '')) as name,
                       st_astext(st_simplifypreservetopology(geometry, {SIMPLIFY_DEG})) as wkt,
                       '{source}' as source, '{date.today().isoformat()}' as extracted_at
                from read_parquet('{path}', hive_partitioning=1)
                where country = '{country}' {where} and class = 'land' and subtype in ('locality', 'county')
                  and names.primary is not null and region is not null
                order by kind, state_fips, geoid
            ) to '{out.as_posix()}' (header, delimiter ',')""")
        n = con.execute(f"select kind, count(*) from read_csv_auto('{out.as_posix()}') group by 1 order by 1").fetchall()
        print(f"{country} {subs or 'whole country'}: wrote {out} ({out.stat().st_size / 1e6:.1f} MB): {n}")

if __name__ == "__main__":
    main()
