"""Offline test for ingestion/apply_reader_candidates.py. Run: python ci/test_apply_reader_candidates.py"""
import csv, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion"))
import apply_reader_candidates as a  # noqa: E402

d = Path(tempfile.mkdtemp())
(d / "manual_venues").mkdir()   # manual_venues is a folder of region files
(d / "manual_venues" / "manual_venues_ca.csv").write_text("venue_key,venue_name,sport,courts,access,setting\nmv1,Club,Tennis,4,public,outdoor\n", encoding="utf-8")
(d / "venue_court_counts.csv").write_text("venue_id,lat,lon,sport,courts,evidence,verified_on,source_kind,added_by\nabc123,1.0,2.0,Tennis,2,x,2026-10-01\n", encoding="utf-8")
(d / "venue_setting.csv").write_text("venue_id,lat,lon,sport,setting,evidence,verified_on\n", encoding="utf-8")
(d / "venue_hours.csv").write_text("venue_id,lat,lon,hours,source,evidence,verified_on\ndef456,3.0,4.0,x,y,z,2026-11-01\n", encoding="utf-8")

C = lambda ref, field, sport, value: {"venue_ref": ref, "venue_name": "", "page_url": "https://p.org", "field": field, "sport": sport,
                                      "value": value, "quote": "we have 6 courts", "read_on": "2026-12-17"}
cands = [C("mv1", "courts", "Tennis", "4"), C("mv1", "setting", "Tennis", "indoor"), C("abc", "courts", "Tennis", "3"),
         C("def456", "courts", "Pickleball", "6"), C("def456", "setting", "Pickleball", "outdoor"), C("mv1", "courts", "Padel", "2"),
         C("zzz", "courts", "Tennis", "2"), C("def456", "booking_url", "", "https://b.org")]
rows = a.run(cands, a.Seeds(d), apply=True, today="2026-12-17")
got = [(r["outcome"], r["applied"]) for r in rows]
assert got == [("agree", ""), ("conflict", ""), ("conflict", ""), ("new", "yes"), ("new", "yes"), ("new", ""), ("new", ""), ("skip", "")], got
cc = list(csv.DictReader((d / "venue_court_counts.csv").open(encoding="utf-8")))
assert cc[-1]["venue_id"] == "def456" and cc[-1]["lat"] == "3.0" and cc[-1]["courts"] == "6" and "Automated page reader" in cc[-1]["evidence"]
assert cc[-1]["source_kind"] == "page" and cc[-1]["added_by"] == "apply_reader_candidates", cc[-1]
assert cc[0]["added_by"] is None   # the writer leaves rows it did not add alone
assert list(csv.DictReader((d / "venue_setting.csv").open(encoding="utf-8")))[0]["setting"] == "outdoor"
print("test_apply_reader_candidates: ok")
