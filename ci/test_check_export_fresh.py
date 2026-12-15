"""Offline test for ci/check_export_fresh.py: editions of one watch event are matched by dates, not just name (issue 1289)."""
import sys
sys.path.insert(0, "ci")
from datetime import date
from check_export_fresh import watch_event_problems, pending_ok

def row(key, s, e, name="Annual Open"):
    return {"event_key": key, "event_name": name, "start_date": s, "end_date": e}

two = [{"n": "Annual Open", "s": "2026-12-04", "e": "2026-12-06"}, {"n": "Annual Open", "s": "2027-12-03", "e": "2027-12-05"}]
r26, r27 = row("a-2026", "2026-12-04", "2026-12-06"), row("a-2027", "2027-12-03", "2027-12-05")
G = "2026-12-01"
assert watch_event_problems([r26, r27], two, G) == []
assert watch_event_problems([row("old", "2026-01-01", "2026-01-03", "Past")], [], G) == []   # ended before export: ignored
assert watch_event_problems([row("n", "2027-01-01", "")], [], G) == ["watch event missing from venues.json: Annual Open"]
p = watch_event_problems([r26, r27], two[1:], G)   # 2026 edition absent while 2027 is exported: caught
assert len(p) == 1 and "a-2026" in p[0] and "2027-12-03" in p[0], p
p = watch_event_problems([row("a-2026", "2026-12-05", "2026-12-06"), r27], two, G)   # wrong dates on one edition
assert len(p) == 1 and "dates differ" in p[0], p
# export-pending grace: a new venue_hours/venue_days/watch_events/social_events row may wait for export-venues.yml; old rows, --strict and bad dates may not
T = date(2026, 12, 15)
assert pending_ok({"verified_on": "2026-12-14"}, T, False)
assert not pending_ok({"verified_on": "2026-12-14"}, T, True)
assert not pending_ok({"verified_on": "2026-12-01"}, T, False)
assert not pending_ok({"verified_on": ""}, T, False)
print("check_export_fresh: ok")
