"""ADR 0067 prototype: app/data/venues.json -> newline GeoJSON for tippecanoe (pins only: index k, status q, main sport s).

--counts adds c<sport>=1 for every sport with >= 200 venues, so tippecanoe can sum per-sport counts onto its clusters.
Usage: python ingestion/oneoff/pmtiles_prototype/pins_geojson.py [--counts] OUT.geojsonseq  (then build.sh)
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
counts = "--counts" in sys.argv
out_path = [a for a in sys.argv[1:] if not a.startswith("--")][0]
doc = json.loads((ROOT / "app" / "data" / "venues.json").read_text(encoding="utf-8"))
per_sport = collections.Counter(r[0] for v in doc["venues"] for r in v["p"])
top = {k for k, n in per_sport.items() if n >= 200}
with open(out_path, "w", encoding="utf-8") as out:
    for n, v in enumerate(doc["venues"]):
        best, most = -1, None                      # main sport: first sport with the most courts (split_app_data.main_sport)
        for r in v["p"]:
            if most is None or (r[1] or 0) > most:
                best, most = r[0], r[1] or 0
        props = {"k": n, "q": v["q"], "s": best}
        if counts:
            props.update({f"c{r[0]}": 1 for r in v["p"] if r[0] in top})
        out.write(json.dumps({"type": "Feature", "geometry": {"type": "Point", "coordinates": [v["x"], v["y"]]}, "properties": props},
                             separators=(",", ":")) + "\n")
print(f"{len(doc['venues']):,} pins -> {out_path}" + (f" ({len(top)} sport count fields)" if counts else ""))
