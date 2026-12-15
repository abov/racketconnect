-- mart_venue_neighbors and mart_venue_nearby_sports count int_venue_pairs_15mi rows with plain count(*), not count(distinct), which
-- is only right while each (venue, other venue, sport) appears once there. That holds while every venue has one location per sport in
-- mart_venue_finder (int_venue_pairs_15mi takes distinct venue_id, sport_name, lat, lon): checked here on the small table, not on the pairs.
select venue_id, sport_name, count(distinct (lat, lon)) as locations
from {{ ref('mart_venue_finder') }}
where lat is not null and lon is not null
group by 1, 2
having count(distinct (lat, lon)) > 1
