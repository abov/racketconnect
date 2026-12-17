#!/usr/bin/env bash
# ADR 0067 prototype: build pins.pmtiles (clusters precomputed to z10, no point dropped: -r1) and pins_cnt.pmtiles (+ per-sport cluster sums).
# Needs tippecanoe >= 2.17 (PMTiles output; apt package `tippecanoe` 2.49 used). Writes into the directory given (default: this one).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); out=${1:-$here}
python "$here/pins_geojson.py" "$out/pins.geojsonseq"
python "$here/pins_geojson.py" --counts "$out/pins_cnt.geojsonseq"
common=(-q -f -l pins -Z0 -z14 -r1 --cluster-distance=40 --cluster-maxzoom=10 --no-tile-size-limit -P)
tippecanoe "${common[@]}" -o "$out/pins.pmtiles" "$out/pins.geojsonseq"
sums=$(grep -o '"c[0-9]*"' "$out/pins_cnt.geojsonseq" | sort -u | tr -d '"' | sed 's/.*/--accumulate-attribute=&:sum/' | tr '\n' ' ')
# shellcheck disable=SC2086
tippecanoe "${common[@]}" $sums -o "$out/pins_cnt.pmtiles" "$out/pins_cnt.geojsonseq"
ls -l "$out"/*.pmtiles
