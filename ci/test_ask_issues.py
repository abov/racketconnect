"""Offline test for ingestion/ask_issues.py: grouping, one issue per question, +1 only for new days, the per-run cap. No network."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ingestion"))
import ask_issues as ai  # noqa: E402

rows = [
    {"day": "2026-12-01", "question": "Padel in Reno?", "count": "2"},
    {"day": "2026-12-02", "question": "padel  in reno", "count": "1"},          # same question, other spelling
    {"day": "2026-11-01", "question": "Too old to look at", "count": "1"},
    {"day": "2026-12-02", "question": "?? 12", "count": "5"},                   # no words: dropped
    {"day": "2026-12-02", "question": "ping @someone `x` mail a@b.co", "count": "1"},
]
g = ai.grouped(rows, "2026-11-20")
assert len(g) == 2, g
padel = g[ai.key("Padel in Reno?")]
assert dict(padel["days"]) == {"2026-12-01": 2, "2026-12-02": 1}
ping = next(v for k, v in g.items() if k != ai.key("Padel in Reno?"))
assert "`" not in ping["q"] and "[email]" in ping["q"]
assert "@" not in ai.issue_title(ping["q"])

# No issues yet: two creates, with the key and both days hidden in the body.
acts = ai.plan(g, [], lambda n: [])
assert [a["do"] for a in acts] == ["create", "create"], acts
body = next(a["body"] for a in acts if "Reno" in a["title"])
assert f"<!-- ask-key: {ai.key('Padel in Reno?')} -->" in body and "<!-- ask-day: 2026-12-02 -->" in body and "asked 3 times" in body

# Re-run: the issue exists and has counted both days -> nothing. A new day -> one +1 comment with only that day.
issues = [{"number": 7, "body": body}]
acts = ai.plan({ai.key("Padel in Reno?"): padel}, issues, lambda n: [])
assert acts == [], acts
padel["days"]["2026-12-03"] = 4
acts = ai.plan({ai.key("Padel in Reno?"): padel}, issues, lambda n: [])
assert len(acts) == 1 and acts[0]["do"] == "comment" and acts[0]["number"] == 7
assert "2026-12-03 (4x)" in acts[0]["body"] and "2026-12-01" not in acts[0]["body"]
# ... and once that comment exists, the day is not counted again.
assert ai.plan({ai.key("Padel in Reno?"): padel}, issues, lambda n: [acts[0]["body"]]) == []

# The cap on new issues per run.
many = ai.grouped([{"day": "2026-12-05", "question": f"question number {w}", "count": "1"}
                   for w in ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india", "juliet", "kilo", "lima"]],
                  "2026-12-01")
assert len(ai.plan(many, [], lambda n: [])) == ai.MAX_NEW
print("ask_issues: ok")
