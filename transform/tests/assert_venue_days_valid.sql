-- seeds/venue_days.csv: days a venue's page states. Each row needs a dated quote and an https page.
-- Whether `days` is a valid day selector is checked by ci/check_venue_days.py (the same parser the export uses).
select venue_id, 'evidence or verified_on missing' as problem
from {{ ref('venue_days') }} where coalesce(trim(evidence), '') = '' or try_cast(verified_on as date) is null
union all
select venue_id, 'source is not an https page'
from {{ ref('venue_days') }} where not starts_with(lower(trim(source)), 'https://')
union all
select venue_id, 'days is empty'
from {{ ref('venue_days') }} where coalesce(trim(days), '') = ''
