{{ config(severity='warn') }}
-- A venue_days row hides the OSM hours of the same venue (the mart shows the page's days and no OSM text). Warn so a person can decide:
-- if the page also gives times, move the row to venue_hours.csv; otherwise the OSM hours are dropped on purpose.
select dv.venue_id, v.opening_hours as osm_hours, o.days
from {{ ref('venue_days') }} o
join {{ ref('dim_venue') }} dv
  on starts_with(dv.venue_id, trim(o.venue_id)) and abs(dv.lat - o.lat) < 0.0007 and abs(dv.lon - o.lon) < 0.0007
join {{ ref('int_venue_court') }} v on v.venue_id = dv.venue_id
where v.opening_hours is not null
