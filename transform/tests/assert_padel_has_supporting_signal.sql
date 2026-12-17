{{ config(severity='warn') }}
-- Audit signal, not a build gate (owner ruling 2026-12-17: one rule for every region, ADR 0034; was a failing test, exempting MX, BC for a while, QC briefly).
-- From the 2026-10-17 padel audit: most OpenStreetMap `sport=padel` tags (aerial-imagery passes) and name-only matches were wrong
-- (pickleball, backyard courts, pop tennis). Unconfirmed Padel pins still show on the map, labelled inferred like every other automatic pin.
-- Rows returned here are Padel venues resting only on an OSM tag (rung 3-4), an Overture category (5) or a business-name word (6), i.e. no
-- hand-added venue with a club or official page (rung 1) and no owner / community report (rung 2). Confirm the club on its own page
-- (manual_venues or a place_sport_overrides confirm), correct the court with osm_court_sport_overrides.csv, or reject it, to clear a row.
select
    v.venue_name,
    v.city,
    e.best_rung_label
from {{ ref('mart_sport_evidence') }} e
join {{ ref('dim_venue') }} v on v.venue_id = e.venue_id
where e.sport_name = 'Padel'
  and e.best_rung > 2
