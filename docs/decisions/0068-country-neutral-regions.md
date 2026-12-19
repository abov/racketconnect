# 0068. Country-neutral regions and tiered coverage

Date: 2026-12-17. Status: proposed; boundary part accepted (owner 2026-12-17). Part of `docs/global_scale_plan.md`. Would amend ADR 0014/0050.

## Context
City fill uses US Census boundaries; regions are US states/provinces; a region is "done" only at full CA parity (`docs/new_region_checklist.md`). Blank pins are reverse-geocoded on public Nominatim (~1 req/s).

## Decision (proposed)
Region ids and the country/subdivision split: ADR 0075.

- Boundaries from Overture divisions / OSM admin levels for every country; Census stays as a US cross-check.
- Region = country + subdivision, with language, units and padel guard settings in `regions.json`.
- Coverage tiers shown in the app and parity tool: T1 automatic pins (labelled inferred) live, T2 public facilities + link-outs, T3 full parity. Worldwide expansion ships T1 first; research follows demand (usage, search interest).
- Addresses from Overture addresses first; self-hosted Photon/Nominatim only if volume needs it.
- Owner rule (no new-state sessions) still governs when this starts.

## Consequences
`ci/region_parity.py` gains tiers; one-rule-for-every-region (ADR 0034) unchanged.

## Progress
**2026-12-17, step 1 (data layer only, no new regions):**
- **Tiers in the parity tool.** `python ci/region_parity.py --tiers` prints each region's tier and what the next one needs; the matrix (`--region XX`) prints it too. T1 = automatic (non-confirmed-name) pins + outline + places; T2 = T1 + hand-added venues + hand-added link-outs + a `public_facility_scan.md` section; T3 = `--strict` passes. Reported only: "done" is still T3 = `--strict`, no CI gate reads the tier.
- **Tiers today (export of 2026-12-17):** T3: NV, OR, WA, ID, UT, IA, LA, NY, MA, HI, AZ, NM, TX, MX, BC. T2: CA (backboard wall pins 0 in today's export, a pre-existing `--strict` miss), CO, MO, WY. T1: MN, AR, KS, NE, QC. T0 (no automatic pins yet): OK, SD, ND, MT, ON, GL, IS (the last three have hand-added pins only).
- **Overture vs Census city fill, Nevada and Oregon** (Overture divisions release 2026-12-16.0, `division_area`, class land, same ~100 m simplification as MX/BC; each pin labelled smallest containing place, else county, as `place_from_boundaries.py` does):
  - NV, all 566 pins: 60.2% same label (300 place, 41 county); 39.6% Census place but Overture county only; 1 different place (North Las Vegas pin inside Overture's Las Vegas).
  - OR, all 1,222 pins: 82.5% same (791 place, 217 county); 16.9% county only; 0.3% different place (St. Helens / Saint Helens spelling, Cedar Hills inside Beaverton); 0.2% Overture place where Census has county only.
  - The rows city fill actually wrote (`venue_place_boundary.csv`): NV 40 rows, 65% same, 35% county only; OR 87 rows, 93% same, 7% county only.
  - **Every miss is an unincorporated Census-designated place** (Paradise, Spring Valley, Enterprise, Sunrise Manor in Clark County: the Strip itself; Incline Village; Sunriver, Cedar Mill, Bull Mountain). Overture has 22 NV locality polygons vs 133 Census places (OR 254 vs 426); no same-named macrohood or neighborhood polygon recovers any of them. A miss falls back to the county: coarser, not wrong.
- **Proposal for the owner (not built):** make Overture divisions the boundary source for every non-US region by reading the country and ISO subdivision from `regions.json` in `extract_overture_boundaries.py` (today a hard-coded MX / CA-BC+QC list), same `raw.census_boundaries` table and `place_from_boundaries.py` path. In the US keep Census as the **primary** place source, not only a cross-check, since Overture would turn 17-40% of US pins (35% of Nevada's filled rows) from a town name into a county. Outside the US the county fallback is the honest floor where Overture has no locality. Waiting on the owner's OK before building.

**2026-12-17, owner ruling (relayed by the parent session):** go ahead with the boundary switch as proposed: Overture divisions for every region outside the US, Census boundaries kept for US places.

**2026-12-17, step 2 (boundary switch built):**
- `regions.json` gains `subdivision` (ISO 3166-2) for regions that are one part of a country (BC, QC, ON = CA-BC, CA-QC, CA-ON); a region without it is the whole country (MX, GL, IS).
- `extract_overture_boundaries.py` reads every non-US region from `regions.json` (was a hard-coded MX / BC+QC list) and writes one `census_boundaries_<cc>.csv` per country; `make extract-boundaries-intl` runs it all, `--country XX` one country. Release 2026-12-16.0: CA 194 county + 2,072 place shapes (BC, ON, QC), MX 2,475 + 1,607, IS 61 + 4, GL 1 + 9.
- `place_from_boundaries.py` adds " County" only to Census rows (numeric FIPS), so any ISO-coded Overture unit keeps its plain name without a per-country rule.
- Checked offline against the new CA file: the 3 BC pins still without a city fall in North Vancouver, Vancouver and Vancouver.
- `make load` + `make city-boundaries` (owner go 2026-12-17) wrote those 3 rows to `venue_place_boundary.csv`: every pin has a city again. Open: the `raw-data` release still lacks `census_boundaries_ca/gl/is.csv` (uploaded from Actions, next line). US regions are unchanged.
- **Upload (cloud, 2026-12-17; supersedes the local owner step, owner goal 2026-12-17: no step runs on the owner's machine):** a session cannot upload release assets, so `extract-boundaries.yml` (dispatched with `intl=true`) runs `extract_overture_boundaries.py` in Actions and pushes only the `census_boundaries_<cc>.csv` files to the `raw-data` release (same >10% shrink guard). Then any session's `cloud_bootstrap.py` + `place_from_boundaries.py` should report 0 pins without a city (the 3 BC rows are already in the seed).
