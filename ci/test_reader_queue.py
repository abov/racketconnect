"""Offline test for ingestion/reader_queue.py. Run: python ci/test_reader_queue.py"""
import sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion"))
import reader_queue as rq  # noqa: E402

tmp = Path(tempfile.mkdtemp())
(tmp / "transform" / "seeds" / "manual_venues").mkdir(parents=True)   # manual_venues: one file per region
(tmp / "transform" / "seeds" / "manual_venues" / "manual_venues_ca.csv").write_text(
    "venue_key,venue_name,city,website,evidence\n"
    "mv1,Club A,Reno,https://a.org/courts,https://a.org/courts.\n"          # same page twice in one row: one queue row
    "mv2,Club B,Elko,https://b.org/,https://same.org/x\n", encoding="utf-8")
(tmp / "transform" / "seeds" / "venue_hours.csv").write_text(
    "venue_id,lat,lon,hours,source,evidence,verified_on\nv9,1,2,x,y,https://a.org/courts,2026-12-01\n", encoding="utf-8")
(tmp / "transform" / "seeds" / "watch_events.csv").write_text("event_key,info_url\ne1,https://ev.org/t\n", encoding="utf-8")

rows, other = rq.build_queue({"https://a.org/courts", "https://ev.org/t"}, tmp)
assert [(r["venue_ref"], r["venue_name"], r["city"]) for r in rows] == [("mv1", "Club A", "Reno"), ("v9", "", "")], rows
assert rows[0]["seeds"] == "manual_venues" and other == 1                     # the event page is counted, not queued
print("test_reader_queue: ok")
