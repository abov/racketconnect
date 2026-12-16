-- Helper for the market marts: per (venue, sport listed at ANOTHER venue within 15 miles, straight-line, not drive time) the number of
-- such venues within 15 and 5 miles and the nearest distance. Aggregated in the join instead of storing every pair (110 M rows at 10x,
-- docs/scale.md). Plain count(*): the join yields one row per (venue, other venue, sport) because a venue has one location per sport
-- (assert_venue_pairs_unique).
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

-- grid cells (macros/grid.sql): 0.22 deg of latitude (>= 15 miles) by 0.30 deg of longitude. 15 miles of longitude widens with
-- latitude (0.28 deg at 40N, 0.45 at 58N in BC, 0.52 at 64N in Iceland), so each venue probes its own row and the 2 next to it, and
-- as many longitude cells as its own 15-mile half-width `w` spans: still an equi-join, and no pair is cut off north of ~44N.
-- `w` uses cos(a.lat), the same factor distance_mi uses, so the prefilter never drops a pair the exact test would keep.
probe as (
    select venue_id, lat, lon, w,
           {{ grid_cell('lat', 0.22) }} + dy.d as ny,
           x.nx
    from (select *, 15 * 1609.344 / (111320 * cos(radians(lat))) as w from venues) v
    cross join {{ grid_offsets() }} dy,
    unnest(generate_series({{ grid_cell('lon - w', 0.30) }}, {{ grid_cell('lon + w', 0.30) }})) as x(nx)
),

vs_cells as (
    select *, {{ grid_cell('lat', 0.22) }} as cy, {{ grid_cell('lon', 0.30) }} as cx
    from vs
)

select
    a.venue_id,
    b.sport_name,
    count(*)                                                                          as venues_15mi,
    count(*) filter (where {{ distance_mi('a.lat', 'a.lon', 'b.lat', 'b.lon') }} <= 5) as venues_5mi,
    min({{ distance_mi('a.lat', 'a.lon', 'b.lat', 'b.lon') }})                        as nearest_mi
from probe a
join vs_cells b
  on b.cy = a.ny
 and b.cx = a.nx
 and b.venue_id <> a.venue_id
where abs(b.lat - a.lat) < 0.22      -- 15 miles is ~0.217 degrees of latitude: cheap prefilter before the exact distance
  and abs(b.lon - a.lon) <= a.w      -- 15 miles of longitude at this venue's latitude
  and {{ distance_mi('a.lat', 'a.lon', 'b.lat', 'b.lon') }} <= 15
group by 1, 2
