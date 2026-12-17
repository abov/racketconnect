"""Source registry, step 1 of ADR 0064: one inventory of every outside site the map's facts come from.

    python ingestion/build_source_registry.py          # write docs/source_registry.csv
    python ingestion/build_source_registry.py --check  # fail if the committed file is stale (CI)

Why: OSM and Overture are scripted; every other fact (city rec pages, booking-platform club pages, club sites, federations, groups)
is a URL in a seed's evidence / url / website column. Rechecks at worldwide scale need to know which sites exist, what kind they are,
how many facts hang on each and when each was last verified, so cadence can follow value (docs/global_scale_plan.md).

Generated, never hand-edited: it reads every seed in transform/seeds plus docs/event_sources.csv (the hand-kept events list, whose
kind and status win). One row per host (www. dropped). No network, no model.
  kind: from event_sources.csv, else inferred from the host (city_rec, school, platform, social_link, federation, other);
        kind_basis says which ("event_sources" or "inferred").
  facts: seed rows citing the host; seeds: which seeds; last_verified: newest verified_on / confirmed_on / reported_on among them.
  yield_90d: seed rows citing the host whose date falls in the 90 days before the registry's newest date (anchored on the data, not
        today, so the file only changes when seeds do); a source that keeps producing or confirming facts scores high.
  last_yielded: event_sources.csv's last_yielded, else the newest dated citing row.
  pages, last_checked, pages_changed, pages_unread: from make check-pages' results (data/raw/page_checks.csv, local, not committed):
        pages watched on the host, newest check date, pages whose last check was changed/gone, pages that were unreadable (error).
        Blank when no results file exists (CI, a fresh clone). A host with a changed page gets half its cadence (at least 7 days).
  cadence_days: how often a recheck should look at the host (cadence()); blank = never fetched (social links: link-outs only, ADR 0009;
        rejected sources). next_check: the later of last_verified and last_checked + cadence_days (blank when never checked: due now).
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from datetime import date as Date, timedelta
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

import manual_venues_io as mv

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "transform" / "seeds"
EVENT_SOURCES = ROOT / "docs" / "event_sources.csv"
OUT = ROOT / "docs" / "source_registry.csv"
FIELDS = ["host", "kind", "kind_basis", "status", "facts", "seeds", "last_verified", "yield_90d", "last_yielded", "pages", "last_checked", "pages_changed", "pages_unread", "cadence_days", "next_check", "example_url"]
URL_RE = re.compile(r"https?://[^\s,;\"')\]]+")
DATE_COLS = ("verified_on", "confirmed_on", "reported_on", "noted_on", "last_report_on")
SKIP_SEEDS = {"all_racquet.csv", "search_interest.csv"}  # sport sheet and Trends exports: not venue/event facts
PLATFORMS = ("playtomic", "playbypoint", "courtreserve", "clubautomation", "activenet", "active.com", "perfectmind", "rec.us",
             "civicrec", "amilia", "teamsnap", "meetup", "partiful", "reclique", "padelup", "matchi", "playyourcourt",
             "pickleheads", "eventbrite", "universaltennis", "worldpickleball", "globalpickleball", "spond", "sportlyzer")
SOCIAL = ("instagram.com", "facebook.com", "fb.com", "whatsapp.com", "chat.whatsapp.com", "discord.gg", "discord.com",
          "reddit.com", "x.com", "twitter.com", "tiktok.com", "youtube.com", "linktr.ee")
FEDERATION = ("usta.com", "usapickleball", "usapadel", "usasquash", "usaracquetball", "usabadminton", "itftennis", "atptour",
              "wtatennis", "ppatour", "padelfip", "worldsquash", "bwfbadminton", "tennis.ca", "fmt.org.mx")


def infer_kind(host: str) -> str:
    if any(host == s or host.endswith("." + s) for s in SOCIAL):
        return "social_link"
    if any(p in host for p in PLATFORMS):
        return "platform"
    if any(f in host for f in FEDERATION):
        return "federation"
    if host.endswith((".gov", ".gob.mx", ".gc.ca", ".gov.bc.ca")) or any(k in host for k in ("cityof", "townof", "county", "parks", "recpark", "parkandrec", "parksrec")):
        return "city_rec"
    if host.endswith((".edu", ".k12.ca.us")) or ".edu." in host or "k12" in host:
        return "school"
    return "other"


YIELD_WINDOW = 90
EVENT_KINDS = ("organizer", "aggregator", "ticketing", "event_site", "tournament_site", "governing_body", "federation", "tourism_calendar")


def cadence(kind: str, status: str, facts: int, yield_90d: int) -> str:
    """Days between rechecks: value (facts hanging on the host) and recent yield shorten it; dead ends lengthen it."""
    if kind in ("social", "social_link") or status in ("rejected", "blocked"):
        return ""
    if kind in EVENT_KINDS and status in ("active", "candidate"):
        return "7"            # the weekly event-source watch
    if facts >= 50 or yield_90d >= 10:
        return "14"
    if facts >= 10 or yield_90d >= 3:
        return "30"
    if facts >= 1 and yield_90d >= 1:
        return "60"
    return "90" if facts else "180"


def plus_days(day: str, n: str) -> str:
    try:
        return (Date.fromisoformat(day) + timedelta(days=int(n))).isoformat() if day and n else ""
    except ValueError:
        return ""


def norm_host(url: str) -> str:
    try:
        h = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""
    return h.removeprefix("www.")


def seed_rows(root: Path = ROOT):
    """(seed path, row, {host: first url in the row}) for every fact seed row that cites a URL."""
    for path in mv.all_seed_files(root / "transform" / "seeds"):
        if path.name in SKIP_SEEDS:
            continue
        with path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                hosts = {}
                for v in row.values():
                    for u in URL_RE.findall(v or ""):
                        h = norm_host(u)
                        if h and "." in h:
                            hosts.setdefault(h, u)
                if hosts:
                    yield path, row, hosts


def cited_urls(root: Path = ROOT) -> set[str]:
    """Every distinct http(s) URL any fact seed cites (trailing punctuation trimmed). Shared with check_page_changes.py."""
    return {u.rstrip(".:") for _, row, _ in seed_rows(root) for v in row.values() for u in URL_RE.findall(v or "")
            if "." in norm_host(u)}


def page_check_stats(path: Path | None) -> dict[str, dict]:
    """host -> {pages, last_checked, pages_changed, pages_unread} from check_page_changes.py's output; {} when absent."""
    stats: dict[str, dict] = {}
    if not path or not path.exists():
        return stats
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            h = norm_host(r.get("url", ""))
            if not h:
                continue
            st = stats.setdefault(h, {"pages": 0, "last_checked": "", "pages_changed": 0, "pages_unread": 0})
            st["pages"] += 1
            st["last_checked"] = max(st["last_checked"], (r.get("checked_at") or "")[:10])
            st["pages_changed"] += r.get("status") in ("changed", "gone")
            st["pages_unread"] += r.get("status") == "error"
    return stats


