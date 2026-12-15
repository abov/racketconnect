# 0054. Greenland: one region `GL`

Date: 2026-12-15. Status: in progress (data layer and outline done; research, extract and parity open). Owner "go, run the GL region task" 2026-12-15; overrides the 2026-11-13 pause on new-state sessions for this country only (Iceland is not part of it). Extends ADR 0034 (Mexico) and `docs/greenland_iceland_plan.md`.

## Decision
- One region `GL` for the whole territory, modelled on `MX`: OSM relation 2184073 (Kalaallit Nunaat, admin_level 2, checked 2026-12-15), `fips` blank, `country` GL, `home_shortcut` "country" (Country dropdown), `defer` true (bbox 24 x 64 degrees, mostly ice; a Greenland-only extract needs the owner's go).
- Subregion key = ISO 3166-2 (GL-AV, GL-KU, GL-QE, GL-QT, GL-SM) in `venue_subregion.csv`.
- Outline: country line in `state_outline.json`; the 5 municipality lines leave `is_gl_outline.json`.
- Language of `rules` text: English, local names (Danish/Greenlandic) kept, as for Mexico and BC.
- Sources: public pages only (municipality sports pages, Grønlands Idrætsforbund and the racket federations). Overture + OSM only; no Google data; operator is not venue.

## Open
Hand-added venues, link-outs, events, walls, doc sections, ZIP/places, extract, build and `region_parity.py --region GL --strict`. See the PR.
