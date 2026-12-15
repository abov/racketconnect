-- Helper for the market marts: every (venue, sport at ANOTHER venue) pair within 15 miles, straight-line (not drive time).
-- Only sports a venue is directly listed for count: sports that exist only as an "also played" inference (sport_also_played, e.g. Frescotennis
-- on every tennis court) would inflate every number, so they are left out here.
with vs as (
    select distinct venue_id, sport_name, lat, lon
    from {{ ref('mart_venue_finder') }}
    where lat is not null
      and lon is not null
      and sport_name not in (select trim(also_sport) from {{ ref('sport_also_played') }})
),

venues as (
    select venue_id, any_value(lat) as lat, any_value(lon) as lon
    from vs
    group by 1
),

-- grid cells as big as the prefilter (0.22 deg lat, 0.30 deg lon; macros/grid.sql): each venue probes its own and the 8 neighbouring cells, an equi-join
probe as (
    select venue_id, lat, lon,
           {{ grid_cell('lat', 0.22) }} + dy.d as ny,
           {{ grid_cell('lon', 0.30) }} + dx.d as nx
    from venues
    cross join {{ grid_offsets() }} dy
    cross join {{ grid_offsets() }} dx
),

vs_cells as (
    select *, {{ grid_cell('lat', 0.22) }} as cy, {{ grid_cell('lon', 0.30) }} as cx
    from vs
)

select
    a.venue_id,
    b.venue_id  as other_venue_id,
    b.sport_name,
    {{ distance_mi('a.lat', 'a.lon', 'b.lat', 'b.lon') }}  as dist_mi
from probe a
join vs_cells b
  on b.cy = a.ny
 and b.cx = a.nx
 and b.venue_id <> a.venue_id
where abs(b.lat - a.lat) < 0.22      -- 15 miles is ~0.217 degrees of latitude: cheap prefilter before the exact distance
  and abs(b.lon - a.lon) < 0.30      -- ~0.28 degrees of longitude at 40N
  and {{ distance_mi('a.lat', 'a.lon', 'b.lat', 'b.lon') }} <= 15
