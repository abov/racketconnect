# 0068. Country-neutral regions and tiered coverage

Date: 2026-12-17. Status: proposed. Part of `docs/global_scale_plan.md`. Would amend ADR 0014/0050.

## Context
City fill uses US Census boundaries; regions are US states/provinces; a region is "done" only at full CA parity (`docs/new_region_checklist.md`). Blank pins are reverse-geocoded on public Nominatim (~1 req/s).

## Decision (proposed)
- Boundaries from Overture divisions / OSM admin levels for every country; Census stays as a US cross-check.
- Region = country + subdivision, with language, units and padel guard settings in `regions.json`.
- Coverage tiers shown in the app and parity tool: T1 automatic pins (labelled inferred) live, T2 public facilities + link-outs, T3 full parity. Worldwide expansion ships T1 first; research follows demand (usage, search interest).
- Addresses from Overture addresses first; self-hosted Photon/Nominatim only if volume needs it.
- Owner rule (no new-state sessions) still governs when this starts.

## Consequences
`ci/region_parity.py` gains tiers; one-rule-for-every-region (ADR 0034) unchanged.
