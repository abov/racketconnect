"""Offline test for ingestion/watch_event_pages.py (weekly event-page watcher) and its exception-queue line. No network, no gh."""
import sys, tempfile
from pathlib import Path
sys.path[:0] = ["ingestion", "ci"]
from watch_event_pages import read_snapshot, report, step, unread_rows, watch_pages, write_snapshot
from exception_queue import source_items

HDR = "domain,name,kind,sports,region,method,status,last_checked,last_yielded,notes,watch_url\n"
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "event_sources.csv"
    p.write_text(HDR + "\n".join([
        "a.com,A Club,organizer,Padel,CA,WebFetch,active,,,,",                              # home page, plain HTTP
        "b.com,B Aggregator,aggregator,Padel,CA,WebFetch,active,,,,https://b.com/events",    # explicit page
        "c.com,C Platform,platform,Padel,CA,WebFetch,active,,,,",                            # platform home page: skipped
        "d.com,D Club,organizer,Padel,CA,browser pane,active,,,,",                            # browser only: skipped
        "e.com,E Club,organizer,Padel,CA,WebFetch,blocked,,,,",                              # blocked: skipped
        "instagram.com,Instagram,social,Padel,CA,WebFetch,active,,,,https://instagram.com/x/", # never fetched
        "f.com,F Club,organizer,Padel,CA,WebFetch,active,,,,http://f.com/",                  # https only
    ]) + "\n", encoding="utf-8")
    pages = watch_pages(p)
assert [x["url"] for x in pages] == ["https://a.com/", "https://b.com/events"], pages
names = {x["url"]: x["name"] for x in pages}

A, B = pages[0]["url"], pages[1]["url"]
def fake(results):
    """fetch(url, prev) stub: results[url] = (status, hash, detail); mirrors check_page_changes.check keeping the old hash on an unread page."""
    def f(url, old):
        status, h, detail = results[url]
        row = {"url": url, "status": status, "detail": detail, "etag": "", "last_modified": "", "changed_runs": "0",
               "checked_at": "t", "first_seen": "t", "text_hash": h or (old or {}).get("text_hash", "")}
        return row
    return f
run = lambda prev, res, day, issue_open=True: step(pages, prev, fake(res), day, issue_open=issue_open, pause=0, sleep=lambda s: None)

# week 1: baseline only, no event
snap, ev = run({}, {A: ("new", "h1", ""), B: ("new", "g1", "")}, "2026-12-07")
assert ev["baseline"] and not (ev["changed"] or ev["vanished"] or ev["appeared"]) and not [r for r in snap.values() if r["changed_on"]]

# week 2: A changed, B unreadable (403): one change, B unread 1
snap, ev = run(snap, {A: ("changed", "h2", ""), B: ("error", "", "HTTP 403")}, "2026-12-14")
assert [r["url"] for r in ev["changed"]] == [A] and snap[A]["changed_on"] == "2026-12-14", ev
assert snap[B]["unread_cycles"] == "1" and snap[B]["last_read"] == "2026-12-07" and not unread_rows(snap.values())

# week 3: B still unread -> escalates; A unchanged keeps its mark while the issue is open; B 404 = vanished once
snap, ev = run(snap, {A: ("unchanged", "h2", ""), B: ("gone", "", "HTTP 404")}, "2026-12-21")
assert [r["url"] for r in ev["vanished"]] == [B] and snap[A]["changed_on"] == "2026-12-14"
assert [r["url"] for r in unread_rows(snap.values())] == [B] and snap[B]["unread_cycles"] == "2"
text = report(snap, names)
assert "A Club: https://a.com/" in text and "vanished" in text and "unread 2 runs (HTTP 404)" in text, text
items = source_items(list(snap.values()))
assert len(items) == 1 and "https://b.com/events" in items[0] and "unread 2 weekly runs" in items[0], items

# week 4: B 404 again is not reported twice; the issue was closed so A's mark clears
snap, ev = run(snap, {A: ("unchanged", "h2", ""), B: ("gone", "", "HTTP 404")}, "2026-12-28", issue_open=False)
assert not ev["vanished"] and snap[A]["changed_on"] == "" and snap[B]["unread_cycles"] == "3"

# week 5: B is readable again and differs from the last read: a change, and the unread count resets
snap, ev = run(snap, {A: ("unchanged", "h2", ""), B: ("changed", "g9", "")}, "2027-01-04")
assert [r["url"] for r in ev["changed"]] == [B] and snap[B]["unread_cycles"] == "0" and not unread_rows(snap.values())

# a page that was never readable (no hash yet) and now is: "appeared"
never = {A: dict(snap[A]), B: {**snap[B], "status": "error", "text_hash": "", "unread_cycles": "3"}}
snap3, ev = run(never, {A: ("unchanged", "h2", ""), B: ("new", "g1", "")}, "2027-01-11")
assert [r["url"] for r in ev["appeared"]] == [B] and snap3[B]["unread_cycles"] == "0"

# a page added to the watch list later is recorded silently, and the snapshot round-trips through the CSV
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "snap.csv"
    write_snapshot(f, snap)
    back = read_snapshot(f)
    assert back == {u: {k: r.get(k, "") for k in back[u]} for u, r in snap.items()}
    assert read_snapshot(Path(d) / "missing.csv") == {}
snap2, ev = step(pages[:1], snap3, fake({A: ("unchanged", "h2", "")}), "2027-01-18", pause=0, sleep=lambda s: None)
assert list(snap2) == [A] and not ev["changed"]            # B left the list: dropped from the snapshot
print("watch_event_pages: ok")
