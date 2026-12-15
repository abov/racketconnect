# 0056. New York and Massachusetts join the map (stage 1)

Date: 2026-12-15. Status: accepted (owner, 2026-12-15: add New York and Massachusetts, pins first). Amends ADR 0049 (scope: the 14 western and central states) and ADR 0050 (stage 1 applies to these two as well), and the 2026-11-13 "no new-state sessions" ruling for these two states only. Every other rule carries over unchanged (ADR 0034 inferred-pin rule, no Google Places, no owner logins, project User-Agent only).

## Decision
- Two more US states are in scope, all of each: **New York** and **Massachusetts**. Neither is in ADR 0049's list; the region sentence becomes "the western, central and northeastern US, British Columbia and parts of Mexico".
- Each follows ADR 0050: stage 1 (data layer, automatic pins from OSM + Overture, labelled inferred, "automatic pins only: research not done") now; stage 2 (parity, `ci/region_parity.py --region XX --strict`) in a later session per state.
- No other eastern state is added by this ADR.

## Built
- New York stage 1 (2026-12-15): OSM relation 61320 verified on Overpass; data layer and automatic pins (see the PR).
- Massachusetts stage 1 (2026-12-15, own session): OSM relation 61315 verified on Overpass; data layer (bbox covers Cape Cod, Martha's Vineyard and Nantucket; border points for Boston, Providence RI and the NH, CT, VT and NY edges) and automatic pins (see the PR).

## Open
- Stage 2 for both states; stage 2 order is the owner's call.
