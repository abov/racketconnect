# Scale: what the pipeline reads and how it grows

Three measured checks in one place. Part 1 is how little of a planet-scale source the extracts read. Part 2 is how the build time grows when the data does. Part 3 is what the map downloads. (Merged 2026-11-12 from `scale.md`, `scale.md` and `scale.md`.)

## 1. Planet-scale read: Overture benchmark

Measured 2026-10-28 on Overture release `2026-10-21.0`, DuckDB 1.5.6, Windows AMD64, 8 threads, home internet. Script: `ingestion/oneoff/overture_scale_benchmark.py`; raw numbers: `docs/planet_scale_benchmark.json`.

The two real extracts (`extract_overture_places.py`, `extract_overture_addresses.py`) read the public Overture parquet on S3 with DuckDB range requests. They filter on the CA+NV bounding box and fetch only the byte ranges they need, so a laptop never downloads the planet.

## Results

- **Places:** 16 files, 11.9 GB, 88.4M rows planet-wide. The extract query returned 95,752 rows (before the name/border filter in Python), fetched 289 MB (2.4% of the theme) in 2,670 requests, 50 s.
- **Addresses:** 64 files, 27.7 GB, 475.3M rows. The extract query (address points within one cell of a pin) returned 5.29M rows, fetched 454 MB (1.6% of the theme) in 3,148 requests, 50 s.
- **Buildings (size and row count only, not used by the pipeline):** 512 files, 276.9 GB, 2.53B rows. Counting rows from the parquet footers read 543 MB (0.2%) in 253 s.
- **Three themes together:** 316.5 GB on S3, of which the extracts fetched about 743 MB.

## What this does and does not show

- It shows a pipeline that queries a hundreds-of-GB columnar source in place and pays for about 2% of it. The data we keep is small (a few thousand venues).
- It is not terabyte processing, and the whole Overture release has more themes than the three measured here. Nothing here is streaming; for that see the OSM replication idea under "Not built" below.
- Bytes are the sum of `Content-Length` on every HTTP GET DuckDB logged during the step; retried requests would count twice. The address count depends on the pins in the shared `data/raw` at run time, so it will differ from the last real extract.
- Overture keeps a release about 60 days, so re-running on this release id will eventually fail; omit `--release` to use the newest.

Script: `ingestion/oneoff/overture_scale_benchmark.py` (outside `make`; reads only, writes nothing to `data/raw`). Re-run on a new release only when asked. Rule: report what was measured, labelled with the release id; never quote Overture's published sizes from memory.

## 2. Scaling benchmark (2026-11-02)

`python ingestion/bench_scale.py 1 3 10` copies the DuckDB, replicates the OSM and Overture raw tables N times (each copy shifted on a lat/lon grid so copies never overlap), then times `dbt run`. Seeds stay at 1x, tests are skipped. Machine: 32 GB RAM, laptop, 4 dbt threads.

| Scale | Address rows | `dbt run` | Peak memory | Mart venues | Slowest model |
|---|---|---|---|---|---|
| 1x | 5.3 M | 2.2 min | 5.3 GB | 48 k | `int_venue_address` 34 s |
| 3x | 15.9 M | 15.4 min | 14.8 GB | 140 k | `int_court_parent` 367 s |
| 10x | 53.0 M | 158 min | 13.4 GB | 463 k | `int_court_parent` 3,302 s |

### What it shows
- **It runs at 10x on one laptop, no Spark needed.** The build finished with 13 GB peak (DuckDB spills to disk), but it took 2.6 hours.
- **Time grows about quadratically**: 3x data = 7x time, 10x data = 72x time. `int_court_parent` went 31 s to 3,302 s (106x), `int_venue_address` 34 s to 2,078 s (61x). Replicas sit far apart, so a join that pruned by location would stay linear. This points to nearby-point joins that compare every pair (inference: the model SQL was not read for this note).
- **Fix**: nearby-point joins now bucket points by grid cell and equi-join on the 3x3 block (`transform/macros/grid.sql`), see the rerun below.
- **Browser payload** (superseded by part 3): `venues.json` was about 2.2 MB for about 10k venues. The map now loads a columnar, gzipped `map.json` (~16 KB per 1k venues), so 50k venues is not the tiles threshold any more.
- **Caveat**: "Mart venues" counts every `mart_venue_finder` row, not the exported subset; the old payload column measured that table and is not `venues.json`.

