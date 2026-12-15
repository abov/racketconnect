{{ config(severity='warn') }}
-- Days go stale (new owner, new schedule). Warn when a row has not been re-read for 90 days (re-check the page and re-date it, or delete the row).
select venue_id, days, verified_on
from {{ ref('venue_days') }}
where cast(verified_on as date) < current_date - 90
