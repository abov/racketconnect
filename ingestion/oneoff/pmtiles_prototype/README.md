# PMTiles prototype (ADR 0067)

Branch-only test of pins served as a PMTiles archive; not part of the app or any `make` target. Results: `docs/decisions/0067-vector-tile-map-data.md` (Progress).

1. `bash ingestion/oneoff/pmtiles_prototype/build.sh DIR` (needs `tippecanoe` >= 2.17) writes `pins.pmtiles` and `pins_cnt.pmtiles` from `app/data/venues.json`.
2. `cp ingestion/oneoff/pmtiles_prototype/pmtiles-test.html DIR`, `python ingestion/split_app_data.py`, then `node ingestion/oneoff/pmtiles_prototype/server.mjs app 8766 DIR` (Pages-like: gzip, byte ranges, max-age=600).
3. `node ingestion/oneoff/pmtiles_prototype/bench.cjs http://localhost:8766 3`: time to first pins drawn and bytes by group, 4x CPU, fast and slow 4G, cold cache per run.
4. `node tile_sizes.mjs DIR/pins.pmtiles` (with `npm i pmtiles@4.3.0`): tiles and bytes per zoom.
