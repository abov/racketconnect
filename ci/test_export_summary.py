"""Offline test for ingestion/export_summary.py (the per-region added/removed table on the export run page)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
import export_summary as s  # noqa: E402


def doc(ids, events=()):
    return {"meta": {"generated": "2026-12-04"}, "venues": [{"i": i, "r": i[:2].upper()} for i in ids], "events": [{"n": e} for e in events]}


out = s.summary(doc(["ca1", "ca2", "tx1"], ["E1"]), doc(["ca1", "ca3", "ca4", "tx1"], ["E1", "E2"]), "origin/main")
assert "+2 added, -1 removed" in out and "| CA | 2 | 3 | +2 | -1 |" in out and "| TX" not in out and "(1 new)" in out, out
assert "No venue was added" in s.summary(doc(["ca1"]), doc(["ca1"]), "x")
assert "No baseline" in s.summary(None, doc(["ca1"]), "x")

# removed pins: merged (a survivor within 300 m) vs lost (none nearby)
def pin(i, y, x, n=""):
    return {"i": i, "r": "IA", "y": y, "x": x, "n": n, "c": "Ames"}


old = {"meta": {}, "venues": [pin("park", 42.0, -93.6, "Park"), pin("court", 42.0010, -93.6, ""), pin("far", 43.0, -93.0, "Far")], "events": []}
new = {"meta": {}, "venues": [pin("park", 42.0, -93.6, "Park")], "events": []}
split = s.removed_split(old, new)
assert split[0] == 1 and [v["i"] for v in split[1]] == ["far"], split   # 111 m away: merged; 100 km away: lost
out = s.summary(old, new, "x")
assert "1 have a surviving pin within 300 m" in out and "**1 have none nearby**" in out and "- far Far, Ames IA" in out, out
assert "none nearby" not in s.summary(new, new, "x")
print("export_summary: ok")
