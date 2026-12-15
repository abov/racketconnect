-- One row per Overture place, linked to an OSM venue when one is within `place_match_radius_m` metres.
-- venue_id is the venue the place belongs to: the matched OSM venue, otherwise a venue of its own.
with strong as (
    select place_id, count(distinct sport_id) as strong_sport_count
    from {{ ref('bridge_place_sport') }}
    where evidence = 'strong'
    group by 1
),

-- Same street address (suite/unit stripped) in the same city = one facility: places Overture lists twice, or an academy
-- sharing a club's building, get one venue_id (the smallest place_id of the group) so the map shows one pin.
-- Only strong-sport places that no OSM venue claimed take part; places without a street number are never grouped;
-- places listed in seeds/place_no_group.csv (different organisations at one address) are never grouped.
addr as (
    select
        p.place_id,
        trim(regexp_replace(regexp_replace(replace(replace(lower(p.address_line), ',', ' '), '  ', ' '), ' (ste|suite|unit|apt|cabana|bldg|building)[ .#].*$', ''), ' #.*$', '')) as street_key,
        lower(trim(p.city)) as city_key,
        lower(trim(p.place_name)) as name_key, p.lat, p.lon
    from {{ ref('stg_overture_places') }} p
    left join {{ ref('int_place_venue_match') }} m on m.place_id = p.place_id
    join strong s on s.place_id = p.place_id
    where m.place_id is null and p.address_line is not null
      and p.place_id not in (select place_id from {{ ref('place_no_group') }})  -- separate businesses at one address stay separate pins
),

-- Also one facility: the same name within ~50 m, whatever the address spelling (Court 16 Downtown Brooklyn: "445 Albee Sq" and
-- "445 Albee Square W", two Overture listings of one club).
same_name as (
    select a.place_id, min(b.place_id) as name_group_place_id
    from addr a
    join addr b on b.name_key = a.name_key and abs(b.lat - a.lat) < 0.00045 and abs(b.lon - a.lon) < 0.0006
    group by 1
),

place_group as (
    select a.place_id,
           least(n.name_group_place_id,
                 case when a.street_key between '0' and '9z' and a.city_key is not null
                      then min(a.place_id) over (partition by a.street_key, a.city_key, a.street_key between '0' and '9z' and a.city_key is not null)
                      else a.place_id end) as group_place_id
    from addr a
    join same_name n on n.place_id = a.place_id
)

select
    p.place_id,
    p.place_name,
    p.category,
    p.lat,
    p.lon,
    p.confidence,
    p.website,
    {{ website_domain('p.website') }}                         as website_domain,
    {{ website_status('p.website', 'w.status') }}             as website_status,
    p.phone,
    p.address_line,
    p.city,
    p.postcode,
    p.license,
    p.release,
    p.region,
    m.venue_id                                                as matched_venue_id,
    m.distance_m                                              as match_distance_m,
    coalesce(m.venue_id, md5('place/' || coalesce(g.group_place_id, p.place_id))) as venue_id,
    coalesce(s.strong_sport_count, 0)                         as strong_sport_count,
    coalesce(s.strong_sport_count, 0) > 0                     as has_strong_sport
from {{ ref('stg_overture_places') }} p
left join {{ ref('int_place_venue_match') }} m on m.place_id = p.place_id
left join strong s on s.place_id = p.place_id
left join place_group g on g.place_id = p.place_id
left join {{ ref('stg_website_checks') }} w on w.domain = {{ website_domain('p.website') }}
