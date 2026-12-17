"""Find the pages we rely on that CHANGED since we last looked, so a person or the page reader rechecks only those.

    python ingestion/check_page_changes.py                  # check pages whose host's registry cadence has passed
    python ingestion/check_page_changes.py --max-age-days 0 --limit 50   # one age for every host, registry cadence ignored

Why: a verified venue goes stale silently, and rereading every page on a schedule costs more the bigger the map gets. A page that
did not change needs no recheck, so this asks the site first (a conditional request: ETag / Last-Modified) and compares a hash of the
visible text, and costs bandwidth only. No page is read by a model here; the output is a queue of pages worth a closer look.

Pages: every link-out in venue_actions.csv and every hand-added venue website (manual_venues.csv). Public pages only, one request per
page, a pause between requests to the same host, the project User-Agent.
Limit: a page whose text changes on every load (dates, counters, ads) reads as changed; after two changed checks in a row it is
marked 'volatile' and no longer queued. A JavaScript-only page hashes its empty shell, so it reads as unchanged; check_action_links.py
has the same blind spot. City and park sites that answer 403 to the project User-Agent (~100 of 1,074 pages, first run) stay
'error' every run: they are blind, not dead. --retry-errors rechecks error rows regardless of age (transient timeouts).

Which pages are due (ADR 0064 step 3): each page's host is looked up in docs/source_registry.csv (`make sources`). A page is due once
`cadence_days` have passed since its last check (30 for a host not in the registry); a host with a blank cadence (social links,
rejected or blocked sources) is never fetched. Due pages run in order: never checked first, then hosts with the most facts, then oldest.

Output: data/raw/page_checks.csv (url, status, etag, last_modified, text_hash, changed_runs, checked_at, first_seen)
  status: new | unchanged | changed | volatile | gone | error. The queue printed at the end is the changed and gone rows.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

import requests
from rawdir import raw_path
from useragent import HEADERS as UA

SEEDS = [("transform/seeds/venue_actions.csv", "url"), ("transform/seeds/manual_venues.csv", "website")]
FIELDS = ["url", "status", "etag", "last_modified", "text_hash", "changed_runs", "checked_at", "first_seen"]
REGISTRY = Path(__file__).resolve().parents[1] / "docs" / "source_registry.csv"
DEFAULT_CADENCE = 30     # days, for a host the registry does not list
PAUSE = 1.0              # seconds between requests to the same host
MAX_BYTES = 2_000_000    # never hash more than this much of a page


def page_urls() -> list[str]:
    urls = set()
    for path, col in SEEDS:
        with open(path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                u = (r.get(col) or "").strip()
                if u.startswith("https://") or u.startswith("http://"):
                    urls.add(u)
    return sorted(urls)


def host_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def load_registry(path: Path = REGISTRY) -> dict[str, dict]:
    """host -> {"cadence": int days or None (never fetch), "facts": int}. Empty when the registry file is missing."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {r["host"]: {"cadence": int(r["cadence_days"]) if r["cadence_days"] else None, "facts": int(r["facts"] or 0)}
                for r in csv.DictReader(f)}


def select(urls: list[str], previous: dict[str, dict], registry: dict[str, dict], now: datetime,
           max_age_days: int | None = None, retry_errors: bool = False) -> list[str]:
    """The due pages, in run order. max_age_days set = one age for every host (registry cadence and skips ignored)."""
    def info(u):
        return registry.get(host_of(u), {"cadence": DEFAULT_CADENCE, "facts": 0})

    def due(u: str) -> bool:
        days = max_age_days if max_age_days is not None else info(u)["cadence"]
        if days is None:
            return False                                   # never fetched (social link-out, blocked, rejected)
        p = previous.get(u)
        if p and retry_errors and p["status"] == "error":
            return True
        try:
            return not p or datetime.fromisoformat(p["checked_at"]) <= now - timedelta(days=days)
        except (KeyError, ValueError):
            return True

    todo = [u for u in urls if due(u)]
    todo.sort(key=lambda u: (u in previous, -info(u)["facts"], previous[u]["checked_at"] if u in previous else "", u))
    return todo


