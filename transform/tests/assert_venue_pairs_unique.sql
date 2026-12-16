-- int_venue_sport_nearby_15mi counts its join rows with plain count(*), not count(distinct other venue), which is only right while each
-- (venue, other venue, sport) appears once in that join. That holds while every venue has one location per sport in mart_venue_finder
-- (the model takes distinct venue_id, sport_name, lat, lon): checked here on the small table.
-- Second part: (venue_id, sport_name) is unique in the model itself.
select 'several_locations' as problem, venue_id, sport_name, count(distinct (lat, lon)) as n
from {{ ref('mart_venue_finder') }}
where lat is not null and lon is not null
group by 2, 3
having count(distinct (lat, lon)) > 1

union all

select 'duplicate_nearby_row', venue_id, sport_name, count(*)
from {{ ref('int_venue_sport_nearby_15mi') }}
group by 2, 3
having count(*) > 1
