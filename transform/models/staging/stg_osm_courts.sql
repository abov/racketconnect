{{ config(materialized='table') }}   -- 12 models read this; as a view its dedupe self-join re-ran for each
-- One row per OSM element (a single court, or a facility such as a sports centre), tags standardised.
-- Only records whose sport tag maps to a racket sport on the master sheet are kept
-- (e.g. a pitch tagged only 'tetherball' is dropped, see ADR 0004).
with src as (
    select o.*,
           lower(replace(o.sport, ' ', '')) as sport_key,
           {{ grid_cell('o.lat', 0.001) }} as cy,   -- 0.001 deg (~80-111 m) grid cells (macros/grid.sql): the dedupe join is an equi-join on cells
           {{ grid_cell('o.lon', 0.001) }} as cx
    from {{ source('raw', 'osm_courts') }} o
    where o.lat is not null and o.lon is not null
      and exists (
          select 1 from {{ ref('osm_sport_map') }} m
          where ';' || lower(replace(o.sport, ' ', '')) || ';' like '%;' || m.osm_sport_key || ';%'
      )
),

-- The same court is sometimes drawn twice in OSM (two pitch ways, same sport tag, same spot: leftovers of aerial
-- tracing passes), which doubled its court count (Van Nuys Sherman Oaks Tennis Courts showed 16 instead of 8). Keep the
-- way with the lower id. Only pitch-vs-pitch: a sports centre or stadium legitimately sits on top of its courts.
pitch_probe as (
    select s.osm_type, s.osm_id, s.sport_key, s.lat, s.lon, s.cy + dy.d as ny, s.cx + dx.d as nx
    from src s
    cross join {{ grid_offsets() }} dy
    cross join {{ grid_offsets() }} dx
    where s.leisure = 'pitch'
),

drawn_twice as (
    select distinct s.osm_type, s.osm_id
    from pitch_probe s
    join src d
      on d.cy = s.ny
     and d.cx = s.nx
     and d.sport_key = s.sport_key
     and d.leisure = 'pitch'
    where (d.osm_id < s.osm_id or (d.osm_id = s.osm_id and d.osm_type < s.osm_type))
      and abs(d.lat - s.lat) < 0.0001
      and sqrt(
              power((d.lat - s.lat) * 110540, 2)
            + power((d.lon - s.lon) * cos(radians(s.lat)) * 111320, 2)
          ) <= {{ var('osm_court_duplicate_radius_m') }}
),

deduped as (
    select s.*
    from src s
    anti join drawn_twice x on x.osm_type = s.osm_type and x.osm_id = s.osm_id
)

-- the building way an UNTAGGED pitch's centre lies in (ingestion/extract_osm_court_buildings.py; empty table until that pass runs)
, with_building as (
    select d.*,
           (select 'way/' || cast(min(cast(b.building_osm_id as bigint)) as varchar)
            from {{ source('raw', 'osm_court_buildings') }} b
            where b.osm_type = d.osm_type and b.osm_id = d.osm_id)   as host_building_id
    from deduped d
)

select
    osm_type || '/' || cast(osm_id as varchar)                as court_id,
    nullif(trim(name), '')                                    as court_name,
    cast(lat as double)                                       as lat,
    cast(lon as double)                                       as lon,
    ';' || lower(replace(sport, ' ', '')) || ';'              as sport_tag_delimited,

    -- a 'pitch' is one court; everything else is a facility that contains or names courts
    case when leisure = 'pitch' then 'court' else 'facility' end as record_kind,

    -- playing surface, grouped. First match wins, most specific first.
    case
        when lower(coalesce(surface, '')) = ''                                          then 'unknown'
        when lower(surface) like '%sand%'                                               then 'sand'
        when lower(surface) like '%clay%'                                               then 'clay'
        when lower(surface) like '%artificial%' or lower(surface) like '%turf%'         then 'turf'
        when lower(surface) like '%grass%'                                              then 'grass'
        when lower(surface) like '%carpet%'                                             then 'carpet'
        when lower(surface) like '%wood%' or lower(surface) like '%parquet%'            then 'wood'
        when lower(surface) like '%asphalt%' or lower(surface) like '%concrete%'
          or lower(surface) like '%acrylic%' or lower(surface) like '%hard%'
          or lower(surface) like '%paved%' or lower(surface) like '%paving%'
          or lower(surface) like '%tartan%' or lower(surface) like '%rubber%'
          or lower(surface) like '%plastic%'                                            then 'hard'
        else 'other'
    end                                                       as surface_type,

    -- indoor / covered / outdoor
    case
        when lower(coalesce(indoor, '')) = 'yes' or leisure = 'sports_hall'            then 'indoor'
        -- an explicit indoor=no beats building=*: the way is the wall or fence structure (Santa Fe Handball Court, way/484103694)
        when lower(coalesce(indoor, '')) = 'no' and lower(coalesce(covered, '')) <> 'yes' then 'outdoor'
        when building is not null and lower(building) <> 'no'                           then 'indoor'
        when lower(coalesce(covered, '')) = 'yes'                                       then 'covered'
        when lower(coalesce(indoor, '')) = 'no'                                         then 'outdoor'
        -- untagged pitch whose centre is inside a mapped building way: INFERRED indoor (never shown as confirmed). Any indoor=* / covered=* value blocks it.
        when leisure = 'pitch' and host_building_id is not null and indoor is null and covered is null and building is null then 'likely_indoor'
        when leisure = 'pitch'                                                          then 'likely_outdoor'  -- untagged: an assumption, not data
        else 'unknown'
    end                                                       as setting,

    lower(coalesce(lit, '')) = 'yes'                          as is_lit,
    lower(coalesce(lit, '')) = 'no'                           as is_unlit,   -- tagged lit=no; blank = unknown, never "no lights"
    case lower(coalesce(access, ''))
        when 'yes' then 'public'
        when 'public' then 'public'
        when 'permissive' then 'public'
        when 'customers' then 'customers'
        when 'private' then 'private'
        when 'members' then 'members'
        else 'unknown'
    end                                                       as access_type,
    case lower(coalesce(fee, '')) when 'no' then true when 'yes' then false end as is_free,
    nullif(trim(operator), '')                                as operator_name,
    nullif(cast(courts as varchar), '')                       as courts_count_raw,
    leisure                                                   as osm_leisure_type,
    {{ clean_website('website') }}                            as website,
    nullif(trim(phone), '')                                   as phone,
    nullif(trim(opening_hours), '')                           as opening_hours,
    nullif(trim({{ strip_invisible("case when region in ('MX', 'IS') then concat_ws(' ', addr_street, addr_housenumber) else concat_ws(' ', addr_housenumber, addr_street) end") }}), '') as address_line,   -- Mexico writes street then number (ADR 0034)
    nullif(trim(addr_city), '')                               as city,
    lower(nullif(trim(building), ''))                       as building,
    host_building_id,                                         -- building way around the pitch centre (inferred indoor evidence; set only for untagged pitches)
    extracted_at,
    {{ region_code('region') }}                               as region
from with_building
