-- Links each hitting-wall map pin to the one court venue it stands at (ADR 0032): the wall becomes a feature of that venue
-- ("Hitting walls on site") and its sports join the venue's. A wall pin links to at most one venue: the venue whose name equals the
-- pin's `near_venue_name` (within `wall_venue_link_name_radius_m`), else the nearest venue within `wall_venue_link_radius_m`; no match,
-- no link, and the pin is a venue of its own (int_wall_venue).
-- Only court venues the app lists (the ones in int_venue_sport_courts) can be linked. Names are matched on the venue's own name; the
-- computed display name (int_venue_display_name) only adds a position suffix to same-name pins, which a wall's `near_venue_name` never has.
with venues as (
    select
        v.venue_id,
        lower(trim(v.venue_name)) as shown_name,
        v.lat,
        v.lon
    from {{ ref('int_venue_court') }} v
    where v.venue_id in (select venue_id from {{ ref('int_venue_sport_courts') }})
      and v.lat is not null and v.lon is not null
),

candidates as (
    select
        w.wall_key,
        v.venue_id,
        coalesce(lower(trim(w.near_venue_name)) = v.shown_name, false) as name_match,
        sqrt(
              power((w.lat - v.lat) * 110540, 2)
            + power((w.lon - v.lon) * cos(radians(w.lat)) * 111320, 2)
        ) as distance_m
    from (
        select *, {{ grid_cell('lat', 0.01) }} + dy.d as ny, {{ grid_cell('lon', 0.01) }} + dx.d as nx
        from {{ ref('mart_wall_pins') }}
        cross join {{ grid_offsets() }} dy
        cross join {{ grid_offsets() }} dx
    ) w
    join (select *, {{ grid_cell('lat', 0.01) }} as cy, {{ grid_cell('lon', 0.01) }} as cx from venues) v
        on v.cy = w.ny and v.cx = w.nx   -- 0.01 deg grid cells, 3x3 block (macros/grid.sql): an equi-join instead of a range join
       and abs(v.lat - w.lat) < 0.01
       and abs(v.lon - w.lon) < 0.01
),

ranked as (
    select
        *,
        row_number() over (partition by wall_key order by name_match desc, distance_m, venue_id) as rn
    from candidates
    where (name_match and distance_m <= {{ var('wall_venue_link_name_radius_m') }})
       or distance_m <= {{ var('wall_venue_link_radius_m') }}
)

select
    wall_key,
    venue_id,
    case when name_match then 'name' else 'distance' end as link_basis,
    round(distance_m)::integer                           as distance_m
from ranked
where rn = 1