def text_hash(body: bytes) -> str:
    """Hash of the visible text: scripts, styles and tags removed, whitespace and case folded."""
    s = body[:MAX_BYTES].decode("utf-8", errors="ignore")
    s = re.sub(r"(?is)<(script|style|noscript|svg)\b.*?</\1>", " ", s)
    s = re.sub(r"(?s)<!--.*?-->", " ", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", html.unescape(s)).strip().lower()
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


def check(url: str, prev: dict | None, volatile_after: int = 2) -> dict:
    """One request, one result row. `detail` (not saved by make check-pages) says why a page was unread: HTTP 403, timeout."""
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    first = prev["first_seen"] if prev else now
    row = {"url": url, "status": "error", "detail": "", "etag": "", "last_modified": "", "text_hash": prev["text_hash"] if prev else "",
           "changed_runs": prev["changed_runs"] if prev else "0", "checked_at": now, "first_seen": first}
    headers = dict(UA)
    if prev and prev["status"] != "error":
        if prev["etag"]:
            headers["If-None-Match"] = prev["etag"]
        if prev["last_modified"]:
            headers["If-Modified-Since"] = prev["last_modified"]
    try:
        r = requests.get(url, headers=headers, timeout=(8, 20), allow_redirects=True, stream=True)
        body = r.raw.read(MAX_BYTES, decode_content=True) if r.status_code == 200 else b""     # never download more than MAX_BYTES
        r.close()
    except (requests.RequestException, OSError) as e:
        return {**row, "detail": type(e).__name__}
    if r.status_code == 304:
        return {**row, "status": "unchanged", "etag": prev["etag"], "last_modified": prev["last_modified"], "changed_runs": "0"}
    if r.status_code in (404, 410):
        return {**row, "status": "gone", "detail": f"HTTP {r.status_code}"}
    if r.status_code != 200:
        return {**row, "detail": f"HTTP {r.status_code}"}                       # 403, 429, 5xx: inconclusive, never read as a change
    h = text_hash(body)
    row.update(etag=r.headers.get("ETag", ""), last_modified=r.headers.get("Last-Modified", ""), text_hash=h)
    if not prev or not prev["text_hash"]:
        return {**row, "status": "new", "changed_runs": "0"}
    if h == prev["text_hash"]:
        return {**row, "status": "unchanged", "changed_runs": "0"}
    runs = int(prev["changed_runs"] or 0) + 1
    return {**row, "status": "volatile" if runs >= volatile_after else "changed", "changed_runs": str(runs)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=raw_path("page_checks.csv"))
    ap.add_argument("--max-age-days", type=int, default=None, help="one age for every host instead of the registry cadence")
    ap.add_argument("--registry", default=str(REGISTRY), help="source registry CSV (make sources)")
    ap.add_argument("--retry-errors", action="store_true", help="also recheck pages whose last check was an error, whatever its age")
    ap.add_argument("--limit", type=int, default=0, help="check at most this many pages (0 = all due)")
    args = ap.parse_args()

    out = Path(args.out)
    previous: dict[str, dict] = {}
    if out.exists():
        with out.open(encoding="utf-8", newline="") as f:
            previous = {r["url"]: r for r in csv.DictReader(f)}
    registry = load_registry(Path(args.registry))
    if not registry:
        print(f"no source registry at {args.registry}: every host uses {DEFAULT_CADENCE} days (run make sources)")
    urls = page_urls()
    todo = select(urls, previous, registry, datetime.now(timezone.utc), args.max_age_days, args.retry_errors)
    if args.limit:
        todo = todo[:args.limit]
    print(f"{len(urls):,} pages; {len(todo):,} due")

    def save() -> None:
        merged = {u: r for u, r in {**previous, **results}.items() if u in set(urls)}      # drop pages no longer used anywhere
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(merged[u] for u in sorted(merged))

    last_hit: dict[str, float] = {}
    results = {}
    for n, u in enumerate(todo, 1):
        host = urlsplit(u).hostname or ""
        wait = PAUSE - (time.monotonic() - last_hit.get(host, -PAUSE))
        if wait > 0:
            time.sleep(wait)
        results[u] = check(u, previous.get(u))
        last_hit[host] = time.monotonic()
        if n % 25 == 0:
            save()               # a long run that dies keeps what it checked
    save()

    counts: dict[str, int] = {}
    for r in results.values():
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print("checked:", ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "nothing due")
    queue = [r for r in results.values() if r["status"] in ("changed", "gone")]
    if queue:
        print("\nRecheck these (changed or gone):")
        for r in queue:
            print(f"  {r['status']:<8} {r['url']}")


if __name__ == "__main__":
    main()
