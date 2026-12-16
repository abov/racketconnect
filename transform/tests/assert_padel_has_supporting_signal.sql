-- Guard rail from the 2026-10-17 padel audit: most OpenStreetMap `sport=padel` tags (aerial-imagery passes) and name-only matches were wrong
-- (pickleball, backyard courts, pop tennis). A Padel venue must rest on a person's evidence: a hand-added venue with a club or official page
-- (rung 1 confirmed) or an owner / community report (rung 2 reported). An OSM tag alone (rung 3-4), an Overture category (5) or a business-name
-- word (6) is not enough: confirm the club on its own page (manual_venues.csv or a place_sport_overrides confirm), correct the court with
-- osm_court_sport_overrides.csv, or reject it. Rows returned here are Padel venues with no such evidence.
-- Mexico is exempt (owner 2026-11-05, ADR 0034: unverified automatic pins are shown there with their inferred labels; Monterrey 2026-11-12).
-- British Columbia is no longer exempt (owner 2026-12-08, ADR 0042): same rule as California.
-- Quebec is exempt for now (owner 2026-12-16, ADR 0057): its 5 name-keyword padel pins (Laval, Montreal, Dorval) show labelled inferred until the Quebec research pass confirms the clubs.
select
    v.venue_name,
    v.city,
    e.best_rung_label
from {{ ref('mart_sport_evidence') }} e
join {{ ref('dim_venue') }} v on v.venue_id = e.venue_id
where e.sport_name = 'Padel'
  and e.best_rung > 2
  and coalesce(v.region, '') not in ('MX', 'QC')
