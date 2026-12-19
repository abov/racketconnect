"""Parity audit: what each covered state has, item type by item type, so a new state is never "done" with silent zeros (ADR 0028 parity rule).

Read-only; reads ingestion/regions.json, the seeds, app/data/*.json and the shared raw CSVs. Events and social rows have no region column, so they are
placed through the border polygon (data/raw/*_border.wkt, fetched on first use); venues use the exported region code.

Run: python ci/region_parity.py                 (matrix for every region, zeros marked)
     python ci/region_parity.py --region AZ     (one region, with the "state is done" verdict)
     python ci/region_parity.py --region AZ --strict   (exit 1 if a required item is zero; use before calling a state done)
     python ci/region_parity.py --tiers          (one line per region: its coverage tier T0-T3 and what the next tier still needs; ADR 0068)
     python ci/region_parity.py --stage1 [--region MN]  (ADR 0050: only the data-layer items of a state's first stage, default every state with no OSM relation ID yet; exit 1 on any miss. NOT "done": --strict stays the gate for that)
A required zero that was searched and found empty goes in ci/parity_logged_empty.csv (region, item, evidence, verified_on) and no longer fails --strict.
Checklist and recipe: docs/new_region_checklist.md
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ingestion"))
import overpass  # noqa: E402
import rawdir  # noqa: E402
import manual_venues_io as mv  # noqa: E402
from region_lookup import region_arg  # noqa: E402

REGIONS = json.loads((ROOT / "ingestion" / "regions.json").read_text(encoding="utf-8"))["regions"]
SEEDS = ROOT / "transform" / "seeds"
APP = ROOT / "app"

# Sports every state's pass must at least have searched; a zero is a gap to name (or to log as "searched, empty" in docs/event_group_search.md).
SPORTS = ["Pickleball", "Padel", "Pop Tennis", "Beach Tennis", "Squash", "Table Tennis", "Badminton", "Racquetball"]
# Wall types in the export (`hw.t`): 1-wall and 3-wall handball/wallball courts and backboards, each searched for in every state.
WALL_KINDS = ["one_wall", "three_wall", "backboard"]
# Walled-sport COURTS (frontón/frontenis/pelota, squash, racquetball, 4-wall paddleball) are ordinary venues with those sports, not "hitting walls": the
# wall rows above count only standalone 1-wall/3-wall/backboard/handball structures. Mexico pins its fronton courts as venues (Basque Pelota: Frontenis), so its
# wall rows can be zero while "walled-sport pins" is large; both are shown so a zero is never read as "no walls".
WALLED_SPORTS = ("Squash", "Racquetball", "4-wall Paddleball")
PELOTA_PREFIX = "Basque Pelota"
# Docs that need a section per state (case-insensitive substring of the state's `name` in regions.json).
DOCS = ["docs/event_group_search.md", "docs/public_facility_scan.md", "docs/padel_scan.md", "docs/gym_chain_scan.md"]
# Items that may not be zero before a state is called done (everything else is shown but only reported).
REQUIRED = ["pins", "manual venues", "hitting walls (export)", "one_wall wall pins", "three_wall wall pins", "backboard wall pins", "handball wall pins",
            "hitting walls (OSM)", "walls (hand-added)", "watch events", "social series", "link-outs (hand-added)",
            "street addresses", "zip codes", "places", "outline", "home view fits", "doc sections"]


# Coverage tiers (ADR 0068, proposed): a region ships in steps instead of all-or-nothing parity. Each tier needs the one below it.
#   T1 automatic pins live: inferred (OSM/Overture) pins in the export, the outline drawn and place search working; labelled inferred as everywhere (ADR 0034).
#   T2 public facilities + link-outs: hand-added venues, hand-added booking/drop-in links, and a section in docs/public_facility_scan.md.
#   T3 full parity: every REQUIRED item non-zero or logged empty, i.e. `--strict` passes (docs/new_region_checklist.md).
# Reported only: no CI gate reads the tier yet, and the "done" rule (T3 = --strict) is unchanged.
TIERS = {
    "T1": ["automatic pins", "outline", "places"],
    "T2": ["manual venues", "link-outs (hand-added)", "public facility scan section"],
}
TIER_NAMES = {"T0": "no automatic pins yet", "T1": "automatic pins live", "T2": "public facilities + link-outs", "T3": "full parity"}


def tier(row, required_zeros):
    """(tier, missing items for the next tier) for one region's audit row; required_zeros = the --strict misses."""
    got = "T0"
    for t in ("T1", "T2"):
        miss = [i for i in TIERS[t] if not row[i]]
        if miss:
            return got, miss
        got = t
    return ("T3", []) if not required_zeros else ("T2", required_zeros)


