"""Per-region pin accuracy sample: cheap, deterministic, no model, no web, no database (docs/data_quality.md "Pin accuracy per region").

Reads only the public export (app/data/venues.json, changes.json) and the committed region outlines (app/data/state_outline.json),
so the weekly audit can run it in CI. Two parts per region:
  1. Rule checks on EVERY automatic pin (source OSM / Overture, not hand-added): a rate, no sampling error.
  2. A fixed-seed sample of up to N automatic pins (new pins from changes.json first, then any) for a human spot-check, with each pin's check results.

Checks (all automatic; a flag is a lead to look at, not proof the pin is wrong):
  border    pin lies inside ANOTHER region's outline (more than 3 km from its own; outlines are simplified to ~1 km): likely the wrong region
  offshore  pin is more than 3 km outside every region outline: water, or an island the simplified outline leaves out (Catalina): look
  dupe      another non-wall pin within 30 m (OSM courts within 75 m already form one venue, so two pins that close are likely one place twice)
  home      home-like pin (h=1) shows an inferred street (nearest address, parent's address or "Near <street>"): home-like pins never get one
  sport     the name names a sport the pin does not carry (e.g. "... Padel Club" without Padel; padel guard, ADR 0050)
  city      city is empty
Not checked (no data in the export): water inside an outline (lakes, bays), pins on the wrong building. Results are inferred, never confirmed.

Run: python ci/pin_accuracy.py                       (scorecard for every exported region)
     python ci/pin_accuracy.py --region MN --sample 10 (one region, with its sample list)
     python ci/pin_accuracy.py --markdown              (issue text for the weekly audit; warn only, always exits 0)
     --seed TEXT  sample seed (default: ISO week of today, so a week's sample is reproducible and the next week's differs)
     --venues PATH  another export (e.g. a local `make app-data` that already has a stage-1 region)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "app" / "data"
sys.path.insert(0, str(ROOT / "ingestion"))
from region_lookup import region_arg  # noqa: E402
REGIONS = json.loads((ROOT / "ingestion" / "regions.json").read_text(encoding="utf-8"))["regions"]

BORDER_TOLERANCE_KM = 3.0
DUPE_M = 30.0
CHECKS = ["border", "offshore", "dupe", "home", "sport", "city"]
# Warn thresholds (share of automatic pins flagged). Warn only: nothing here blocks a merge without the owner's ruling.
WARN = {"border": 0.002, "offshore": 0.005, "dupe": 0.02, "home": 0.0, "sport": 0.02, "city": 0.05}
# Name word -> sport the pin should then carry. "table tennis" etc. are removed before "tennis" is tested.
NAME_SPORTS = [("table tennis", "Table Tennis"), ("tenis de mesa", "Table Tennis"), ("ping pong", "Table Tennis"), ("platform tennis", "Platform Tennis"), ("beach tennis", "Beach Tennis"),
               ("pop tennis", "Pop Tennis"), ("padel", "Padel"), ("pádel", "Padel"), ("pickleball", "Pickleball"), ("squash", "Squash"),
               ("racquetball", "Racquetball"), ("badminton", "Badminton"), ("tennis", "Tennis"), ("tenis", "Tennis")]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


# ---------- geometry (pure Python, small polygons) ----------

def outlines() -> dict[str, list]:
    """{region code: [rings]} from state_outline.json, matched on regions.json `name` (california -> California)."""
    by_name = {}
    for f in load(DATA / "state_outline.json")["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        by_name[f["properties"]["name"].lower().replace(" ", "_")] = polys
    return {code: by_name[cfg["name"]] for code, cfg in REGIONS.items() if cfg["name"] in by_name}


def _in_ring(x, y, ring) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _in_polys(x, y, polys) -> bool:
    return any(_in_ring(x, y, p[0]) and not any(_in_ring(x, y, h) for h in p[1:]) for p in polys)


def _km_to_edge(x, y, polys) -> float:
    kx = 111.32 * math.cos(math.radians(y))
    best = float("inf")
    for p in polys:
        for ring in p:
            for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
                ax, ay, bx, by = (x1 - x) * kx, (y1 - y) * 110.57, (x2 - x) * kx, (y2 - y) * 110.57
                dx, dy = bx - ax, by - ay
                t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / (dx * dx + dy * dy)))
                best = min(best, math.hypot(ax + t * dx, ay + t * dy))
    return best


def border_flags(v, polys_by_region) -> dict[str, str]:
    """{} when the pin is inside its region's outline (or within the tolerance of it); else 'border' (inside another region) or 'offshore'."""
    x, y, own = v["x"], v["y"], polys_by_region.get(v["r"])
    if own is None or _in_polys(x, y, own) or _km_to_edge(x, y, own) <= BORDER_TOLERANCE_KM:
        return {}
    for code, polys in polys_by_region.items():
        if code != v["r"] and _in_polys(x, y, polys):
            return {"border": f"inside the {code} outline, not {v['r']}"}
    return {"offshore": f"{_km_to_edge(x, y, own):.0f} km outside the {v['r']} outline (water or an island?)"}


