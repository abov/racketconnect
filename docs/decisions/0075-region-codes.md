# 0075. Region ids: separate country codes from subdivision codes

Date: 2026-12-18. Status: accepted (owner 2026-12-18, "you decide"). Amends ADR 0068 (region = country + subdivision) and ADR 0071 (India's key).

## Context
Stored region keys share one two-letter namespace: US postal codes for states, Canadian postal codes for provinces, and bare ISO codes for countries (MX, GL, IS, BR). `IN` is Indiana, so India took `IU`. More clashes are certain (DE Delaware/Germany, CO Colorado/Colombia, ID Idaho/Indonesia, AR Arkansas/Argentina, and CA is California vs Canada).

## Decision
1. Every region in `ingestion/regions.json` has a canonical `id` and a `kind`. Country-wide region: `kind` "country", `id` = ISO 3166-1 alpha-2 (`BR`, `MX`, `IN`). State, province or other subdivision: `kind` "subdivision", `id` = ISO 3166-2 with the country prefix (`US-IN`, `US-CA`, `CA-BC`, `DE-BY`). Subdivision ids always carry the prefix, so a country id and a subdivision id can never collide.
2. The stored `region` key (seeds, raw tables, `venues.json`, URLs, workflows, the object key in `regions.json`) is not renamed now. Existing keys are grandfathered aliases. A new region uses its id-derived key (country: the id; subdivision: the part after the prefix) when that key is free in the stored-key space, else the next free two-letter alias, recorded in the entry. India: key `IU`, id `IN`.
3. A country-vs-state clash is resolved only through `id`. Code that must tell a country from a subdivision uses `kind` / `id`, never the bare key.
4. `ci/check_regions.py` (`--config-only`, run in CI) checks: unique `id`, `kind` present, id format matches kind (country `^[A-Z]{2}$`, subdivision `^[A-Z]{2}-[A-Z0-9]{1,3}$`), `country` equals the id prefix, `subdivision` (when set) equals the id, stored keys unique.

## Optional later migration (needs its own owner OK)
Rename stored key = id (`US-CA`, `CA-BC`, `IN`). Not needed for correctness once item 3 holds. It would touch: all seeds with a `region` column, the raw tables and loaders, `app/data/venues.json` and the split exports, region regexes and the country/state pickers in `app/index.html` and `app/start.html`, URL parameters (old links need a redirect map), GitHub workflows and dispatch inputs, `transform/dbt_project.yml` vars and `manual_venue_regions` macros, `ingestion/*.py` file names (`osm_courts_<code>.csv`, `<code>_border.wkt`) and the raw-data release. Cost: several sessions plus a full rebuild and re-export; risk: stale bookmarks and in-flight PRs. Worth doing only if a clash actually blocks a region.
