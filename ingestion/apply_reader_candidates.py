"""Turn page-reader candidates into seed edits (ADR 0064 step 8, ADR 0017): triage every candidate, measure agreement, apply only safe ones.

    python ingestion/apply_reader_candidates.py                         # docs/page_watch_candidates.csv -> triage report, no seed change
    python ingestion/apply_reader_candidates.py --apply                 # also append the `new` court-count / setting rows to their seeds
    python ingestion/apply_reader_candidates.py --candidates docs/reader_candidates.csv

Each candidate (venue_ref, field, sport, value, quote) is compared with what the seeds already say for that venue:
  manual_venues (by venue_key): sport, courts, access, setting of the hand-added venue;
  venue_court_counts.csv / venue_setting.csv (by venue_id prefix): the per-sport overrides.
Outcome: agree (seed says the same), conflict (seed says otherwise: a person decides), new (seed silent), skip (field not handled,
or the venue cannot be located). The report (docs/reader_triage.csv) and the printed agreement rate per field are the measure
ADR 0019 needs before any class of reader edit may merge itself.

--apply writes ONLY `new` facts for venues keyed by venue_id (OSM/Overture pins) and only for `courts` (venue_court_counts.csv) and
`setting` (venue_setting.csv); lat/lon come from another seed row of the same venue_id, and the evidence says it was an automated
read with the verbatim quote, so the row stays honest about its source. manual_venues rows, conflicts, sport, access, address and
booking_url are never written: they go to the report for a session to apply by hand. No network, no model. Review the diff in a PR.
"""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import manual_venues_io as mv  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "transform" / "seeds"
TRIAGE_FIELDS = ["venue_ref", "venue_name", "page_url", "field", "sport", "value", "seed_value", "outcome", "applied", "quote"]
SETTINGS = {"indoor", "outdoor", "both", "covered"}


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Seeds:
    def __init__(self, seeds: Path = SEEDS):
        self.dir = seeds
        self.manual = {r["venue_key"]: r for r in mv.rows(seeds)}
        self.counts = read(seeds / "venue_court_counts.csv")
        self.setting = read(seeds / "venue_setting.csv")
        self.pos: dict[str, tuple[str, str]] = {}          # venue_id -> (lat, lon) from any seed that carries both
        for p in mv.all_seed_files(seeds):
            for r in read(p):
                if r.get("venue_id") and r.get("lat") and r.get("lon"):
                    self.pos.setdefault(r["venue_id"], (r["lat"], r["lon"]))

    @staticmethod
    def _match(rows, ref, sport):
        return next((r for r in rows if (r["venue_id"].startswith(ref) or ref.startswith(r["venue_id"]))
                     and r["sport"].strip() == sport), None)

    def triage(self, c: dict) -> tuple[str, str]:
        """(seed_value, outcome) for one candidate."""
        ref, f, v, sport = c["venue_ref"], c["field"], c["value"].strip().lower(), c["sport"].strip()
        m = self.manual.get(ref)
        if m:
            if f == "sport":
                return m["sport"], "agree" if c["value"] == m["sport"] else "new"
            if sport and sport != m["sport"]:
                return "", "new"
            sv = {"courts": m["courts"], "access": {"club": "members"}.get(m["access"].lower(), m["access"].lower()),
                  "setting": m["setting"].lower()}.get(f)
            if sv is None:
                return "", "skip"
            return sv, "new" if sv in ("", "unknown") else ("agree" if v == sv.strip() else "conflict")
        if f == "courts":
            r = self._match(self.counts, ref, sport)
            return (r["courts"], "agree" if r["courts"].strip() == v else "conflict") if r else ("", "new")
        if f == "setting":
            r = self._match(self.setting, ref, sport)
            return (r["setting"], "agree" if r["setting"].strip().lower() == v else "conflict") if r else ("", "new")
        return "", "skip"

    def apply(self, c: dict, today: str) -> bool:
        """Append one `new` courts/setting fact for a venue_id pin. False when it is not an auto-applicable fact."""
        f, sport, v = c["field"], c["sport"].strip(), c["value"].strip().lower()
        if c["venue_ref"] in self.manual or f not in ("courts", "setting") or not sport:
            return False
        if f == "courts" and not v.isdigit() or f == "setting" and v not in SETTINGS:
            return False
        vid = next((k for k in self.pos if k.startswith(c["venue_ref"]) or c["venue_ref"].startswith(k)), None)
        if not vid:
            return False
        lat, lon = self.pos[vid]
        ev = f'Automated page reader (rules engine, ADR 0017) read {c["page_url"]} on {c["read_on"]}: "{c["quote"].strip()}"'
        name, rows = ("venue_court_counts.csv", self.counts) if f == "courts" else ("venue_setting.csv", self.setting)
        row = {"venue_id": vid, "lat": lat, "lon": lon, "sport": sport, f: v, "evidence": ev, "verified_on": c["read_on"] or today, "source_kind": "page", "added_by": "apply_reader_candidates"}
        path = self.dir / name
        with path.open(newline="", encoding="utf-8") as fh:
            header = next(csv.reader(fh))
        with path.open("a", newline="", encoding="utf-8") as fh:
            csv.DictWriter(fh, fieldnames=header, extrasaction="ignore").writerow(row)
        rows.append(row)
        return True


def run(cands: list[dict], seeds: Seeds, apply: bool, today: str) -> list[dict]:
    out = []
    for c in cands:
        seed_value, outcome = seeds.triage(c)
        applied = apply and outcome == "new" and seeds.apply(c, today)
        out.append({**{k: c.get(k, "") for k in TRIAGE_FIELDS}, "seed_value": seed_value, "outcome": outcome,
                    "applied": "yes" if applied else ""})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--candidates", default=str(ROOT / "docs" / "page_watch_candidates.csv"))
    ap.add_argument("--report", default=str(ROOT / "docs" / "reader_triage.csv"))
    ap.add_argument("--apply", action="store_true", help="append `new` courts/setting facts for venue_id pins to their seeds")
    a = ap.parse_args(argv)
    cands = read(Path(a.candidates))
    if not cands:
        print(f"no candidates in {a.candidates}")
        return 0
    rows = run(cands, Seeds(), a.apply, date.today().isoformat())
    with open(a.report, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=TRIAGE_FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    by: dict[str, dict[str, int]] = {}
    for r in rows:
        by.setdefault(r["field"], {}).setdefault(r["outcome"], 0)
        by[r["field"]][r["outcome"]] += 1
    for f, o in sorted(by.items()):
        judged = o.get("agree", 0) + o.get("conflict", 0)
        rate = f"{o.get('agree', 0) / judged:.0%} agree of {judged} comparable" if judged else "nothing comparable"
        print(f"  {f:12} {rate}; " + ", ".join(f"{k} {v}" for k, v in sorted(o.items())))
    print(f"{len(rows)} candidates -> {a.report}; applied {sum(r['applied'] == 'yes' for r in rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