### Rerun after grid bucketing (2026-12-15)
`int_court_parent`, `int_wall_parent`, `int_venue_address`, `int_court_pairs` and `int_manual_venue_match` were already gridded after the first run. The remaining range joins (`stg_osm_courts` dedupe and `int_venue_pairs_15mi` on latitude bands, the `int_place_venue_match` footprint box join, the `mart_market_gaps` 100-mile prefilter) now use the shared `grid_cell` / `grid_offsets` macros. Before/after on today's data: every table identical except last-bit float noise (<1e-13 deg) in averaged venue lat/lon; gold set 0 wrong merges. Cloud container, 15 GB RAM, 4 threads, `python ingestion/bench_scale.py 1 3`:

| Scale | Address rows | `dbt run` before | `dbt run` after | Peak memory after | Slowest after |
|---|---|---|---|---|---|
| 1x | 12.0 M | 0.8 min | 0.7 min | 3.0 GB | `int_venue_address` 5 s |
| 3x | 36.1 M | 2.2 min | 1.3 min | 8.4 GB | `int_venue_address` 16 s |

3x data now takes under 2x the time (`stg_osm_courts` 39 s to under 1 s at 3x). Follow-up (2026-12-15): `int_venue_pairs_15mi` had a fixed 0.30 deg longitude cap, which is under 15 miles north of ~44N; each venue now probes as many longitude cells as its own 15-mile width spans (+23.7k pairs in BC, WA, OR, ID; checked against a brute-force join). `int_wall_clusters` (wall to wall), `dim_wall` (hand-added wall hides OSM walls nearby) and the sports-centre outline check in `stg_osm_walls` (0.001 deg cells) are gridded since 2026-12-15, output identical (1x each ~0.2 s). `mart_venue_closure_signal` (gone OSM element to venue) is gridded since 2026-12-15: 1x 0.43 s to 0.19 s, output identical.

10x, same container, `python ingestion/bench_scale.py 10 --memory-limit 10GB` (DuckDB capped, spills to disk; includes the latitude fix): 120.3 M address rows, **3.8 min** (was 158 min on the 32 GB laptop), 10.6 GB peak for the dbt process, 1.37 M mart venues. Slowest: `int_wall_venue_link` 46 s, `int_venue_address` 44 s, `mart_venue_neighbors` 44 s. 1x to 10x is now about 5x the time. `int_wall_venue_link` is now gridded too (output identical): 10x rerun 3.1 min, slowest `int_venue_address` 47 s, `mart_venue_neighbors` 44 s, `int_venue_pairs_15mi` 24 s; the wall link is no longer in the top 3. `mart_venue_neighbors` and `mart_venue_nearby_sports` now use plain counts instead of `count(distinct)` (pairs are unique per venue, other venue and sport; guarded by `assert_venue_pairs_unique`; output identical): 10x rerun **2.5 min**, 10.5 GB peak, slowest `int_venue_address` 59 s, `int_venue_pairs_15mi` 27 s, `int_court_clusters` 11 s (neighbors 44 s to under 11 s); 1x 0.7 min, 3x 1.0 min.

`int_venue_address` follow-up (2026-12-15). Idea tested first: semi-join the address scan to cells near a venue. The plan showed no pruning (three full scans), but a prefilter would drop almost nothing: 96% of address rows sit in some venue's 3x3 block on the 0.004 deg grid, 99.7% on the 0.012 grid, because the extract only keeps addresses near a pin. What did help, with identical output (except-all both ways at 1x and 10x; `dim_venue`, `mart_venue_finder` unchanged): the 1 km city join probes only pins that every higher source leaves cityless (4.1k of 26.6k), the nearest-address and 5 km picks use `min_by` in place of a window sort, and the nearest join reads coordinates only and looks up the address text for the winners. Model alone on the 10x DB: 43 s to 19.5 s; 1x 4.0 s to 2.5 s. Reruns, same commands: 1x 0.5 min, 3x 0.9 min (`int_venue_address` 6 s, was 16 s), 10x **3.0 min**, 10.6 GB (`int_venue_address` out of the top three; slowest `int_wall_venue_link` 45 s, `mart_venue_neighbors` 35 s, `int_venue_pairs_15mi` 23 s). 10x per-model times swing up to 2x between runs (`int_venue_address` measured 30 s and 58 s on two runs of the earlier, partial version of the change).

