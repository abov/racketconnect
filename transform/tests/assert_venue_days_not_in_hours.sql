-- A venue has either a venue_hours row (its days come from the hours) or a venue_days row, never both: nothing is entered twice (ADR 0053).
-- To add hours to a days-only venue, move the row into venue_hours.csv and delete it from venue_days.csv.
select d.venue_id, 'venue has a venue_hours row too: delete the venue_days row' as problem
from {{ ref('venue_days') }} d
join {{ ref('venue_hours') }} h on left(trim(d.venue_id), 10) = left(trim(h.venue_id), 10)
