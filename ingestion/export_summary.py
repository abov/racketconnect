"""Markdown summary of what a new export adds and removes per region, for the export-venues run page ($GITHUB_STEP_SUMMARY).

    python ingestion/export_summary.py [--base-ref origin/main | --base-file PREV_VENUES_JSON[.gz]] [--new app/data/venues.json]

Compares venue ids by region (`r`), so a person can see at a glance what a published export changed. Read-only; no network.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import subprocess
from collections import Counter
from pathlib import Path

MERGE_M = 300   # a removed pin with a surviving pin this close (any region) counts as merged, not lost


def parse(raw: bytes) -> dict:
    return json.loads((gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8"))


def region_ids(doc: dict) -> dict[str, set]:
    out: dict[str, set] = {}
    for v in doc["venues"]:
        out.setdefault(v.get("r") or "?", set()).add(v["i"])
    return out


def _near(index: dict, v: dict, metres: float) -> bool:
    """Is there a pin in the grid index within `metres` of venue v? (cells are ~0.01 deg, so the 3x3 block covers 300 m)"""
    cy, cx = math.floor(v["y"] / 0.01), math.floor(v["x"] / 0.01)
    kx = math.cos(math.radians(v["y"]))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            for u in index.get((cy + dy, cx + dx), ()):
                if math.hypot((u["y"] - v["y"]) * 111000, (u["x"] - v["x"]) * 111000 * kx) <= metres:
                    return True
    return False


def removed_split(old: dict, new: dict) -> tuple[int, list[dict]]:
    """(removed pins that merged into a surviving pin within MERGE_M, removed pins with none nearby).
    Why (2026-12-14): 21 Iowa pins left an export because the parents file merged them into parks/schools; the 10% drop
    check cannot tell that from a real loss, this can."""
    kept = {v["i"] for v in new["venues"]}
    index: dict = {}
    for v in new["venues"]:
        if "y" in v and "x" in v:
            index.setdefault((math.floor(v["y"] / 0.01), math.floor(v["x"] / 0.01)), []).append(v)
    gone = [v for v in old["venues"] if v["i"] not in kept and "y" in v and "x" in v]
    lost = [v for v in gone if not _near(index, v, MERGE_M)]
    return len(gone) - len(lost), lost


def summary(old: dict | None, new: dict, label: str, day: str = "") -> str:
    n = region_ids(new)
    head = f"### Export {day or new['meta'].get('generated', '')}: {sum(map(len, n.values())):,} venues\n"
    if old is None:
        return head + f"\nNo baseline ({label} not available), so no comparison.\n"
    o = region_ids(old)
    rows = [(r, len(o.get(r, ())), len(n.get(r, ())), len(n.get(r, set()) - o.get(r, set())), len(o.get(r, set()) - n.get(r, set())))
            for r in sorted(o.keys() | n.keys())]
    added, removed = sum(r[3] for r in rows), sum(r[4] for r in rows)
    lines = [head, f"Against {label}: **+{added:,} added, -{removed:,} removed**.\n"]
    changed = [r for r in rows if r[3] or r[4]]
    if changed:
        lines += ["| Region | Before | After | Added | Removed |", "|---|---:|---:|---:|---:|"]
        lines += [f"| {r} | {a:,} | {b:,} | +{c:,} | -{d:,} |" for r, a, b, c, d in changed]
    else:
        lines.append("No venue was added or removed in any region.")
    if removed:
        merged, lost = removed_split(old, new)
        lines.append(f"\nOf the {removed:,} removed: {merged:,} have a surviving pin within {MERGE_M} m (merged into a parent or a duplicate), "
                     f"**{len(lost):,} have none nearby**.")
        lines += [f"- {v['i']} {v.get('n') or '(unnamed)'}, {v.get('c', '')} {v.get('r', '')} ({v['y']:.4f}, {v['x']:.4f})" for v in lost[:15]]
        if len(lost) > 15:
            lines.append(f"- ... and {len(lost) - 15} more")
    ev = Counter(e["n"] for e in new.get("events", [])) - Counter(e["n"] for e in old.get("events", []))
    lines.append(f"\nEvents: {len(old.get('events', []))} -> {len(new.get('events', []))} ({sum(ev.values())} new).")
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-ref", default="origin/main")
    ap.add_argument("--base-file")
    ap.add_argument("--new", default="app/data/venues.json")
    a = ap.parse_args()
    if a.base_file:
        p = Path(a.base_file)
        old, label = (parse(p.read_bytes()) if p.exists() else None), a.base_file
    else:
        r = subprocess.run(["git", "show", f"{a.base_ref}:app/data/venues.json"], capture_output=True)
        old, label = (parse(r.stdout) if r.returncode == 0 else None), a.base_ref
    print(summary(old, parse(Path(a.new).read_bytes()), label))


if __name__ == "__main__":
    main()