def logged_empty():
    """{region: {item}} from ci/parity_logged_empty.csv: required items that were searched and are empty, each with its evidence and date. A row without both does not count."""
    path = ROOT / "ci" / "parity_logged_empty.csv"
    out = {}
    if path.exists():
        with open(path, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                if r["evidence"].strip() and r["verified_on"].strip():
                    out.setdefault(r["region"].upper(), set()).add(r["item"])
    return out


def region_of(lat, lon):
    return overpass.region_at(lat, lon)   # border polygon (cached WKT), so Las Vegas is NV although it sits inside California's box


def seed(name):
    with open(SEEDS / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def by_coord(rows, lat="lat", lon="lon"):
    c = Counter()
    for r in rows:
        try:
            c[region_of(float(r[lat]), float(r[lon]))] += 1
        except (KeyError, ValueError):
            c["?"] += 1
    return c


def home_view_fits(cfg, margin=0.25):
    """1 if the region's box sits inside app/index.html HOME_BOUNDS with `margin` degrees to spare (a line on the screen edge is hidden by the UI; Arizona's was). Regions far outside it (Hawaii) have their own shortcut: counted as fine. A region with `home_shortcut` in regions.json (Mexico, British Columbia) fits if its `country` is a pick in the search box."""
    west, south, east, north = map(float, re.search(r"HOME_BOUNDS = \[\[(.+?), (.+?)\], \[(.+?), (.+?)\]\]", (APP / "index.html").read_text(encoding="utf-8")).groups())
    s, w, n, e = cfg["bbox"]
    if cfg.get("home_shortcut") == "state":   # Alaska (ADR 0050): the home view cannot frame it; the state picker (STATE_BOUNDS) does
        code = next(c for c, v in REGIONS.items() if v is cfg)
        return int(bool(re.search(rf"\b{code}: \[\[", (APP / "index.html").read_text(encoding="utf-8"))))
    if cfg.get("home_shortcut"):   # a region the home view frames only in part (Mexico, ADR 0034: the home view covers the pilot and the pins, the rest of the country is the Country dropdown) must have its own control in the page
        return int(f'{{code: "{cfg["country"]}", name:' in (APP / "index.html").read_text(encoding="utf-8"))   # the country pick in the search box (the dropdown went in #1211)
    if e < west - 5 or w > east + 5 or n < south - 5 or s > north + 5:
        return 1
    return int(w - west >= margin and s - south >= margin and east - e >= margin and north - n >= margin)


# Stage 1 (ADR 0050): the files that carry the region sentence. Each must use REGION_PHRASE and must not go back to listing every state.
REGION_PHRASE = "parts of the US, Canada, Mexico, Brazil and Iceland"
REGION_FILES = ["app/index.html", "app/llms.txt", "app/manifest.webmanifest", "app/ask.js", "chatbot/run.py", "README.md", ".github/ISSUE_TEMPLATE/report-an-event.yml",
                "transform/models/schema.yml", "transform/models/overview.md", "transform/models/exposures.yml"]


def stage1_audit(codes):
    """{code: {item: 1 or 0}} for the data-layer items only (no venues, seeds or research): config, outline, home view, region text, picker, About note, ZIPs, places, fixtures, border tests."""
    import yaml
    sys.path.insert(0, str(ROOT / "ci"))
    import check_regions
    html = (APP / "index.html").read_text(encoding="utf-8")
    dbt = yaml.safe_load((ROOT / "transform" / "dbt_project.yml").read_text(encoding="utf-8"))["vars"]["regions"]
    outline = {f["properties"]["name"].lower() for f in json.loads((APP / "data" / "state_outline.json").read_text(encoding="utf-8"))["features"]}
    zips = Counter(region_of(*ll) for ll in json.loads((APP / "data" / "zips.json").read_text(encoding="utf-8")).values())
    places = Counter(p[1] for p in json.loads((APP / "data" / "places.json").read_text(encoding="utf-8")))
    overture = (ROOT / "ci" / "fixtures" / "overture_places.csv").read_text(encoding="utf-8")
    text_ok = int(all(REGION_PHRASE in (ROOT / f).read_text(encoding="utf-8") and "Oregon, Washington, Idaho" not in (ROOT / f).read_text(encoding="utf-8") for f in REGION_FILES))
    out = {}
    for code in codes:
        cfg = REGIONS[code]
        s, w, n, e = cfg["bbox"]
        fx = ROOT / "ci" / "fixtures" / f"osm_courts_{code.lower()}.csv"
        fixture = (fx.exists() and f",{code}\n" in fx.read_text(encoding="utf-8").replace("\r", "")) or bool(re.search(rf",US-{code},.*,{code}\s*$", overture, re.M))
        near = lambda lat, lon: s - 1.5 <= lat <= n + 1.5 and w - 1.5 <= lon <= e + 1.5
        out[code] = {
            "config (dbt var = regions.json)": int(dbt.get(code) == overpass.region_dbt_var(code)),
            "outline": int(cfg["name"].replace("_", " ") in outline),
            "home view fits": home_view_fits(cfg),
            "region text (no state list)": text_ok,
            "state picker (STATE_NAMES, STATE_BOUNDS)": int(bool(re.search(rf'\b{code}: "', html)) and bool(re.search(rf"\b{code}: \[\[", html))),
            "About stage-1 note": 1 if cfg.get("relation") else int(f'id="about{code}"' in html),
            "zip codes": int(zips[code] > 0),
            "places": int(places[code] > 0),
            "CI fixture row": int(fixture),
            "border test: city inside": int(any(want == code for _, _, want in check_regions.POINTS)),
            "border test: neighbour or foreign city across a line": int(any(want != code and near(lat, lon) for lat, lon, want in check_regions.POINTS)),
        }
    return out


def audit():
    export = json.loads((APP / "data" / "venues.json").read_text(encoding="utf-8"))
    sport_idx = {s["n"]: i for i, s in enumerate(export["sports"])}
    m = {code: {} for code in REGIONS}
    pins = Counter(v["r"] for v in export["venues"])
    automatic = Counter(v["r"] for v in export["venues"] if v["q"] != "c")   # q: c confirmed/hand-curated name; p, i, u = automatic pins (business listing, inferred, unnamed)
    street = Counter(v["r"] for v in export["venues"] if v.get("a"))   # a: the street address shown (OSM, Overture, official or inferred); "Near <street>" (ns) is not an address
    confirmed = Counter(v["r"] for v in export["venues"] if v["q"] == "c")
    hw = Counter(v["r"] for v in export["venues"] if v.get("hw") is not None)
    wall_pins = [v for v in export["venues"] if isinstance(v.get("hw"), dict)]
    wall_kind = {k: Counter(v["r"] for v in wall_pins if k in v["hw"].get("t", [])) for k in WALL_KINDS}
    handball = Counter(v["r"] for v in wall_pins if "Handball" in v["hw"].get("sp", []))
    walled_idx = {i for n, i in sport_idx.items() if n in WALLED_SPORTS or n.startswith(PELOTA_PREFIX)}
    pelota_idx = {i for n, i in sport_idx.items() if n.startswith(PELOTA_PREFIX)}
    walled_court = Counter(v["r"] for v in export["venues"] if any(p[0] in walled_idx for p in v["p"]))
    pelota_court = Counter(v["r"] for v in export["venues"] if any(p[0] in pelota_idx for p in v["p"]))
    per_sport = {sp: Counter(v["r"] for v in export["venues"] if any(p[0] == sport_idx.get(sp) for p in v["p"])) for sp in SPORTS}

    manual = mv.rows(SEEDS)
    manual_region = {r["venue_key"]: r["region"] for r in manual}
    manual_n = Counter(r["region"] for r in manual)
    walls_manual = Counter(r["region"] for r in seed("manual_walls.csv"))
    walls_osm = Counter()
    walls_file = rawdir.raw_dir() / "osm_walls.csv"
    if walls_file.exists():
        with open(walls_file, encoding="utf-8", newline="") as f:
            walls_osm = Counter(r["region"] for r in csv.DictReader(f))
    events = by_coord(seed("watch_events.csv"))
    social = by_coord(seed("social_events.csv"))
    linkouts = Counter(manual_region.get(r["venue_ref"]) for r in seed("venue_actions.csv") if r["venue_ref_type"] == "manual")
    zips = Counter(region_of(*ll) for ll in json.loads((APP / "data" / "zips.json").read_text(encoding="utf-8")).values())
    places = Counter(p[1] for p in json.loads((APP / "data" / "places.json").read_text(encoding="utf-8")))
    outline = {f["properties"]["name"].lower() for f in json.loads((APP / "data" / "state_outline.json").read_text(encoding="utf-8"))["features"]}
    docs_text = {d: (ROOT / d).read_text(encoding="utf-8").lower() for d in DOCS if (ROOT / d).exists()}

    for code, cfg in REGIONS.items():
        r = m[code]
        r["pins"] = pins[code]
        r["automatic pins"] = automatic[code]
        r["confirmed pins"] = confirmed[code]
        r["street addresses"] = street[code]
        r["manual venues"] = manual_n[code]
        r["hitting walls (export)"] = hw[code]
        for k in WALL_KINDS:
            r[f"{k} wall pins"] = wall_kind[k][code]
        r["handball wall pins"] = handball[code]
        r["walled-sport court pins (fronton, pelota, squash, racquetball)"] = walled_court[code]
        r["of which fronton/frontenis/pelota pins"] = pelota_court[code]
        r["hitting walls (OSM)"] = walls_osm[code]
        r["walls (hand-added)"] = walls_manual[code]
        r["watch events"] = events[code]
        r["social series"] = social[code]
        r["link-outs (hand-added)"] = linkouts[code]
        r["zip codes"] = zips[code]
        r["places"] = places[code]
        r["outline"] = int(cfg["name"].replace("_", " ") in outline)
        r["home view fits"] = home_view_fits(cfg)
        r["doc sections"] = sum(cfg["name"].replace("_", " ") in t for t in docs_text.values())
        r["public facility scan section"] = int(cfg["name"].replace("_", " ") in docs_text.get("docs/public_facility_scan.md", ""))
        for sp in SPORTS:
            r[f"{sp} pins"] = per_sport[sp][code]
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--region", type=region_arg, help="stored key, id or name (AZ, US-AZ, arizona; India = IU, id IN, or name india); a bare code two regions answer to (IN) is refused. python ingestion/region_lookup.py find <text>")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--stage1", action="store_true", help="data-layer items only (ADR 0050); never says a state is done")
    ap.add_argument("--tiers", action="store_true", help="coverage tier per region (ADR 0068); report only")
    a = ap.parse_args()
    if a.stage1:
        codes = [a.region.upper()] if a.region else [c for c, cfg in REGIONS.items() if not cfg.get("relation")]   # default: the stage-1 states (no OSM relation recorded yet)
        m = stage1_audit(codes)
        items = list(next(iter(m.values())))
        w = max(len(i) for i in items)
        print(f"{'':{w}}  " + "  ".join(f"{c:>3}" for c in codes))
        for item in items:
            print(f"{item:{w}}  " + "  ".join(f"{m[c][item]:>3}" for c in codes))
        bad = {c: [i for i in items if not m[c][i]] for c in codes}
        for c in codes:
            print(f"{c}: stage 1 data layer misses: {bad[c] or 'none'}")
        sys.path.insert(0, str(ROOT / "ci"))
        import pin_accuracy   # warn only: never changes the exit code (no owner ruling to block on accuracy)
        acc, absent = pin_accuracy.run(APP / "data" / "venues.json", APP / "data" / "changes.json", codes, 0, "stage1")
        for c in codes:
            if c in acc:
                print(f"{c}: pin accuracy (warn only, inferred): " + ", ".join(f"{k} {pin_accuracy.pct(n, acc[c]['automatic'])}" for k, n in acc[c]["counts"].items())
                      + (f"; WARN {', '.join(acc[c]['warn'])}" if acc[c]["warn"] else ""))
            else:
                print(f"{c}: pin accuracy: no pins in the export yet (run `make app-data`, then `python ci/pin_accuracy.py --region {c} --venues app/data/venues.json`)")
        print("\nStage 1 only: this is not 'done'. Parity needs `--region XX --strict` (ADR 0050). Real OSM borders and relation IDs are checked elsewhere.")
        sys.exit(1 if any(bad.values()) else 0)
    m = audit()
    codes = [a.region.upper()] if a.region else list(m)
    empty_ok = logged_empty()
    bad = {c: [i for i in m[c] if m[c][i] == 0 and i in REQUIRED and i not in empty_ok.get(c, ())] for c in codes}
    if a.tiers:
        for c in codes:
            t, miss = tier(m[c], bad[c])
            nxt = f"; next tier needs: {', '.join(miss)}" if miss else ""
            print(f"{c:>3} {t} {TIER_NAMES[t]} ({m[c]['pins']} pins, {m[c]['automatic pins']} automatic, {m[c]['manual venues']} hand-added){nxt}")
        print("\nTiers are reported only (ADR 0068, proposed); 'done' is still T3 = --strict.")
        return
    items = list(next(iter(m.values())))
    w = max(len(i) for i in items)
    print(f"{'':{w}}  " + "  ".join(f"{c:>7}" for c in codes))
    for item in items:
        note = "   <- required" if item in REQUIRED else ""
        if any(m[c][item] == 0 and item in empty_ok.get(c, ()) for c in codes):
            note += " (logged empty)"
        print(f"{item:{w}}  " + "  ".join(f"{m[c][item]:>7}" for c in codes) + note)
    for c in codes:
        t, _ = tier(m[c], bad[c])
        print(f"\n{c}: coverage tier {t} ({TIER_NAMES[t]}, ADR 0068)", end="")
        zero_sports = [s for s in SPORTS if m[c][f"{s} pins"] == 0]
        print(f"\n{c}: required items at zero: {bad[c] or 'none'}")
        print(f"{c}: sports with no pins (searched and empty, or a gap?): {zero_sports or 'none'}")
    print("\nNot counted here (check by hand, docs/new_region_checklist.md): player_groups, leads, routine source lists, app strings, ask.py, llms.txt, CI fixtures.")
    if a.strict and any(bad.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
