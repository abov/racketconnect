"""Extract racket-sport-related places in every state in regions.json (ADR 0014, 0028) from the Overture Maps places dataset.

Overture publishes a global places dataset (businesses, clubs, venues) as GeoParquet on S3. Its places data is licensed
CDLA-Permissive-2.0 / Apache-2.0 / CC0, so unlike Google Places it may be stored and republished (with attribution; see NOTICE.md).

    python ingestion/extract_overture_places.py                    # newest release
    python ingestion/extract_overture_places.py --release 2026-09-23.1
    python ingestion/extract_overture_places.py --region HI        # one state only: replaces its rows, keeps the others

Reads only what it needs straight from S3 (DuckDB range requests); nothing is downloaded wholesale.
Keeps a place if its Overture category is a racket sport OR its business name mentions a sport term (see
build_search_terms.py). Whether a name match counts as evidence is decided later, in dbt.

Output: data/raw/overture_places.csv. With --region CODE only that region's box is read and only its rows (the `region`
column) are replaced in an existing file; other states' rows stay as they are (their release may differ).
"""
from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

import duckdb

import overpass  # reused for the CA/NV border clip
from region_lookup import region_arg
from rawdir import raw_path

BUCKET = "overturemaps-us-west-2"
SEEDS = Path("transform/seeds")
FIELDS = ["place_id", "name", "category", "top_category", "sub_category", "lat", "lon", "confidence", "operating_status",
          "website", "phone", "address", "city", "postcode", "address_region", "license", "source_dataset", "release", "region"]


def overture_connection() -> "duckdb.DuckDBPyConnection":
    """A DuckDB connection that can read the public Overture bucket. The cloud sandbox's proxy injects placeholder AWS keys that the bucket
    rejects with 403, so they are cleared first (a no-op locally); the bucket needs no key."""
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        os.environ.pop(k, None)
    con = duckdb.connect()
    con.execute("install httpfs; load httpfs; set s3_region='us-west-2';")
    return con


def latest_release() -> str:
    url = f"https://{BUCKET}.s3.amazonaws.com/?list-type=2&prefix=release/&delimiter=/"
    xml = urllib.request.urlopen(url, timeout=60).read().decode()
    rel = sorted(set(re.findall(r"release/([0-9]{4}-[0-9]{2}-[0-9]{2}\.[0-9]+)/", xml)))
    if not rel:
        raise SystemExit("could not list Overture releases")
    return rel[-1]


def norm(s: str) -> str:
    """Same normalisation dbt uses for name matching: accents folded, lowercase, non-alphanumerics -> single spaces."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s.lower())).strip() + " "


def fetch_places(release: str, region: str | None = None) -> list[tuple]:
    """Kept places (rows in FIELDS order) for one release, read straight from S3. region = one code from regions.json,
    or None for every region."""
    cats = {r["overture_category"] for r in csv.DictReader((SEEDS / "overture_category_map.csv").open(encoding="utf-8"))}
    terms = [r["term"] for r in csv.DictReader((SEEDS / "sport_search_terms.csv").open(encoding="utf-8"))]
    needles = [" " + t + " " for t in terms]

    con = overture_connection()
    path = f"s3://{BUCKET}/release/{release}/theme=places/type=place/*"
    # Pre-filter by category in SQL (cheap: only the taxonomy columns are read) and by name in Python.
    rows = con.execute(f"""
        select id, names.primary, taxonomy.primary, taxonomy.hierarchy[1], taxonomy.hierarchy[2],
               bbox.ymin, bbox.xmin, confidence, operating_status,
               websites[1], phones[1],
               addresses[1].freeform, addresses[1].locality, addresses[1].postcode, addresses[1].region,
               sources[1].license, sources[1].dataset
        from read_parquet('{path}', hive_partitioning=1)
        where {overpass.sql_bbox('bbox.xmin', 'bbox.ymin', region)}
          and names.primary is not null
          and (taxonomy.hierarchy[1] = 'sports_and_recreation'
               or regexp_matches(coalesce(taxonomy.primary, ''),
                    'tennis|pickle|padel|squash|badminton|racquet|racket|recreation|athletic|country_club|community_center|sports'))
    """).fetchall()
    print(f"{len(rows):,} candidate places in sports/recreation categories (covered regions' bounding boxes)")

    keep, outside = [], 0
    for r in rows:
        name_n = norm(r[1])
        if not (r[2] in cats or any(n in name_n for n in needles)):
            continue
        at = overpass.region_at(r[5], r[6])
        if at is None or (region and at != region):
            outside += 1
            continue
        keep.append((*r, release, at))   # address_region = Overture's address text; region = border polygon (ADR 0014)
    print(f"kept {len(keep):,} (racket category or sport word in the name); {outside:,} dropped outside the covered borders")
    return keep


def current_release(path: Path, release: str, force: bool = False) -> bool:
    """True when every row of the existing file already carries this release: nothing new to fetch (seconds, not minutes).
    Overture publishes about monthly, so most extract runs stop here. force: never skip."""
    if force or not path.exists():
        return False
    have = {r[0] for r in duckdb.sql(f"select distinct release from read_csv('{path.as_posix()}', all_varchar=true)").fetchall()}
    if have == {release}:
        print(f"{path.name} already at release {release}, skipping (--force to re-extract)")
        return True
    print(f"{path.name} has release(s) {', '.join(sorted(r or '' for r in have)) or 'none'}; extracting {release}")
    return False


def merge_rows(path: Path, region: str, keep: list[tuple]) -> list[tuple]:
    """Rows to write for a one-region run: the existing file's other regions untouched, then the new rows."""
    if not path.exists():
        return keep
    with path.open(newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        head = next(rd)
        if head != FIELDS:
            raise SystemExit(f"{path} has unexpected columns; run without --region to rebuild it")
        rest = [r for r in rd if r[-1] != region]
    print(f"kept {len(rest):,} existing rows of other regions")
    return rest + keep


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", default=None)
    ap.add_argument("--out", default=raw_path("overture_places.csv"))
    ap.add_argument("--region", default=None, type=region_arg,
                    help="fetch only this region's rows and replace them in the existing file (default: all regions, rewrite)")
    ap.add_argument("--force", action="store_true", help="re-extract even when the file already has the newest release")
    args = ap.parse_args()
    release = args.release or latest_release()
    print(f"Overture release {release}")
    if not (args.region or args.release) and current_release(Path(args.out), release, args.force):
        return

    keep = fetch_places(release, args.region)

    out = Path(args.out)
    if args.region:
        keep = merge_rows(out, args.region, keep)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(keep)
    print(f"Wrote {len(keep):,} rows to {out}")


if __name__ == "__main__":
    main()
