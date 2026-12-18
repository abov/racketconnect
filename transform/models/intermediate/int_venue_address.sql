-- One row per venue: the street address to show and where it came from (docs/ml.md, address fill).
--   address_source 'osm'              : address tagged on the OSM court itself (kept as is)
--   address_source 'overture_place'   : the Overture place record's address (kept as is)
--   address_source 'osm_parent'       : INFERRED, tier 1b: the address mapped in OSM on the park / school / club that encloses a venue named after it
--                                       (name_source 'enclosing_feature'; name and address then describe the same place). Beats the nearest-point tiers.
--   address_source 'overture_nearest' : INFERRED, the nearest Overture address point within `address_fill_radius_m` of the pin
--   address_source 'nominatim'        : INFERRED, tier 3: OSM's Nominatim reverse geocode of the pin, cached in the nominatim_addresses
--                                       seed (ingestion/reverse_geocode_blanks.py); only a house number + street within 150 m is used,
--                                       and only for non-home pins that tiers 1-2 left blank
--   address_source 'official'         : tier 4, the street printed on the venue's own official page (seeds/venue_address_official.csv, keyed by
--                                       the hand-added venue_key; evidence + verified_on required). Beats the inferred tiers and is shown as fact.
--   near_street: a pin that still has no address but sits on a named road per the cached Nominatim lookup ('street_only'): the road name
--                alone, shown as "Near <street>" and labelled inferred (a nearest road is not an address). Paths / trails are skipped.
--   city: a pin with none takes, in order: a person-checked city (seeds/venue_city_official.csv), the nearest Overture address city (<= radius),
--         the hand-added row's city, a cached Nominatim town, the parent's addr:city, the nearest Overture city within 1 km, then within 5 km,
--         then the Census place containing the pin (else its county) from seeds/venue_place_boundary.csv.
-- A venue that already has an address from OSM or Overture is never overwritten, except by a row in seeds/venue_street_official.csv (checked to be the same pin). Privacy rule (owner, 2026-10-16): home-like pins get a city,
-- never a street (`address_withheld` counts what was held back).
--   home signals: OSM building = house / detached / residential / semidetached_house / bungalow on the court, or an unnamed
--   venue with no court marked public (an unnamed private court, or one nobody tagged, in a residential area: unclear = fail safe).
--   exceptions (full address): building = apartments / dormitory, or an apartment / villas / condos / townhomes / residences /
--   HOA / community / clubhouse name.
{% set radius = var('address_fill_radius_m') %}
{% set cell = 0.004 %}
-- city fallback for a pin with no city from anywhere else: the nearest Overture address WITH a city within this distance (own grid, 3x3 cells >= radius)
{% set city_radius = 1000 %}
{% set city_cell = 0.012 %}
-- last resort for remote pins that nothing above names (Nominatim found no town): the nearest Overture address WITH a city within this distance.
-- Cell 0.06 deg >= 5 km in longitude up to latitude 45, so 3x3 cells cover the radius. Only pins still cityless are probed (a small set).
{% set wide_city_radius = 5000 %}
{% set wide_city_cell = 0.06 %}

with v as (
    select venue_id, venue_name, name_source, lat, lon, address_line, city, region
    from {{ ref('dim_venue') }}
),

court_flags as (
    select
        c.venue_id,
        max(case when lower(coalesce(s.building, '')) in ('house', 'detached', 'residential', 'semidetached_house', 'bungalow') then 1 else 0 end) = 1 as has_home_building,
        max(case when lower(coalesce(s.building, '')) in ('apartments', 'dormitory') then 1 else 0 end) = 1 as has_apartment_building,
        max(case when c.access_type = 'public' then 1 else 0 end) = 1                                       as has_public_court,
        max(case when c.address_line is not null then 1 else 0 end) = 1                                     as court_has_address
    from {{ ref('dim_court') }} c
    join {{ ref('stg_osm_courts') }} s on s.court_id = c.court_id
    group by c.venue_id
),

flags as (
    select
        v.venue_id,
        case
            when coalesce(f.has_apartment_building, false) then false
            when regexp_matches(lower(coalesce(v.venue_name, '')), 'apartment|villas|condo|townhom|residences|hoa|community|clubhouse') then false
            when coalesce(f.has_home_building, false) then true
            when v.name_source = 'unnamed' and not coalesce(f.has_public_court, false) then true
            else false
        end as is_home_like
    from v
    left join court_flags f on f.venue_id = v.venue_id
),

