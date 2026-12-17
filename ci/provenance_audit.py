"""Provenance audit (ADR 0065 step 1): how far each fact seed is from the common provenance fields, measured, before any column is added.

    python ci/provenance_audit.py            # print the table, write docs/provenance_audit.csv
    python ci/provenance_audit.py --check    # fail if the committed CSV is stale

For every seed with an evidence-like column (evidence, source_note, source_url, source) it reports: rows; the date column and the share
of rows with an ISO date; url_pct, the share whose evidence column carries a URL; any_url_pct, the share with a URL in ANY column
(url, info_url, website...: so source_id = its host in docs/source_registry.csv can be derived, no new column needed); the rest are
owner / community / imagery reports or script-generated rows; whether a confidence-like column (confirmation,
location_precision) or an added_by column exists. No network.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
import manual_venues_io as mv  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "transform" / "seeds"
OUT = ROOT / "docs" / "provenance_audit.csv"
EVIDENCE_COLS = ("evidence", "source_note", "source_url", "source")
DATE_COLS = ("verified_on", "confirmed_on", "reported_on", "noted_on", "last_report_on", "checked_on")
CONF_COLS = ("confirmation", "location_precision", "status", "verdict")
URL = re.compile(r"https?://")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}$")
FIELDS = ["seed", "rows", "date_col", "dated_pct", "evidence_cols", "url_pct", "any_url_pct", "confidence_col", "source_kind_col", "added_by_col"]


def audit(seeds: Path = SEEDS) -> list[dict]:
    out = []
    groups: dict[str, list[Path]] = {}
    for p in mv.all_seed_files(seeds):
        groups.setdefault(mv.seed_name(p), []).append(p)
    for name in sorted(groups):
        cols, rows = [], []
        for p in groups[name]:                    # manual_venues: its region files read as one seed
            with p.open(newline="", encoding="utf-8") as f:
                rd = csv.DictReader(f)
                cols = rd.fieldnames or []
                rows += list(rd)
        ev = [c for c in EVIDENCE_COLS if c in cols]
        if not ev:
            continue
        n = len(rows) or 1
        dc = next((c for c in DATE_COLS if c in cols), "")
        url = sum(any(URL.search(r.get(c) or "") for c in ev) for r in rows)
        anyurl = sum(any(URL.search(v or "") for v in r.values()) for r in rows)
        out.append({"seed": name, "rows": len(rows), "date_col": dc,
                    "dated_pct": round(100 * sum(bool(ISO.match((r.get(dc) or "").strip())) for r in rows) / n) if dc else "",
                    "evidence_cols": " ".join(ev), "url_pct": round(100 * url / n), "any_url_pct": round(100 * anyurl / n),
                    "confidence_col": next((c for c in CONF_COLS if c in cols), ""), "source_kind_col": "source_kind" if "source_kind" in cols else "", "added_by_col": "added_by" if "added_by" in cols else ""})
    return out


def render(rows: list[dict]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    rows = audit()
    text = render(rows)
    if a.check:
        ok = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("provenance audit fresh" if ok else "docs/provenance_audit.csv is stale: run python ci/provenance_audit.py")
        return 0 if ok else 1
    OUT.write_text(text, encoding="utf-8")
    tot = sum(r["rows"] for r in rows)
    url = sum(r["rows"] * r["any_url_pct"] for r in rows) / 100
    print(f"{len(rows)} fact seeds, {tot:,} rows; ~{url:,.0f} ({url / tot:.0%}) cite a URL (source_id derivable); "
          f"{sum(1 for r in rows if r['confidence_col'])} have a confidence-like column; {sum(1 for r in rows if r['added_by_col'])} have added_by")
    for r in sorted(rows, key=lambda r: -r["rows"])[:12]:
        print(f"  {r['seed']:28} {r['rows']:6} rows  dated {r['dated_pct']!s:>3}%  url in evidence {r['url_pct']:3}% / any col {r['any_url_pct']:3}%  conf {r['confidence_col'] or '-'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
