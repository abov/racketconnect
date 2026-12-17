"""Offline test for ingestion/build_source_registry.py: synthetic seeds, no network. Run: python ci/test_build_source_registry.py"""
import csv, io, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion"))
import build_source_registry as b  # noqa: E402

tmp = Path(tempfile.mkdtemp())
(tmp / "transform" / "seeds" / "manual_venues").mkdir(parents=True)   # manual_venues: one file per region
(tmp / "docs").mkdir()
(tmp / "transform" / "seeds" / "manual_venues" / "manual_venues_ca.csv").write_text(
    "venue_key,website,evidence,verified_on\n"
    "a,https://www.seattle.gov/parks/x,https://playtomic.com/clubs/y; https://seattle.gov/z,2026-12-01\n"
    "b,https://example.org,,2026-11-01\n", encoding="utf-8")
(tmp / "transform" / "seeds" / "all_racquet.csv").write_text("sport,url\nTennis,https://skipped.org\n", encoding="utf-8")
(tmp / "docs" / "event_sources.csv").write_text(
    "domain,name,kind,sports,region,method,status,last_checked,last_yielded,notes,watch_url\n"
    "usta.com,USTA,governing_body,Tennis,CA,x,active,2026-12-10,,,\n", encoding="utf-8")
rows = {r["host"]: r for r in csv.DictReader(io.StringIO(b.build(tmp)))}
assert set(rows) == {"seattle.gov", "playtomic.com", "example.org", "usta.com"}, rows
assert rows["seattle.gov"]["facts"] == "1" and rows["seattle.gov"]["kind"] == "city_rec"   # two URLs in one row count once
assert rows["playtomic.com"]["kind"] == "platform" and rows["playtomic.com"]["kind_basis"] == "inferred"
assert rows["example.org"]["last_verified"] == "2026-11-01"
assert rows["usta.com"]["kind_basis"] == "event_sources" and rows["usta.com"]["facts"] == "0" and rows["usta.com"]["last_verified"] == "2026-12-10"
assert b.infer_kind("instagram.com") == "social_link" and b.infer_kind("cs.ucla.edu") == "school"
assert rows["seattle.gov"]["yield_90d"] == "1" and rows["example.org"]["yield_90d"] == "1"     # both within 90 days of 2026-12-01
assert rows["seattle.gov"]["cadence_days"] == "60" and rows["seattle.gov"]["next_check"] == "2027-01-30"
assert rows["usta.com"]["cadence_days"] == "7" and rows["usta.com"]["next_check"] == "2026-12-17"
assert b.cadence("social_link", "in_use", 99, 99) == "" and b.cadence("other", "in_use", 0, 0) == "180" and b.cadence("other", "in_use", 60, 0) == "14"
(tmp / "checks.csv").write_text("url,status,etag,last_modified,text_hash,changed_runs,checked_at,first_seen\n"
    "https://seattle.gov/a,changed,,,h,1,2026-12-15T00:00:00+00:00,x\nhttps://seattle.gov/b,error,,,,0,2026-12-10T00:00:00+00:00,x\n", encoding="utf-8")
rows = {r["host"]: r for r in csv.DictReader(io.StringIO(b.build(tmp, tmp / "checks.csv")))}
s = rows["seattle.gov"]
assert (s["pages"], s["last_checked"], s["pages_changed"], s["pages_unread"]) == ("2", "2026-12-15", "1", "1"), s
assert s["cadence_days"] == "30" and s["next_check"] == "2027-01-14", s        # 60 halved; counted from the newer check date
assert rows["example.org"]["pages"] == "" and rows["example.org"]["cadence_days"] == "60"
print("test_build_source_registry: ok")