-- nearest address point: grid join (own cell + 8 neighbours, an equi-join), flat-earth distance as in int_court_pairs
venue_cells as (
    select venue_id, lat, lon,
           cast(floor(lat / {{ cell }}) as bigint) as cy,
           cast(floor(lon / {{ cell }}) as bigint) as cx
    from v
    where address_line is null and lat is not null and lon is not null
),

offsets as (
    select -1 as d union all select 0 union all select 1
),

probe as (
    select a.venue_id, a.lat, a.lon, a.cy + dy.d as ny, a.cx + dx.d as nx
    from venue_cells a
    cross join offsets dy
    cross join offsets dx
),

-- coordinates only: the address text is looked up for the ~1 winner per pin (nearest), not built for every row in the scan
address_cells as (
    select address_id, lat, lon,
           cast(floor(lat / {{ cell }}) as bigint) as cy,
           cast(floor(lon / {{ cell }}) as bigint) as cx
    from {{ ref('stg_overture_addresses') }}
),

candidates as (
    select
        p.venue_id, b.address_id,
        sqrt(
              power((p.lat - b.lat) * 110540, 2)
            + power((p.lon - b.lon) * cos(radians(p.lat)) * 111320, 2)
        ) as distance_m
    from probe p
    join address_cells b
        on b.cy = p.ny
       and b.cx = p.nx
),

-- min_by on (distance, address_id) = the row_number() pick, without sorting every candidate
nearest as (
    select x.venue_id, a.address_line, a.city, x.distance_m
    from (
        select venue_id,
               min_by(address_id, {'d': distance_m, 'id': address_id}) as address_id,
               min(distance_m) as distance_m
        from candidates
        where distance_m <= {{ radius }}
        group by venue_id
    ) x
    join {{ ref('stg_overture_addresses') }} a on a.address_id = x.address_id
),

