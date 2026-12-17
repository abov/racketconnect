# 0067. Vector tiles for map pins

Date: 2026-12-17. Status: proposed. Part of `docs/global_scale_plan.md`.

## Context
`app/data/venues.json` is 11 MB and grows with every region; the phone downloads it whole.

## Decision (proposed)
- Export pins as a PMTiles archive (tippecanoe or DuckDB spatial), served from Pages with HTTP range requests; MapLibre reads it natively.
- Popup details fetched per venue (sharded JSON by id prefix) instead of a global `details.json`.
- Search and filters move to a small per-region index loaded on demand.
- Keep `venues.json` as the data product for `llms.txt`/data dictionary and CI freshness checks.

## Consequences
Rework of filters/search that assume all venues in memory; check offline/Near-me flows. Pages file-size limits must be confirmed before choosing one archive vs per-region archives.

## Progress

**Step 1, measure and prototype (2026-12-17, no app change).** Scripts: `ingestion/oneoff/pmtiles_prototype/` (its README has the steps).

- **Payload today (46,449 venues, gzip -9):** `venues.json` 11.3 MB / 1.96 MB gzip (not loaded by the map); `pins.json` 609 KB / 226 KB; `map.json` 3.18 MB / 533 KB; `details.json` 2.65 MB / 801 KB (lazy); `first_view.json` 74 KB / 12 KB. Before first pins the map loads pins.json (+ first_view.json); map.json follows. At ~16 KB gzip per 1k venues (`docs/scale.md` part 3), pins + map grow linearly: ~3.3 MB at 200k.
- **Pages limits (official docs):** site at most 1 GB, soft bandwidth 100 GB/month, deploy timeout 10 min; git warns at 50 MiB per file and blocks 100 MiB. Pages docs do not mention range requests, but the live site answers them: `Range: bytes=0-99` on `data/venues.json` and `favicon.png` returned `206`, `accept-ranges: bytes`, `content-range` (2026-12-17). Not yet checked: a real `.pmtiles` file on Pages (content type, no gzip on ranges); do it on the first deploy.
- **Archive (tippecanoe 2.49, ~5-8 s):** pins with `k` (venue index), `q`, `s`; clusters precomputed to z10, no point dropped (`-r1`; the default drop rate hid most pins at low zoom). 7.4 MB (~160 B/venue); with per-sport cluster sums for the 25 sports with 200+ venues 9.9 MB. The first view (z2-z4, phone) reads 3-4 range requests, **24-26 KB**, and stays about that size however many venues exist; pins.json is 226 KB today. Unclustered tiles carrying every venue at low zoom are worse than JSON (z0 tile 1.3 MB), and accumulating each sport list onto clusters is too (z0 542 KB): per-sport counts as numbers are the cheap way.
- **Time to first pins** (Playwright, 4x CPU, cold cache, 412x860, Pages-like local server with gzip and ranges, 3 runs): real `index.html#all` fast 4G 2.9-3.4 s, slow 4G 6.1-6.5 s. Bare test page, same style and bounds, today's path (pins.json clustered in the browser) fast 2.2-2.7 s, slow 9.1-9.4 s; PMTiles fast 1.9-2.1 s, slow 6.4-7.0 s; PMTiles with sport counts fast 2.1-2.5 s, slow 5.2-6.9 s. Like for like, tiles save ~0.5 s fast and ~2.7 s slow at today's size; the real page already wins back most of the slow-4G gap with its tuning (first_view.json, basemap held until pins), so the gain today is mostly that first paint stops growing with venue count.

**Recommendation (for the owner; nothing built):**
- **One archive, built in `pages.yml`, not committed** (like pins.json): ~160 B/venue reaches git's 50 MiB warning near ~300k venues, and the archive never enters git. Split by continent only when it nears that; Pages' 1 GB site limit is far off.
- **Hybrid, step 2:** tiles replace pins.json + first_view.json + browser clustering for the map's pins; map.json stays and loads after the first paint for the list, search, "In view", Near me and filters. The sport filter runs on tiles (filter expression on `s`, cluster counts from the per-sport sums); Open now, Play/Watch, access and search switch the pins back to today's GeoJSON source built from map.json (exact counts, as now). Keep the JSON path behind a flag until the live check passes.
- **Visible changes (owner call):** clusters are tippecanoe's (counts and positions differ a little from MapLibre's); a cluster tap zooms in by a fixed step (vector sources have no `getClusterExpansionZoom`). No service worker, so no offline path to break.
- **Later steps, when the `ci/test_split_data.js` budget warns (pins + map.json > 1.5 MB, ~90k venues):** per-region map.json by viewport with a global search index, and details sharded by id prefix instead of one details.json.

**Owner 2026-12-17: build step 2 later.** Start it when `ci/test_split_data.js` warns (pins + map.json > 1.5 MB gzip, ~90k venues) or before ADR 0068 puts automatic pins live in new countries, whichever comes first.
