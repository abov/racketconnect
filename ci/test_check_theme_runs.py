"""Offline test for ci/check_theme_runs.py: theme prefixes and which PRs count as the same run."""
import sys
from datetime import datetime, timezone
sys.path.insert(0, "ci")
from check_theme_runs import theme, same_theme

assert theme("Routines: also skip Iowa") == theme("Routines: also skip Ohio") == "routines"
assert theme("ADR 0053 slice 3: first rows") == theme("ADR 0053 slice 1: parser") == "adr N slice N"
assert theme("Drop surface=sand on tennis") == "drop surface=sand"
NOW = datetime(2026, 12, 15, 12, tzinfo=timezone.utc)

def pr(n, title, state="closed", merged=None, user="abov", ref="b"):
    return {"number": n, "title": title, "state": state, "merged_at": merged, "user": {"login": user}, "head": {"ref": ref + str(n)}}

prs = [pr(1, "Routines: skip Iowa", "open"), pr(2, "Routines: skip Ohio", merged="2026-12-15T01:00:00Z"),
       pr(3, "Routines: skip Utah", merged="2026-12-13T01:00:00Z"),               # older than 24 h
       pr(4, "Routines: skip Texas"),                                             # closed unmerged
       pr(5, "Iowa: pins", "open"), pr(6, "Routines: x", "open", user="dependabot[bot]")]
assert [p["number"] for p in same_theme("Routines: skip Maine", prs, NOW)] == [1, 2]
assert [p["number"] for p in same_theme("Routines: skip Maine", prs, NOW, own_branch="b1")] == [2]
print("check_theme_runs: ok")
