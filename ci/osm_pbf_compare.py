"""TEMP (validation only, not merged): compare an Overpass-made raw file with the Geofabrik-made one (ids and positions)."""
import csv, sys, math
def rows(p, region=None):
    with open(p, newline="", encoding="utf-8") as f:
        return {(r["osm_type"], r["osm_id"]): r for r in csv.DictReader(f) if not region or r.get("region") == region}
old, new = rows(sys.argv[1], sys.argv[3] if len(sys.argv) > 3 else None), rows(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
both = old.keys() & new.keys()
print(f"{sys.argv[2]}: overpass {len(old):,}  geofabrik {len(new):,}  both {len(both):,}  overpass-only {len(old.keys()-new.keys()):,}  geofabrik-only {len(new.keys()-old.keys()):,}")
for lab, ks, src in (("overpass-only", sorted(old.keys()-new.keys())[:8], old), ("geofabrik-only", sorted(new.keys()-old.keys())[:8], new)):
    for k in ks: print("  ", lab, k, {c: src[k].get(c) for c in ("name", "sport", "leisure", "kind", "lat", "lon", "minlat")})
la = "lat" if "lat" in next(iter(old.values()), {}) else "minlat"; lo = "lon" if la == "lat" else "minlon"
far = [k for k in both if abs(float(old[k][la]) - float(new[k][la])) + abs(float(old[k][lo]) - float(new[k][lo])) > 0.001]
print(f"  position differs > ~100 m: {len(far)} {far[:5]}")
