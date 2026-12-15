-- Hitting walls mapped in OpenStreetMap (handball and wall courts, tennis backboards and practice walls). The wall type is not
-- known from the tags: sport=american_handball is used for 1-wall, 3-wall and 4-wall courts alike, and OSM has no wall-count tag.
-- Owner decision 2026-10-22 (replaces 2026-10-14, when every one was called three-wall): with no public page or visit report
-- either way, a handball / wallball court is assumed ONE-wall (the app labels it "assumed"). A three_wall type needs a reported
-- or official source in manual_walls.csv, or an imagery read in osm_wall_overrides.csv (`inferred`, evidence + date). Backboard stays
-- 'backboard' when the name or tags say so.
-- Blank lit / fee means unknown (never read as no). The pin is the mapped feature, so the location is exact.
-- The sports-centre outline check is grid-bucketed (macros/grid.sql): each centre probes its own and the 8 neighbouring
-- 0.001 deg cells (the cell covers the 0.00045 / 0.00055 deg box on both axes).
{% set cell = 0.001 %}
with pitches as (
    select lat, lon, {{ grid_cell('lat', cell) }} as cy, {{ grid_cell('lon', cell) }} as cx
    from {{ source('raw', 'osm_walls') }}
    where leisure = 'pitch'
),

centre_probes as (
    select w.osm_type, w.osm_id, w.lat, w.lon,
           {{ grid_cell('w.lat', cell) }} + dy.d as ny,
           {{ grid_cell('w.lon', cell) }} + dx.d as nx
    from {{ source('raw', 'osm_walls') }} w
    cross join {{ grid_offsets() }} dy
    cross join {{ grid_offsets() }} dx
    where w.leisure = 'sports_centre'
),

-- (osm_type, osm_id) is unique in raw.osm_walls, so it names the centre row
outline_centres as (
    select distinct c.osm_type, c.osm_id
    from centre_probes c
    join pitches p
        on p.cy = c.ny
       and p.cx = c.nx
       and abs(p.lat - c.lat) < 0.00045
       and abs(p.lon - c.lon) < 0.00055
),

base as (
select
    'osm-' || osm_type || '-' || cast(cast(osm_id as bigint) as varchar)                      as wall_key,
    md5('wall/osm-' || osm_type || '-' || cast(cast(osm_id as bigint) as varchar))            as wall_id,
    coalesce(nullif(trim(name), ''), 'Handball / wall court')                                 as wall_name,
    coalesce(nullif(trim(addr_city), ''), '')                                                 as city,
    cast(lat as double)                                                                       as lat,
    cast(lon as double)                                                                       as lon,
    'exact: mapped feature in OpenStreetMap'                                                  as location_precision,
    case when lower(coalesce(name, '')) like '%backboard%' or lower(coalesce(name, '')) like '%practice wall%'
              or lower(coalesce(name, '')) like '%hitting wall%' or tennis = 'hitting_wall' or leisure = 'practice_wall'
         then 'backboard'
         when lower(sport) like '%handball%' or lower(sport) like '%wallball%' then 'one_wall'
         else 'other' end                                                    as wall_type,
    concat_ws(';',
        case when lower(sport) like '%handball%' or lower(sport) like '%wallball%' then 'Handball' end,
        case when lower(sport) like '%racquetball%' then 'Racquetball' end,
        case when lower(sport) like '%tennis%' or tennis = 'hitting_wall' then 'Tennis' end,
        case when lower(sport) like '%squash%' then 'Squash' end,
        case when lower(sport) like '%pickleball%' then 'Pickleball' end)                     as sports_suited,
    cast(null as varchar)                                                                     as near_venue_name,
    nullif(lower(trim(surface)), '')                                                          as surface,
    case lower(trim(lit)) when 'yes' then true when 'no' then false end                       as is_lit,
    case lower(trim(fee)) when 'no' then true when 'yes' then false end                       as free_to_use,
    -- same vocabulary as stg_osm_courts.access_type; anything unrecognised stays NULL (not known)
    case lower(trim(access))
        when 'yes' then 'public'
        when 'public' then 'public'
        when 'permissive' then 'public'
        when 'customers' then 'customers'
        when 'private' then 'private'
        when 'no' then 'private'
        when 'members' then 'members'
    end                                                                                       as access,
    'tagged'                                                                                  as confirmation,
    cast(extracted_at as date)                                                                as reported_on,
    'OpenStreetMap ' || osm_type || ' ' || cast(cast(osm_id as bigint) as varchar) || ', tagged sport=' || coalesce(sport, 'n/a')
        || '. Only the tags are known: the number of walls (assumed one), condition and whether it is open to the public were not checked.'      as evidence,
    {{ region_code('region') }}                                                               as region
from {{ source('raw', 'osm_walls') }} w
-- A sports-centre area with wall pitches mapped inside it (about 50 m) is their outline, not another wall. An area with none stays.
where not exists (select 1 from outline_centres x where x.osm_type = w.osm_type and x.osm_id = w.osm_id)
)

select
    b.wall_key, b.wall_id, b.wall_name, b.city, b.lat, b.lon, b.location_precision,
    coalesce(o.wall_type, b.wall_type)                   as wall_type,
    b.sports_suited, b.near_venue_name, b.surface, b.is_lit, b.free_to_use, b.access,
    coalesce(o.confirmation, b.confirmation)             as confirmation,
    coalesce(cast(o.verified_on as date), b.reported_on) as reported_on,
    coalesce(o.evidence, b.evidence)                     as evidence,
    b.region
from base b
left join {{ ref('osm_wall_overrides') }} o on o.wall_key = b.wall_key
