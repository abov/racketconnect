-- Fails (one row) if int_venue_sport_nearby_15mi is empty. A broken grid probe (e.g. a precedence slip in macros/grid.sql)
-- silently returns no rows, and every other test on the market marts still passes on empty input.
select 'int_venue_sport_nearby_15mi is empty' as problem
where not exists (select 1 from {{ ref('int_venue_sport_nearby_15mi') }})