def build(root: Path = ROOT, checks: Path | None = None) -> str:
    facts, seeds, last, example, dated = defaultdict(int), defaultdict(set), {}, {}, defaultdict(list)
    for path, row, hosts in seed_rows(root):
        date = max((row.get(c) or "" for c in DATE_COLS), default="")
        for h, u in hosts.items():
            facts[h] += 1
            seeds[h].add(mv.seed_name(path))
            example.setdefault(h, u)
            if date:
                dated[h].append(date[:10])
            if date > last.get(h, ""):
                last[h] = date
    listed = {}
    with (root / "docs" / "event_sources.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            h = (r["domain"] or "").strip().lower().removeprefix("www.")
            if h:
                listed[h] = r
                facts.setdefault(h, 0)
                if r.get("last_checked", "") > last.get(h, ""):
                    last[h] = r["last_checked"]
    checks_by_host = page_check_stats(checks)
    anchor = max((d for ds in dated.values() for d in ds), default="")
    try:
        cutoff = (Date.fromisoformat(anchor) - timedelta(days=YIELD_WINDOW)).isoformat()
    except ValueError:
        cutoff = "9999"
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for h in sorted(facts, key=lambda h: (-facts[h], h)):
        ev = listed.get(h)
        kind, status = (ev["kind"], ev["status"]) if ev else (infer_kind(h), "in_use")
        y = sum(d > cutoff for d in dated[h])
        cad = cadence(kind, status, facts[h], y)
        lv = last.get(h, "")[:10]
        pc = checks_by_host.get(h, {})
        if cad and pc.get("pages_changed"):
            cad = str(max(7, int(cad) // 2))           # pages on this host are moving: look sooner
        seen = max(lv, pc.get("last_checked", ""))
        w.writerow({"host": h, "kind": kind, "kind_basis": "event_sources" if ev else "inferred", "status": status,
                    "facts": facts[h], "seeds": " ".join(sorted(seeds[h])), "last_verified": lv, "yield_90d": y,
                    "last_yielded": (ev.get("last_yielded") if ev else "") or (max(dated[h]) if dated[h] else ""),
                    "pages": pc.get("pages", ""), "last_checked": pc.get("last_checked", ""),
                    "pages_changed": pc.get("pages_changed", ""), "pages_unread": pc.get("pages_unread", ""),
                    "cadence_days": cad, "next_check": plus_days(seen, cad), "example_url": example.get(h, "")})
    return buf.getvalue()


def default_checks() -> Path | None:
    try:
        from rawdir import raw_path
        return Path(raw_path("page_checks.csv"))
    except Exception:
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="fail if docs/source_registry.csv is stale")
    ap.add_argument("--checks", default=None, help="check-pages results CSV (default data/raw/page_checks.csv if present)")
    a = ap.parse_args(argv)
    text = build(checks=Path(a.checks) if a.checks else default_checks())
    if a.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("docs/source_registry.csv is stale: run python ingestion/build_source_registry.py and commit it")
            return 1
        print(f"source registry fresh: {text.count(chr(10)) - 1} hosts")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}: {text.count(chr(10)) - 1} hosts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