All changes on main (#1536, #1540, #1551, #1556, #1559, #1564, #1568), 10x rerun 2026-12-15, same container and command: **2.2 min** (was 158 min), 10.6 GB peak, 1.45 M mart venues; slowest `int_venue_pairs_15mi` 29 s, `int_venue_address` 25 s, `int_court_clusters` 14 s. The 3.0 min run above predates #1551 and #1559 on its branch.

`int_wall_venue_link` check (2026-12-15): already gridded (#1551); on a kept 10x DB the model alone takes 0.15 s (1.4k links from 5.4k wall pins and 295k venues), 0.18 s in the dbt run, so its earlier 45 s readings were time spent alongside other models, not its own join. Nothing to change. That 10x run (main at #1574) took 9.6 min because `int_place_venue_match` took 476 s (1x 1.3 s); the 2.2 min run above has the same place-match code, so this is a single unexplained run, not a confirmed regression: watch it in the next bench.

## 3. Map payload (measured 2026-12-15, 32,175 venues)

GitHub Pages already serves JSON gzipped (no brotli). The map downloads `pins.json` (positions, pin status, main sport) and `map.json` (list, search, filters) together, then `details.json` once pins show. An unfiltered map (`#all`, what Skip opens) draws its pins from `pins.json` before `map.json` arrives; a filtered or shared link waits for both, so no pin a filter would hide ever shows.

- **Sizes:** `venues.json` 7.95 MB raw / 1.42 MB gzip (fallback only). `map.json` 3.90 -> 2.55 MB raw, 568 -> 525 KB gzip after `p` became an index into `pp` (distinct shapes, 2026-12-15). `details.json` 2.03 MB / 596 KB gzip, lazy.
- **Live time to first pins** (Playwright, headless, 4x CPU slowdown, "Skip" on the welcome step, before the `pp` change): fast 4G (9 Mbps, 40 ms) map.json in 2.9 s, pins 6.5 s; slow 4G (1.6 Mbps, 150 ms) map.json 12.8 s, pins 24 s. Parsing map.json takes 83 ms at 4x CPU, so the gap after the download is mostly the basemap (style, sprites, tiles), not the pins.
- **After the `pp` change** (same test, 2 runs): map.json arrives sooner (fast 4G 2.2-2.6 s, slow 4G 11.2 s) but first pins do not move (6.5-7.5 s, 24.1-24.5 s): the basemap is the wait.
- **Basemap trim (2026-12-15):** before the first pins the Liberty style's shaded-relief raster (`natural_earth`, zoom 0-6, faint) downloaded 1.2-2.1 MB of PNGs alongside map.json. `app/index.html` now removes that layer on `style.load` (before any tile request) and preloads the MapLibre module and the style JSON in `<head>`. Measured with the edited page against the live one (2 runs each): basemap bytes before first pins 1.2-2.1 MB -> 0.1-0.4 MB; first pins fast 4G 5.8-6.4 s -> 5.2-5.4 s, slow 4G 24.0-25.5 s -> 18.4 s. **Live after #1545 (2026-12-15):** first pins fast 4G 4.5-5.7 s from page load (3 runs; 3.9-4.5 s of that after the "Skip" click), slow 4G 17.3 s from the "Skip" click (2 runs); no `natural_earth` requests (the old live page made 12-24). What is left before pins on slow 4G: index.html twice on a first visit (the start.html questions, then the map), map.json and the MapLibre library.
- **First visit loads index.html once (2026-12-15):** the first-visit redirect to `start.html` now runs first in `<head>` (it had waited for the unpkg CSS), and start.html links back to `./#...` (the same cache entry as the first load, not `index.html#...`) and prefetches `./` and MapLibre. Local Pages-like test (gzip, max-age=600, 4x CPU, Skip at once): the questions show 0.6 s instead of 0.8-1.0 s, the second index.html comes from cache instead of a second download, first pins unchanged (fast 4G 5.3 s, slow 4G 19.4 s: map.json is the wait); after 8 s on the questions, click to pins 4.0 s (was 4.5) fast, 17.4 s (was 18.4) slow.
- **Live after #1552** (4 runs, no request routing so the cache stays on; GoatCounter blocked with CDP `setBlockedURLs`): the second index.html load comes from cache or the prefetch every time (no second download). After Skip, the MapLibre CSS and the style come from cache, the MapLibre module too after 8 s on the questions, and map.json is a revalidation (0.4-0.7 KB instead of ~525 KB). Timed to the `details.json` request (starts once pins show, not the pins test above), immediate Skip, from page load: slow 4G 14.0 s (baseline 17-18 s to pins), fast 4G 8.9 s (one run; baseline 5.2 s to pins, not like for like). After 8 s on the questions, click to that point: 6.6 s fast, 8.2 s slow. The MapLibre worker module (prefetched on start.html, ~151 KB) also comes from cache after Skip: 3 ms, no body (seen in Playwright context request events; MapLibre starts it from a blob URL, so the page CDP log misses it).
- **Cluster font preload (2026-12-15):** timed to pins actually drawn (index.html patched in flight to expose `map`, Skip at once, 2 runs each), slow 4G first pins took ~18 s, not the ~14 s that details.json's start suggested: map.json arrived at ~7.5 s, but the pins' source waited for the cluster numbers' font (`Noto Sans Regular/0-255.pbf`), which MapLibre requested late and which then queued behind basemap tiles and outlines. index.html now preloads it (start.html prefetches it): slow 4G ~18 s -> 10.1-10.6 s (4 runs), fast 4G unchanged (5.4-5.9 s; there worker clustering is the wait). start.html's map.json is still dropped on an immediate Skip, but it had loaded little by then; deferring the state outlines saved nothing.
- **First pin file (2026-12-15):** `pins.json` 157 KB gzip, `map.json` 525 -> 389 KB (its coordinates and status moved out). Local Pages-like test (gzip, 4x CPU, 2-3 runs, Skip from start.html, timed to pins drawn): the early source is added ~2.5 s before map.json is decoded, but MapLibre's worker must load (~151 KB module, uncached on an immediate Skip) and cluster all 32k points (~1-2 s at 4x CPU) before the draw, and a second `setData` with the same venues re-clustered them; the page now skips it, and the pin glyph and status layers start at zoom 15.5 (they were invisible below). Slow 4G, Skip at once: 8.8-9.3 s -> 7.9-8.6 s; after 8 s on the questions: 7.9-8.5 s -> 4.1-4.3 s. Fast 4G unchanged (~3-4 s: map.json lands before the map is ready). Fetching map.json only after pins.json, or preloading the worker module, saved nothing (bandwidth moves, the clustering stays).
- **Projection** (~16 KB gzip per 1k venues): 50k venues ~0.8 MB, 100k ~1.6 MB, 200k ~3.3 MB gzip (~16 MB raw). Budget in `ci/test_split_data.js --measure`: pins.json + map.json warn past 1.5 MB (~90k venues), CI fails past 3 MB (~180k); pins.json alone warns past 500 KB, fails past 1 MB.
- **Why not PMTiles yet:** pins, clusters, the list, search, "In view", Near me and every filter (sport, Open now, Play/Watch) run on the whole venue list in the browser. Tiles would save download only if those move too: precomputed tile clusters would show wrong counts once a filter is on, and search and the list would still need every venue. At today's size that rewrite buys under a second on fast 4G.
- **When the warning fires:** first try per-region `map.json` files (search index stays global, regions load by viewport), then PMTiles (tippecanoe or a Python writer in `pages.yml`, `pmtiles` protocol in MapLibre, filter expressions on tile properties, unclustered at low zoom or clusters per sport), keeping the JSON path behind a flag until the live check passes.

## Not built (ideas, no work planned)
- OSM minutely replication diffs filtered to CA/NV racket tags, written to `app/data/changes.json` (ADR 0025 step 1; needs its own ADR first, see ADR 0026).
- An Overture release-to-release diff (new and closed places) into the same changes feed.
- NAIP imagery stays dropped (`docs/ml.md`).