-- tier 1b: the address mapped on the smallest enclosing feature (same pick as dim_venue's best_parent), only for venues named after it
parent_pick as (
    select venue_id, address_line, addr_city
    from (
        select c.venue_id, p.address_line, p.addr_city,
               row_number() over (partition by c.venue_id order by cp.parent_area asc, cp.parent_name) as rn
        from {{ ref('dim_court') }} c
        join {{ ref('int_court_parent') }} cp on cp.court_id = c.court_id
        join {{ ref('stg_osm_parents') }} p on p.parent_id = cp.parent_id
        union all
        -- a hitting-wall venue named after its enclosing park / school (int_wall_venue) takes that feature's mapped address too
        select md5('wall:' || wp.wall_key) as venue_id, p.address_line, p.addr_city, 1 as rn
        from {{ ref('int_wall_parent') }} wp
        join {{ ref('stg_osm_parents') }} p on p.parent_id = wp.parent_id
    ) x
    where rn = 1 and address_line is not null
),

-- official street from the venue's own page; a hand-added venue may have merged into a known pin (effective_venue_id)
official as (
    select mm.effective_venue_id as venue_id, min(o.address_line) as address_line
    from {{ ref('venue_address_official') }} o
    join {{ ref('int_manual_venue_match') }} mm on mm.venue_key = o.venue_key
    group by 1
),

-- a street the City's own pages give for a named park pin whose tagged address is wrong (seeds/venue_street_official.csv);
-- counts only while the pin is where it was checked. This is the one place a tagged or Overture address is replaced.
pin_street as (
    select o.venue_id, min(o.address_line) as address_line
    from {{ ref('venue_street_official') }} o
    join v on v.venue_id = o.venue_id
    where abs(v.lat - cast(o.lat as double)) < 0.0003 and abs(v.lon - cast(o.lon as double)) < 0.0003
    group by 1
),

-- the hand-added row's own city (the page it was read from), for a pin whose other sources name none
manual_city as (
    select mm.effective_venue_id as venue_id, min(nullif(trim(m.city), '')) as city
    from {{ ref('stg_manual_venues') }} m
    join {{ ref('int_manual_venue_match') }} mm on mm.venue_key = m.venue_key
    group by 1
),

-- a person-checked city from the venue's own or a listing page (seeds/venue_city_official.csv); counts only while the pin is where it was checked
official_city as (
    select o.venue_id, o.city
    from {{ ref('venue_city_official') }} o
    join v on v.venue_id = o.venue_id
    where abs(v.lat - cast(o.lat as double)) < 0.0003 and abs(v.lon - cast(o.lon as double)) < 0.0003
),

-- a cached row counts only while the pin is still where it was queried (venue_id can shift when pins merge or split)
nominatim as (
    select m.venue_id, m.address_line, m.city, cast(m.distance_m as integer) as distance_m
    from {{ ref('nominatim_addresses') }} m
    join v on v.venue_id = m.venue_id
    where m.status = 'address' and m.address_line is not null
      and abs(v.lat - cast(m.lat as double)) < 0.0003 and abs(v.lon - cast(m.lon as double)) < 0.0003
),

-- the road a pin sits on (no house number), for "Near <street>"; trails, paths and loops are not streets people navigate by
nominatim_street as (
    select m.venue_id, m.address_line as street
    from {{ ref('nominatim_addresses') }} m
    join v on v.venue_id = m.venue_id
    where m.status = 'street_only' and m.address_line is not null and m.address_line <> ''
      and not regexp_matches(lower(m.address_line), 'trail|path|loop|course|greenway|walk|track|alley|driveway|parking')
      and abs(v.lat - cast(m.lat as double)) < 0.0003 and abs(v.lon - cast(m.lon as double)) < 0.0003
),

-- city only, from any cached lookup (street_only / too_far rows included): a city never names a street, so it is safe for
-- every pin, and it feeds the map's location search
nominatim_city as (
    select m.venue_id, m.city
    from {{ ref('nominatim_addresses') }} m
    join v on v.venue_id = m.venue_id
    where m.city is not null and m.city <> ''
      and abs(v.lat - cast(m.lat as double)) < 0.0003 and abs(v.lon - cast(m.lon as double)) < 0.0003
),

-- only pins that every source ranked above this fallback leaves cityless (in the final coalesce and in still_cityless):
-- about 1 in 6 of the cityless pins, so the 1 km join builds a sixth of the candidate pairs. The address scan itself is not
-- pre-filtered by cell: the extract keeps only addresses near a pin, so >95% of rows sit in some venue's 3x3 block (docs/scale.md).
city_probe as (
    select v.venue_id, v.lat, v.lon,
           cast(floor(v.lat / {{ city_cell }}) as bigint) + dy.d as ny,
           cast(floor(v.lon / {{ city_cell }}) as bigint) + dx.d as nx
    from v
    left join nearest n on n.venue_id = v.venue_id
    left join nominatim nm on nm.venue_id = v.venue_id
    left join nominatim_city nc on nc.venue_id = v.venue_id
    left join manual_city mc on mc.venue_id = v.venue_id
    left join parent_pick pp on pp.venue_id = v.venue_id
    left join official_city oc on oc.venue_id = v.venue_id
    cross join offsets dy
    cross join offsets dx
    where v.city is null and v.lat is not null and v.lon is not null
      and coalesce(n.city, nm.city, nc.city, mc.city, pp.addr_city, oc.city) is null
),

city_points as (
    select city, lat, lon,
           cast(floor(lat / {{ city_cell }}) as bigint) as cy,
           cast(floor(lon / {{ city_cell }}) as bigint) as cx
    from {{ ref('stg_overture_addresses') }}
    where city is not null and city <> ''
),

-- min_by, not row_number(): the window sorted ~43M probe x address candidates (the slowest step of the whole build)
nearby_city as (
    select p.venue_id,
           min_by(b.city, {'d2': power((p.lat - b.lat) * 110540, 2) + power((p.lon - b.lon) * cos(radians(p.lat)) * 111320, 2), 'city': b.city}) as city
    from city_probe p
    join city_points b on b.cy = p.ny and b.cx = p.nx
    group by p.venue_id
    having min(power((p.lat - b.lat) * 110540, 2) + power((p.lon - b.lon) * cos(radians(p.lat)) * 111320, 2)) <= {{ city_radius }} * {{ city_radius }}
),

-- pins every source above leaves cityless
still_cityless as (
    select v.venue_id, v.lat, v.lon
    from v
    left join nearest n on n.venue_id = v.venue_id
    left join nominatim nm on nm.venue_id = v.venue_id
    left join nominatim_city nc on nc.venue_id = v.venue_id
    left join parent_pick pp on pp.venue_id = v.venue_id
    left join manual_city mc on mc.venue_id = v.venue_id
    left join nearby_city ny on ny.venue_id = v.venue_id
    left join official_city oc on oc.venue_id = v.venue_id
    where v.city is null and v.lat is not null and v.lon is not null
      and coalesce(n.city, nm.city, nc.city, mc.city, pp.addr_city, ny.city, oc.city) is null
),

wide_probe as (
    select venue_id, lat, lon,
           cast(floor(lat / {{ wide_city_cell }}) as bigint) + dy.d as ny,
           cast(floor(lon / {{ wide_city_cell }}) as bigint) + dx.d as nx
    from still_cityless
    cross join offsets dy
    cross join offsets dx
),

wide_points as (
    select city, lat, lon,
           cast(floor(lat / {{ wide_city_cell }}) as bigint) as cy,
           cast(floor(lon / {{ wide_city_cell }}) as bigint) as cx
    from {{ ref('stg_overture_addresses') }}
    where city is not null and city <> ''
),

-- min_by on (distance, city) = the nearest point, ties to the first city by name, without sorting every candidate pair
wide_city as (
    select p.venue_id,
           min_by(b.city, {'d2': power((p.lat - b.lat) * 110540, 2) + power((p.lon - b.lon) * cos(radians(p.lat)) * 111320, 2), 'city': b.city}) as city
    from wide_probe p
    join wide_points b on b.cy = p.ny and b.cx = p.nx
    group by p.venue_id
    having min(power((p.lat - b.lat) * 110540, 2) + power((p.lon - b.lon) * cos(radians(p.lat)) * 111320, 2)) <= {{ wide_city_radius }} * {{ wide_city_radius }}
),

-- the Census place (city or census-designated place) whose boundary contains the pin, else the county: the final fallback, for pins no address
-- point names (ingestion/place_from_boundaries.py -> seeds/venue_place_boundary.csv; the pin must still be where it was looked up)
boundary_place as (
    select b.venue_id, b.place_name as city
    from {{ ref('venue_place_boundary') }} b
    join v on v.venue_id = b.venue_id
    where abs(v.lat - cast(b.lat as double)) < 0.0003 and abs(v.lon - cast(b.lon as double)) < 0.0003
)

select
    v.venue_id,
    fl.is_home_like,
    case
        when ps.address_line is not null then ps.address_line
        when v.address_line is not null then v.address_line
        when o.address_line is not null then o.address_line
        when v.name_source = 'enclosing_feature' and pp.address_line is not null then pp.address_line
        when not fl.is_home_like then coalesce(n.address_line, nm.address_line)
    end                                                       as address_line,
    case
        when ps.address_line is not null                                          then 'official'
        when v.address_line is not null and coalesce(cf.court_has_address, false) then 'osm'
        when v.address_line is not null                                           then 'overture_place'
        when o.address_line is not null                                           then 'official'
        when v.name_source = 'enclosing_feature' and pp.address_line is not null  then 'osm_parent'
        when not fl.is_home_like and n.address_line is not null                  then 'overture_nearest'
        when not fl.is_home_like and nm.address_line is not null                 then 'nominatim'
    end                                                       as address_source,
    case when v.address_line is null and (o.address_line is not null
              or (v.name_source = 'enclosing_feature' and pp.address_line is not null)) then null
         when v.address_line is null and not fl.is_home_like and n.address_line is not null
         then cast(round(n.distance_m) as integer)
         when v.address_line is null and not fl.is_home_like and nm.address_line is not null
         then nm.distance_m end                               as address_distance_m,
    -- city for a pin with none (city is not sensitive: it never names a street); used by the map's location search
    case when coalesce(v.region, '') in ('MX', 'IS') then coalesce(v.city, oc.city, nm.city, nc.city, mc.city, pp.addr_city, bp.city)
         else coalesce(v.city, oc.city, n.city, nm.city, nc.city, mc.city, pp.addr_city, ny.city, wc.city, bp.city) end as city,
    (v.address_line is null and o.address_line is null and fl.is_home_like and n.address_line is not null) as address_withheld,
    case when v.address_line is null and o.address_line is null and not fl.is_home_like
              and not (v.name_source = 'enclosing_feature' and pp.address_line is not null)
              and n.address_line is null and nm.address_line is null
         then ns.street end                                   as near_street
from v
join flags fl on fl.venue_id = v.venue_id
left join court_flags cf on cf.venue_id = v.venue_id
left join nearest n on n.venue_id = v.venue_id and coalesce(v.region, '') not in ('MX', 'IS')   -- a Mexican or Icelandic pin never takes a US address or city from across the border (ADR 0034, 0055)
left join nominatim nm on nm.venue_id = v.venue_id
left join nominatim_city nc on nc.venue_id = v.venue_id
left join parent_pick pp on pp.venue_id = v.venue_id
left join nominatim_street ns on ns.venue_id = v.venue_id
left join official o on o.venue_id = v.venue_id
left join pin_street ps on ps.venue_id = v.venue_id
left join manual_city mc on mc.venue_id = v.venue_id
left join nearby_city ny on ny.venue_id = v.venue_id
left join official_city oc on oc.venue_id = v.venue_id
left join wide_city wc on wc.venue_id = v.venue_id
left join boundary_place bp on bp.venue_id = v.venue_id