def dupe_index(venues):
    """Grid of non-wall pins (cells ~ DUPE_M) -> nearest other pin within DUPE_M, by pin id."""
    cell = DUPE_M / 111_000
    grid = defaultdict(list)
    pts = [v for v in venues if v.get("kd") != "w"]
    for v in pts:
        grid[(int(v["y"] // cell), int(v["x"] // cell))].append(v)
    near = {}
    for v in pts:
        cy, cx = int(v["y"] // cell), int(v["x"] // cell)
        kx = 111_320 * math.cos(math.radians(v["y"]))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for o in grid.get((cy + dy, cx + dx), ()):
                    if o is v:
                        continue
                    m = math.hypot((o["x"] - v["x"]) * kx, (o["y"] - v["y"]) * 110_570)
                    if m <= DUPE_M and (v["i"] not in near or m < near[v["i"]][0]):
                        near[v["i"]] = (m, o)
    return near


# ---------- checks ----------

def name_sports(name: str) -> set[str]:
    n = name.lower()
    out = set()
    for word, sport in NAME_SPORTS:
        if re.search(rf"\b{re.escape(word)}\b", n):
            out.add(sport)
            n = n.replace(word, " ")
    return out


def check(v, polys_by_region, near, sport_names) -> dict[str, str]:
    """{check: reason} for every check that flags this pin."""
    flags = border_flags(v, polys_by_region)
    if v["i"] in near:
        m, o = near[v["i"]]
        flags["dupe"] = f"{m:.0f} m from {o['i']} {o['n'] or '(unnamed)'}"
    if v.get("h") and ((v.get("a") and (v.get("ai") or v.get("ap"))) or (v.get("ns") and not v.get("a"))):
        flags["home"] = f"home-like pin shows an inferred street: {v.get('a') or 'Near ' + v['ns']}"
    if v.get("kd") != "w" and v["n"]:
        has = {sport_names[e[0]] for e in v.get("p", []) if e[0] < len(sport_names)}
        missing = sorted(s for s in name_sports(v["n"]) if s not in has)
        if missing:
            flags["sport"] = f"name says {', '.join(missing)}; pin has {', '.join(sorted(has)) or 'no sport'}"
    if not v["c"]:
        flags["city"] = "no city"
    return flags


def automatic(v) -> bool:
    return v.get("s") != "m"   # m = hand-added (manual_venues); o / p / b = OSM, Overture places, both


def run(venues_path: Path, changes_path: Path, regions: list[str] | None, n_sample: int, seed: str):
    data = load(venues_path)
    venues, sport_names = data["venues"], [s["n"] for s in data["sports"]]
    polys_by_region = outlines()
    near = dupe_index(venues)
    new_ids = set()
    if changes_path.exists():
        new_ids = {c["i"] for c in load(changes_path).get("changes", []) if c.get("k") == "venue_new"}
    by_region = defaultdict(list)
    for v in venues:
        by_region[v["r"]].append(v)
    report = {}
    for code in sorted(by_region):
        if regions and code not in regions:
            continue
        pins = [v for v in by_region[code] if automatic(v)]
        flagged = {v["i"]: check(v, polys_by_region, near, sport_names) for v in pins}
        counts = {c: sum(1 for f in flagged.values() if c in f) for c in CHECKS}
        # sample: new pins first (changes.json venue_new), then the rest; one RNG per region so adding a region never reshuffles another
        rng = random.Random(f"{seed}:{code}")
        new = sorted((v for v in pins if v["i"] in new_ids), key=lambda v: v["i"])
        old = sorted((v for v in pins if v["i"] not in new_ids), key=lambda v: v["i"])
        pick = rng.sample(new, min(n_sample, len(new)))
        pick += rng.sample(old, min(n_sample - len(pick), len(old)))
        report[code] = {
            "pins": len(by_region[code]), "automatic": len(pins), "new": len(new), "border_checked": code in polys_by_region,
            "counts": counts, "warn": [c for c in CHECKS if pins and (counts[c] / len(pins) > WARN[c])],
            "sample": [(v, flagged[v["i"]], v["i"] in new_ids) for v in pick],
        }
    missing = [c for c in REGIONS if c not in by_region]
    return report, missing


def pct(n, d):
    return f"{n / d:.1%}" if d else "n/a"


def pin_line(v, flags, is_new) -> str:
    name = v["n"] or "(unnamed)"
    where = f"https://www.openstreetmap.org/?mlat={v['y']}&mlon={v['x']}#map=19/{v['y']}/{v['x']}"
    status = "; ".join(f"{k}: {r}" for k, r in flags.items()) or "no flag"
    return f"{v['i']} {name}, {v['c'] or '?'}{' [new]' if is_new else ''}: {status} ({where})"


def text(report, missing, seed) -> str:
    out = [f"Pin accuracy per region (automatic pins only; inferred checks, seed {seed})",
           f"{'region':<7}{'auto':>7}{'new':>5}  " + "  ".join(f"{c:>7}" for c in CHECKS) + "  warn"]
    for code, r in report.items():
        cells = "  ".join(f"{pct(r['counts'][c], r['automatic']):>7}" if (c not in ('border', 'offshore') or r['border_checked']) else f"{'n/a':>7}" for c in CHECKS)
        out.append(f"{code:<7}{r['automatic']:>7}{r['new']:>5}  {cells}  {','.join(r['warn']) or '-'}")
    if missing:
        out.append(f"not in this export (no pins to check yet): {', '.join(missing)}")
    for code, r in report.items():
        if r["sample"]:
            out.append(f"\n{code} sample ({len(r['sample'])} pins, {sum(1 for s in r['sample'] if s[1])} flagged):")
            out += [f"  {pin_line(*s)}" for s in r["sample"]]
    return "\n".join(out)


def markdown(report, missing, seed) -> str:
    """Issue text: scorecard plus only the flagged sample pins (a spot-check list), capped so the issue stays short."""
    out = ["### Pin accuracy per region (inferred, warn only)", "",
           f"Rule checks on every automatic pin in the export, plus a fixed-seed sample (seed `{seed}`, new pins first) to spot-check. "
           "A flag is a lead, not proof. Thresholds warn; nothing blocks a merge. Script: `ci/pin_accuracy.py`.", "",
           "| region | auto pins | new | " + " | ".join(CHECKS) + " | warn |", "|---|---:|---:|" + "---:|" * len(CHECKS) + "---|"]
    for code, r in report.items():
        cells = " | ".join(pct(r["counts"][c], r["automatic"]) if (c not in ("border", "offshore") or r["border_checked"]) else "n/a" for c in CHECKS)
        out.append(f"| {code} | {r['automatic']} | {r['new']} | {cells} | {', '.join(r['warn']) or '-'} |")
    if missing:
        out += ["", f"Not in the export yet: {', '.join(missing)}."]
    flagged = [(code, s) for code, r in report.items() for s in r["sample"] if s[1]]
    if flagged:
        out += ["", f"Flagged sample pins ({len(flagged)}; first 30):"]
        out += [f"- [ ] {code}: {pin_line(*s)}" for code, s in flagged[:30]]
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--region", action="append", type=region_arg, help="region: stored key, id or name (repeatable; IN alone is refused: US-IN or india); default every exported region")
    ap.add_argument("--sample", type=int, default=10)
    ap.add_argument("--seed", default=None)
    ap.add_argument("--venues", type=Path, default=DATA / "venues.json")
    ap.add_argument("--changes", type=Path, default=DATA / "changes.json")
    ap.add_argument("--markdown", action="store_true")
    a = ap.parse_args(argv)
    y, w, _ = dt.date.today().isocalendar()
    seed = a.seed or f"{y}-W{w:02d}"
    regions = [r.upper() for r in a.region] if a.region else None
    report, missing = run(a.venues, a.changes, regions, a.sample, seed)
    if regions:
        missing = [m for m in missing if m in regions]
    print(markdown(report, missing, seed) if a.markdown else text(report, missing, seed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
