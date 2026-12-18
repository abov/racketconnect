# 0070. Rest of Canada: pins for the remaining provinces and territories

Date: 2026-12-18. Status: in progress (stage 1, pins only: config done; borders and extracts queued in Actions; no research). Owner asked for "pins for everything for the rest of Canada" 2026-12-18 ("now go"). Extends ADR 0042 (British Columbia), ADR 0057 (Quebec), ADR 0060 (Ontario) and ADR 0050 (pins first, stage 1).

## Decision
- The ten remaining provinces and territories are regions: AB, SK, MB, NB, NS, PE, NL, YT, NT, NU (OSM relations and bounds in `ingestion/regions.json`, config batch 2026-12-17). `defer` is dropped for all ten (owner approval 2026-12-18), so they join the default all-region extracts and `refresh-raw-all.yml`.
- `transform/dbt_project.yml` `regions` carries the same ten boxes, after WI (the checker needs the same order as `regions.json`).
- Canadian pins show the Canada country pick (`app/index.html`), and the start page names the provinces (`app/start.html`, `PROVINCES`).
- Stage 1 only: automatic pins (OSM courts, parents, walls and Overture places) labelled inferred, as ADR 0034 requires. No research passes, no hand-added venues, no events, no parity: a region is not "done" until `ci/region_parity.py --region XX --strict` passes (ADR 0050).

## Order of work
1. Borders: `add-border.yml` for each code (`ab_border.wkt` etc. are not in the `raw-data` release yet; `add-region-raw` has no Census FIPS for these regions, so it cannot make a border itself).
2. Extract: `add-region-raw.yml` for each code, after its border (Overture places and addresses, OSM courts, parents and walls; one PR per region for blank-pin geocodes).
3. Load, build, `make app-data`, export PR; then the home view (`HOME_BOUNDS` / `home_shortcut: "country"`) and the Canadian place lookup (`build_places_lookup.py --ca-divisions` covers only ON and QC today).

## Open
- Borders and extracts for all ten (Actions runs, each serial by the workflow's concurrency).
- Region sentence and About text name the provinces only once their pins are live; the start page's "Covered:" line is not changed before then.
- Places lookup for the ten provinces (`--ca-divisions` is ON and QC only).
- Research passes per region (ADR 0049 order, later sessions, one region each).
