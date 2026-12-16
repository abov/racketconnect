"""Split app/data/venues.json into the three files the map loads: data/pins.json first, data/map.json, then data/details.json.

Why (2026-11-25): phones downloaded and parsed the whole 6 MB venues.json before the map showed anything. The map needs
only what draws pins, the list, search and filters; addresses, website links, notes and ids wait until a popup opens.

- map.json: every top-level list of venues.json except `venues`, plus `vc` = the venues by column ("columnar"), in the same order:
  `q` as one string (one letter per venue), `dy`/`dx` = lat/lon in 1e-5 degrees as differences from the previous venue (small
  numbers compress well), `w` = indexes of venues with a website, every field every venue has as a list (`n` `c` `r` `f` `p` `o`),
  `p` (per-sport play/access rows) as an index into `pp`, the list of distinct `p` values (2026-12-15: most venues share a
  few shapes; cut map.json 3.9 -> 2.5 MB raw, 568 -> 525 KB gzip at 32k venues), and every other field as a sparse
  {index: value} map (a missing key means "not known", so it stays missing). A field not listed
  in DETAIL goes here, so a new export field is never lost.
- pins.json (2026-12-15): what the first pins draw from, so an unfiltered map shows pins before map.json arrives: `len`,
  `dy`/`dx`/`q` (moved here from map.json, not copied), `s` = each venue's main sport (index into `sn`, the sport names; the
  first sport with the most courts, the map's pin glyph rule; -1 none), `up`/`ul` = indexes of not-yet-open / directory-only
  venues, `ha` = {index: wall access} for hitting-wall venues (kd "w"; "" = not known).
- details.json: the DETAIL fields the same way (`i` ids, `a`, `w` website URLs, `s`, ... ).
- first_view.json (2026-12-16, PR #1647): then ingestion/first_view.mjs (node) writes the clusters of tile zooms 0-4 from pins.json with
  MapLibre's own clustering code, so an unfiltered first load draws them before the 32k-point source is clustered. If node or the
  MapLibre download fails, the file is removed (not left stale) and the map clusters the pins itself, as before.
app/venue-data.js turns them back into venue objects; ci/test_split_data.js checks the round trip equals venues.json exactly.

None of them is committed (.gitignore): venues.json stays the one source. `make app-data` and the Pages workflow run this.
Usage: python ingestion/split_app_data.py [--src app/data/venues.json] [--out app/data]
"""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DENSE = ("n", "c", "r", "f")                # every venue has these (and `p`, written as indexes into `pp`)
DETAIL = {"i", "a", "w", "oh", "ru", "ad", "ai", "ap", "h", "ns", "al", "cd", "ud", "cn", "rn", "sr", "s", "fs", "hv"}   # popup-only; `w` keeps a flag in map.json
SCALE = 100000                                # coordinates are exported with 5 decimals


def j(x) -> str:
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"))


def to_int(v: float) -> int:
    n = round(v * SCALE)
    if n / SCALE != v:
        raise SystemExit(f"coordinate {v} has more than 5 decimals; raise SCALE in split_app_data.py and app/venue-data.js")
    return n


def main_sport(p: list) -> int:
    """The first sport with the most courts (missing = 0): index.html's pinFamily, a stable sort by courts, descending."""
    best, most = -1, None
    for row in p:
        if most is None or (row[1] or 0) > most:
            best, most = row[0], row[1] or 0
    return best


def split(doc: dict) -> tuple[dict, dict, dict]:
    venues = doc["venues"]
    vc: dict = {"len": len(venues)}
    for k in DENSE:
        vc[k] = [v[k] for v in venues]
    vc["q"] = "".join(v["q"] for v in venues)
    if len(vc["q"]) != len(venues):
        raise SystemExit("every venue needs a one-letter q")
    dy, dx, py, px = [], [], 0, 0
    for v in venues:
        y, x = to_int(v["y"]), to_int(v["x"])
        dy.append(y - py); dx.append(x - px); py, px = y, x
    pins = {"len": len(venues), "dy": dy, "dx": dx, "q": vc.pop("q"), "s": [main_sport(v["p"]) for v in venues],
            "sn": [sp["n"] for sp in doc["sports"]],
            "up": [n for n, v in enumerate(venues) if v.get("up")], "ul": [n for n, v in enumerate(venues) if v.get("ul")],
            "ha": {n: (v.get("hw") or {}).get("ac") or "" for n, v in enumerate(venues) if v.get("kd") == "w"}}
    vc["w"] = [n for n, v in enumerate(venues) if v.get("w")]
    shapes: dict[str, int] = {}
    vc["pp"], vc["p"] = [], []
    for v in venues:
        key = j(v["p"])
        if key not in shapes:
            shapes[key] = len(vc["pp"]); vc["pp"].append(v["p"])
        vc["p"].append(shapes[key])
    det: dict = {"len": len(venues), "i": [v["i"] for v in venues]}
    known = set(DENSE) | {"q", "y", "x", "i", "p"}
    keys = {k for v in venues for k in v} - known
    for k in sorted(keys):
        dest = det if k in DETAIL else vc
        if dest is vc and k in ("len", "q", "dy", "dx", "w", "pp"):
            raise SystemExit(f"venue field {k!r} clashes with a map.json column name; rename it in split_app_data.py and app/venue-data.js")
        if all(k in v for v in venues):
            dest[k] = [v[k] for v in venues]                              # on every venue (a, w, o, s): a plain column
        else:
            dest[k] = {n: v[k] for n, v in enumerate(venues) if k in v}   # absent means "not known", so keep it absent
    core = {k: val for k, val in doc.items() if k != "venues"}
    core["vc"] = vc
    return core, det, pins


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--src", default=str(ROOT / "app" / "data" / "venues.json"))
    ap.add_argument("--out", default=str(ROOT / "app" / "data"))
    a = ap.parse_args()
    doc = json.loads(Path(a.src).read_text(encoding="utf-8"))
    core, det, pins = split(doc)
    out = Path(a.out)
    (out / "pins.json").write_text(j(pins), encoding="utf-8")
    (out / "map.json").write_text(j(core), encoding="utf-8")
    (out / "details.json").write_text(j(det), encoding="utf-8")
    print(f"pins.json {(out / 'pins.json').stat().st_size:,} bytes, map.json {(out / 'map.json').stat().st_size:,} bytes, details.json {(out / 'details.json').stat().st_size:,} bytes "
          f"({len(doc['venues']):,} venues; from {Path(a.src).name}, {Path(a.src).stat().st_size:,} bytes)")
    if shutil.which("node"):
        subprocess.run(["node", str(ROOT / "ingestion" / "first_view.mjs"), "--data", str(out)], check=False)
    else:
        (out / "first_view.json").unlink(missing_ok=True)
        print("first_view.json skipped: node not found (the map clusters the pins itself)")


if __name__ == "__main__":
    main()
