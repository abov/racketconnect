-- One row per hitting wall: hand-curated (seeds/manual_walls.csv) plus those mapped in OpenStreetMap. Blank flags stay NULL
-- (unknown); `confirmation` says how we know (reported / official by hand, tagged = from OSM tags only).
-- A hand-added one-wall / three-wall court (a report or official page says what it is) beats the OSM default for the same court:
-- OSM walls within `wall_group_radius_m` of one are dropped, so the confirmed pin is the only one shown. Backboards and
-- other types don't hide OSM walls (a backboard is a different structure from a handball court nearby).
-- The manual-to-OSM check is grid-bucketed (macros/grid.sql): each hand-added wall probes its own and the 8 neighbouring
-- 0.01 deg cells, so it stays near-linear as regions are added.
{% set cell = 0.01 %}

with osm as (
    select *, {{ grid_cell('lat', cell) }} as cy, {{ grid_cell('lon', cell) }} as cx
    from {{ ref('stg_osm_walls') }}
),

manual_probes as (
    select m.lat, m.lon,
           {{ grid_cell('m.lat', cell) }} + dy.d as ny,
           {{ grid_cell('m.lon', cell) }} + dx.d as nx
    from {{ ref('stg_manual_walls') }} m
    cross join {{ grid_offsets() }} dy
    cross join {{ grid_offsets() }} dx
    where m.wall_type in ('one_wall', 'three_wall', 'one_wall;three_wall')
)

select * from {{ ref('stg_manual_walls') }}
union all
select o.* exclude (cy, cx)
from osm o
where not exists (
    select 1
    from manual_probes m
    where m.ny = o.cy
      and m.nx = o.cx
      and abs(m.lat - o.lat) < 0.01
      and sqrt(
              power((m.lat - o.lat) * 110540, 2)
            + power((m.lon - o.lon) * cos(radians(m.lat)) * 111320, 2)
          ) <= {{ var('wall_group_radius_m') }}
)
