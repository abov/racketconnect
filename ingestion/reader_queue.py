"""Hand changed pages to the page reader (ADR 0064 step 7): turn make check-pages results into page_reader.py --input rows.

    python ingestion/reader_queue.py                                   # data/raw/page_checks.csv -> data/raw/reader_queue.csv
    python ingestion/page_reader.py --input <queue> --engine rules     # free extractor; the Claude engine stays off until ADR 0017's bar is met

Pages whose last check was `changed` (not `gone`: a vanished page is a closure lead, not something to read) are mapped back to the
seed rows that cite them. A page is queued once per venue it is evidence for (venue_key / venue_id / venue_ref / wall_key), with the
venue's name and city when the row carries them; pages cited only by event, group or platform rows are counted but not queued
(the reader extracts venue facts). Output columns: venue_ref, venue_name, city, url, seeds. No network, no model.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from build_source_registry import URL_RE, seed_rows
from rawdir import raw_path
import manual_venues_io as mv

REF_COLS = ("venue_key", "venue_id", "venue_ref", "wall_key")
NAME_COLS = ("venue_name", "wall_name", "name")
OUT_FIELDS = ["venue_ref", "venue_name", "city", "url", "seeds"]


def changed_urls(checks: Path) -> set[str]:
    with checks.open(newline="", encoding="utf-8") as f:
        return {r["url"] for r in csv.DictReader(f) if r.get("status") == "changed"}


def build_queue(changed: set[str], root: Path | None = None) -> tuple[list[dict], int]:
    """(queue rows sorted by url then venue, count of changed pages no venue row cites)."""
    queue: dict[tuple[str, str], dict] = {}
    venue_urls = set()
    kw = {"root": root} if root else {}
    for path, row, _ in seed_rows(**kw):
        ref = next((row[c] for c in REF_COLS if row.get(c)), "")
        if not ref:
            continue
        for v in row.values():
            for u in URL_RE.findall(v or ""):
                u = u.rstrip(".:")
                if u not in changed:
                    continue
                venue_urls.add(u)
                q = queue.setdefault((u, ref), {"venue_ref": ref, "venue_name": "", "city": "", "url": u, "seeds": set()})
                q["venue_name"] = q["venue_name"] or next((row[c] for c in NAME_COLS if row.get(c)), "")
                q["city"] = q["city"] or row.get("city", "")
                q["seeds"].add(mv.seed_name(path))
    rows = [{**q, "seeds": " ".join(sorted(q["seeds"]))} for _, q in sorted(queue.items())]
    return rows, len(changed - venue_urls)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--checks", default=raw_path("page_checks.csv"))
    ap.add_argument("--out", default=raw_path("reader_queue.csv"))
    a = ap.parse_args(argv)
    checks = Path(a.checks)
    if not checks.exists():
        print(f"no check results at {checks}: run make check-pages first")
        return 1
    changed = changed_urls(checks)
    rows, other = build_queue(changed)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=OUT_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(changed)} changed pages: {len(rows)} venue reads queued in {out}; {other} cited only by non-venue rows")
    print(f"next: python ingestion/page_reader.py --input {out} --engine rules")
    return 0


if __name__ == "__main__":
    sys.exit(main())
