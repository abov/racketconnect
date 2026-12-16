"""Offline test for ci/check_live_events.py: the 2026-12 case (seeded event absent from the live export) is caught."""
import csv, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, "ci")
from check_live_events import age_hours, compare, report, upcoming_seed_rows

COLS = ["event_key", "event_name", "sport", "city", "start_date", "end_date"]
ROWS = [
    ["xmas-2026", "Christmas Tournament", "Beach Tennis", "Manhattan Beach", "2026-12-12", "2026-12-12"],
    ["old-2026", "Past Open", "Tennis", "Reno", "2026-07-01", "2026-07-04"],
    ["moved-2027", "Moved Open", "Padel", "Austin", "2027-01-10", "2027-01-11"],
    ["fine-2027", "Fine Open", "Squash", "Vancouver", "2027-02-01", ""],
]
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "watch_events.csv"
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(COLS); w.writerows(ROWS)
    rows = upcoming_seed_rows(p, "2026-12-04")
assert [r["event_key"] for r in rows] == ["xmas-2026", "moved-2027", "fine-2027"], rows   # the past event is ignored

live = [{"n": "Moved Open", "s": "2027-01-09", "e": "2027-01-11"}, {"n": "Fine Open", "s": "2027-02-01"}]
missing, changed = compare(rows, live)
assert [r["event_key"] for r in missing] == ["xmas-2026"]
assert [r["event_key"] for r, _ in changed] == ["moved-2027"]
text = report(missing, changed)
assert "Christmas Tournament" in text and "dates differ" in text, text
assert compare(rows, live + [{"n": "Christmas Tournament", "s": "2026-12-12", "e": "2026-12-12"}, {"n": "Moved Open", "s": "2027-01-10", "e": "2027-01-11"}]) == ([], [])
# editions of one event share a name (issue 1289): both on the live map is fine; a wrong date on one is still caught
two = [{"n": "Annual Open", "s": "2026-12-04", "e": "2026-12-06"}, {"n": "Annual Open", "s": "2027-12-03", "e": "2027-12-05"}]
r26 = {"event_key": "a-2026", "event_name": "Annual Open", "sport": "Tennis", "city": "X", "start_date": "2026-12-04", "end_date": "2026-12-06"}
r27 = {"event_key": "a-2027", "event_name": "Annual Open", "sport": "Tennis", "city": "Y", "start_date": "2027-12-03", "end_date": "2027-12-05"}
assert compare([r26, r27], two) == ([], [])
bad = dict(r26, start_date="2026-12-05")
m, c = compare([bad, r27], two)
assert m == [] and [(r["event_key"], e["s"]) for r, e in c] == [("a-2026", "2026-12-04")], c
assert compare([r26, r27], two[1:])[1][0][1]["s"] == "2027-12-03"   # 2026 edition absent live: reported against the nearest edition
# row age (issue 1758): a key added in a LATER commit than the file itself is dated by that commit, so the grace period applies
with tempfile.TemporaryDirectory() as d:
    git = lambda *a, when: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], cwd=d, check=True, capture_output=True,
                                          env={"GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when, "PATH": __import__("os").environ["PATH"]})
    seed = Path(d) / "transform" / "seeds" / "watch_events.csv"
    seed.parent.mkdir(parents=True)
    git("init", "-q", when="")
    for line, when in (("old-key,x\n", "2026-01-01T00:00:00Z"), ("new-key,x\n", "@%d +0000" % (__import__("time").time() - 3600))):
        with open(seed, "a", encoding="utf-8", newline="") as f:
            f.write(line)
        git("add", "-A", when=when)
        git("commit", "-qm", "row", when=when)
    assert 0.9 < age_hours("new-key", d) < 1.5 and age_hours("old-key", d) > 1000 and age_hours("no-such-key", d) is None
print("check_live_events: ok")
