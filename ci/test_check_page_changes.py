"""Offline test for the registry-driven page selection in ingestion/check_page_changes.py. Run: python ci/test_check_page_changes.py"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
import check_page_changes as c  # noqa: E402

now = datetime(2026, 12, 17, tzinfo=timezone.utc)
P = lambda day, status="unchanged": {"checked_at": f"{day}T00:00:00+00:00", "status": status}
reg = {"big.gov": {"cadence": 14, "facts": 200}, "small.org": {"cadence": 60, "facts": 2}, "instagram.com": {"cadence": None, "facts": 50}}
urls = ["https://big.gov/a", "https://www.big.gov/b", "https://small.org/x", "https://instagram.com/club", "https://unknown.net/", "https://new.org/"]
prev = {"https://big.gov/a": P("2026-12-01"), "https://www.big.gov/b": P("2026-12-10"), "https://small.org/x": P("2026-11-01", "error"),
        "https://instagram.com/club": P("2025-01-01"), "https://unknown.net/": P("2026-11-10")}

todo = c.select(urls, prev, reg, now)
assert todo == ["https://new.org/", "https://big.gov/a", "https://unknown.net/"], todo   # never-checked first, then most facts
assert c.select(urls, prev, reg, now, retry_errors=True)[2] == "https://small.org/x"      # error rows come back with --retry-errors
assert "https://instagram.com/club" in c.select(urls, prev, reg, now, max_age_days=0)       # explicit age overrides the registry
print("test_check_page_changes: ok")
