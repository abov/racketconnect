# Outlines: rest of US and Canada (done), Greenland and Iceland (outline done, regions planned)

## Done: US and Canada

`app/data/us_ca_outline.json` (175 KB, 41 features) draws a light line around every US state, DC and Canadian province or territory that is not a covered region: 29 US (28 states + DC) and 12 Canadian. Covered regions keep their stronger line in `state_outline.json`; the layer style matches Mexico's (`mx_state_outline.json`). Source: Overture divisions `region` polygons (CDLA-Permissive), class `land`. Rebuild with `python ingestion/build_us_ca_outline.py` (it clears the sandbox's placeholder AWS keys itself). Tolerance 3 km, 10 km north of 55 N. When a region joins `regions.json`, rerun it: `ci/check_regions.py` fails while the file still holds a covered region. Where two outlines meet (a covered state against a new one) the two sources can sit a few hundred metres apart; the lines are light and drawn under the pins.

## Done: Greenland and Iceland outline (step 1)

`app/data/is_gl_outline.json` (39 KB, 13 features: IS-1 to IS-8, GL-AV, GL-KU, GL-QE, GL-QT, GL-SM), drawn as a layer in `app/index.html` with the same light line as the US/Canada and Mexico outlines. Rebuild with `python ingestion/build_is_gl_outline.py` (Overture 2026-11-18.0, class `land`). Tolerance 0.1 degrees and islands under 0.3 deg2 dropped for Greenland; 0.01 degrees and islands over 0.0003 deg2 kept for Iceland (Westman Islands, Grimsey stay). Pituffik (no ISO code) is dropped. Names are Overture's primary names (Icelandic, Greenlandic). `ci/check_regions.py` (`check_is_gl_outline`) wants 13 lines minus the country that has its own region (`GL`, `IS`), so rerun the script when one joins.

## Plan: Greenland and Iceland

Both have first-level divisions like a state or province, and Overture has `region` polygons for both (checked against release 2026-11-18.0).

| | Iceland (IS) | Greenland (GL) |
|---|---|---|
| Status | Sovereign country | Self-governing territory of Denmark (`dependency` in Overture) |
| First level | 8 regions (landshlutar, statistical, ISO IS-1 to IS-8) | 5 municipalities (kommuner, ISO GL-AV, GL-KU, GL-QE, GL-QT, GL-SM) |
| Overture polygons | 8 `region` rows | 5 `region` rows + Pituffik (US Space Force base, no ISO code) |
| Below that | 64 municipalities (`county` in Overture) | 1 `county` row (Qassiarsuk); the rest are settlements |

1. **Outline first (small, no data work). Done, see above.** Extend `build_us_ca_outline.py` (or a sibling `build_is_gl_outline.py`) to write `app/data/is_gl_outline.json`: 8 + 5 features, same light style. Drop Pituffik from the line or label it "Pituffik (US base)". Greenland needs a coarser tolerance (about 0.1 degrees, like Nunavut) or it passes 50 KB alone. Island groups (Westman Islands, Grimsey) stay: they are small and few. Add a count check next to `check_us_ca_outline` (13 expected).
2. **Decide scope with the owner before any pins.** The map's home view and the region list cover the western US, Texas, BC and Mexico (ADR 0014, 0028, 0034, 0042); the owner has paused new-state sessions (2026-11-13), and a new country needs an ADR (the Mexico one is ADR 0034). Both are far from the current map, so they stay outlines only until the owner rules.
3. **If the owner says go:** one region per country (like `MX`), `fips` blank, `country` set (`IS`, `GL`), `home_shortcut` like Mexico's, OSM relation IDs checked on Overpass (Iceland 299133, Greenland 2184073 to verify), then `docs/new_region_checklist.md` (country section). Iceland first: about 380,000 people and the larger venue base to find; research it before promising coverage. Greenland: about 56,000 people; expect few pins and sources in Danish and Greenlandic.
4. **Sports and sources (public pages only).** Iceland: the tennis, badminton, squash, padel and table-tennis federations (TSÍ, BSÍ, SSÍ, PSÍ, BTÍ) and club pages; Overture and OSM for the automatic layer. Greenland: municipality sports pages and Danish federations that list Greenland clubs. Language of `rules` text per the new-region checklist.
5. **Subregion key.** Use the ISO 3166-2 code (`IS-1`, `GL-SM`) in `venue_subregion.csv`, as Mexico does, so a per-region coverage mart works unchanged.

Open question for the owner: outline only, or full regions (steps 3 to 5)? Until then nothing beyond step 1 starts.
