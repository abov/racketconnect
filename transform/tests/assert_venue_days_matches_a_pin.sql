{{ config(severity='warn') }}
-- A venue_days row whose pin moved or vanished no longer matches a venue (warn, not fail: CI's small fixture data has none of the real pins; delete or re-key the row).
select o.venue_id, 'no venue at this pin (moved or removed)' as problem
from {{ ref('venue_days') }} o
where not exists (select 1 from {{ ref('dim_venue') }} dv
                  where starts_with(dv.venue_id, trim(o.venue_id)) and abs(dv.lat - o.lat) < 0.0007 and abs(dv.lon - o.lon) < 0.0007)
