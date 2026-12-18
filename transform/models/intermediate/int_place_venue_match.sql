-- Link each Overture place to the OSM venue it is part of. Three rules, strongest first (a place takes the first rule that fits):
--   distance       nearest OSM court/facility within `place_match_radius_m` metres
--   same_name      within `place_name_match_radius_m` when place and an OSM court carry the same name
--                  (Overture and OSM often put the same club's pin a little apart)
--   facility_name  within `place_facility_match_radius_m` when the place is named after the court's park/school/centre
--                  ("Memorial Park Tennis Courts" for courts mapped inside Memorial Park), or place and court/park share a street address.
--                  Added after the gold set found 17 of 19 checked unmatched places were such misses (docs/gold_set_plan.md).
--                  A bare city name inside a longer parent name ("Atascadero Pickleball Club" vs "Atascadero Unified School District") never counts (an equal name, "Tustin Sports Park", still does):
--                  radius 300 m (was 200) after the third gold slice, which showed this guard is needed there.
--                  also when the place's address line starts with a feature name ("Fenway Park, 5530 206th St N") equal to the court's or
--                  its park's name (Minnesota gold slice: Forest Lake Area Pickleball, 183 m from the OSM Fenway Park courts).
--   inside_facility  a place the three rules above leave unmatched joins a court's park/school/centre when its pin lies inside that
--                  feature's (small) bounding box, the nearest of that feature's courts is within `place_inside_match_radius_m`, the place is a
--                  racquet-sport lesson/court record (not a club, resort, league or gym: those are often a different business next door,
--                  e.g. Walnut Creek Racquet Club beside Heather Farm Park) and its name does not say another sport. Gold set, third slice.
--   sport guard    the distance rule never joins a place whose own name says an indoor sport (table tennis, badminton, squash,
--                  racquetball, pickleball: `indoor_name_sports`) to an OSM venue whose courts are tagged only with other sports and are all outdoor. Colorado gold slice:
--                  Table Tennis Connections (indoor, Boys & Girls Club, Fort Collins) had joined a school tennis court 68 m away.
--                  Name only (an Overture category alone, "Swim & Racquet" filed as racquetball_court, is too loose), and not when the name
--                  also names a venue sport ("Squash y Tenis TERNI") or shares the court's street address (Bintang Badminton, The Hub) or lies inside its park/community-centre parent (West Newport Park); pickleball/padel next to
--                  tennis courts stay joined (often the same courts, or OSM misses the second sport),
--                  except a pickleball name without court(s)/cancha more than 50 m off (New York gold slice: Gotham Pickleball, 4 indoor
--                  courts, had joined an outdoor Gantry Plaza State Park tennis court 91 m away), even when some of the venue's outdoor courts are tagged
--                  pickleball too (Gantry Plaza's are), unless the name also says tennis ("Ideta Tennis and Pickleball"); padel is not guarded.
--   non-racket guard  the distance rule never joins a place whose name says a non-racket sport or activity (skate park, BMX,
--                  baseball, soccer, hockey, ...: `non_racket_words`) and names no racket sport or court: Detroit Lakes Skate Park Association,
--                  an Overture tennis_court, had joined a pickleball court 70 m away (MN gold slice). "Levelland Skate Park and Tennis Courts" stays joined.
--   seed_link      a hand-checked place -> court group link (place_venue_link.csv) for a place no radius reaches; beats every rule above.
-- Same grid-bucket trick as int_court_pairs, so it scales statewide.
{% set radius = var('place_match_radius_m') %}
{% set name_radius = var('place_name_match_radius_m') %}
{% set facility_radius = var('place_facility_match_radius_m') %}
{% set inside_radius = var('place_inside_match_radius_m') %}
{% set inside_max_area = var('place_inside_max_bbox_deg2') %}
{% set not_inside_words = ['club','resort','country','association','society','league','federation','table','ping','badminton','squash','racquetball','handball'] %}
{% set inside_categories = ['tennis_court','fitness_trainer','sports_and_recreation','sport_or_recreation_club','pickleball_court','park'] %}
{% set indoor_name_sports = ['Table Tennis','Badminton','Squash','Racquetball','Pickleball'] %}
{% set pickleball_guard_min_m = 50 %}
{% set non_racket_words = ['skate','bmx','baseball','softball','soccer','football','hockey','lacrosse','rugby'] %}
{% set racket_words = ['tennis','tenis','pickle','padel','pádel','paddle','racquet','racket','badminton','squash','ping pong','court','cancha','raquet','fronton','frontón','frontenis','pelota','skvass','bádminton','tennis de table','terrain de'] %}
{% set cell = name_radius / 80000.0 %}

with places as (
    select place_id, lower(trim(place_name)) as name_key, lower(place_name) as name_lc, category, {{ facility_key(normalize_name('place_name')) }} as fac_key,
           trim({{ normalize_name('city') }}) as city_key,
           case when address_line is not null and substr(trim(address_line), 1, 1) between '0' and '9'
                then {{ address_key('address_line') }} end as addr_key,
           -- a feature name before the street ("Fenway Park, 5530 206th St N"); null when the line starts with a number
           case when address_line like '%,%' and not substr(trim(address_line), 1, 1) between '0' and '9'
                then {{ facility_key(normalize_name("split_part(address_line, ',', 1)")) }} end as addr_fac_key,
           lat, lon,
           cast(floor(lat / {{ cell }}) as bigint) as cy,
           cast(floor(lon / {{ cell }}) as bigint) as cx
    from {{ ref('stg_overture_places') }}
),

courts as (
    select c.court_id, lower(c.court_name) as name_key, c.lat, c.lon, md5(k.cluster_label) as venue_id, cp.parent_id, cp.parent_kind,
           -- golf courses / hotels have big irregular bounding boxes that swallow neighbours' courts (int_court_parent), so their names never count
           case when cp.parent_kind <> 'resort_or_other' then {{ facility_key(normalize_name('cp.parent_name')) }} end as parent_key,
           {{ facility_key(normalize_name('c.court_name')) }} as court_fac_key,
           {{ address_key('c.address_line') }} as court_addr_key,
           {{ address_key('pr.address_line') }} as parent_addr_key,
           case when cp.parent_kind in ('park', 'community') then pr.minlat end as park_minlat, pr.maxlat as park_maxlat, pr.minlon as park_minlon, pr.maxlon as park_maxlon,
           cast(floor(c.lat / {{ cell }}) as bigint) as cy,
           cast(floor(c.lon / {{ cell }}) as bigint) as cx
    from {{ ref('stg_osm_courts') }} c
    join {{ ref('int_court_clusters') }} k on k.court_id = c.court_id
    left join {{ ref('int_court_parent') }} cp on cp.court_id = c.court_id
    left join {{ ref('stg_osm_parents') }} pr on pr.parent_id = cp.parent_id
),

-- sports the OSM venue's courts are tagged with (a venue whose courts carry no mapped sport has none: no guard)
venue_sports as (
    select distinct md5(k.cluster_label) as venue_id, s.sport_id
    from {{ ref('stg_osm_courts') }} c
    join {{ ref('int_court_clusters') }} k on k.court_id = c.court_id
    join {{ ref('osm_sport_map') }} m on c.sport_tag_delimited like '%;' || m.osm_sport_key || ';%'
    join {{ ref('dim_sport') }} s on s.sport_name = m.sport
),

-- venues whose courts are all outdoor (tagged or likely): an indoor-sport club is never one of them. A venue of unknown setting
-- (The Hub, 600 E Hamilton Ave, Campbell: gold 'same' with Bintang Badminton; the address forms differ) is not guarded.
venue_all_outdoor as (
    select md5(k.cluster_label) as venue_id
    from {{ ref('stg_osm_courts') }} c
    join {{ ref('int_court_clusters') }} k on k.court_id = c.court_id
    group by 1
    having bool_and(c.setting in ('outdoor', 'likely_outdoor'))
),

-- indoor sports a place's own name says (distinctive search term, whatever its Overture category), and the name with that term cut out.
-- Pickleball is mostly played outdoors on (or beside) tennis courts that OSM tags tennis only, so it counts only for a name that does not
-- say court(s)/cancha ("Pickleball Courts" at a park stays joined) and only beyond `pickleball_guard_min_m` (guard_min_m).
place_name_sports as (
    select p.place_id, s.sport_id, replace(p.name_norm, ' ' || t.term || ' ', ' ') as rest_norm,
           case when trim(t.sport) = 'Pickleball' then {{ pickleball_guard_min_m }} else 0 end as guard_min_m
    from {{ ref('stg_overture_places') }} p
    join {{ ref('sport_search_terms') }} t on p.name_norm like '% ' || t.term || ' %' and t.reliability = 'distinctive'
    join {{ ref('dim_sport') }} s on s.sport_name = trim(t.sport)
    where trim(t.sport) in ({% for x in indoor_name_sports %}'{{ x }}'{{ ',' if not loop.last }}{% endfor %})
      and not (trim(t.sport) = 'Pickleball' and (p.name_norm like '% court%' or p.name_norm like '% cancha%'))
),

-- places whose name says a non-racket sport and no racket sport or court (an organisation Overture filed under a court category)
non_racket_places as (
    select place_id
    from places
    where ({% for w in non_racket_words %}name_lc like '%{{ w }}%'{{ ' or ' if not loop.last }}{% endfor %})
      and not ({% for w in racket_words %}name_lc like '%{{ w }}%'{{ ' or ' if not loop.last }}{% endfor %})
),

offsets as (
    select -1 as d union all select 0 union all select 1
),

candidates as (
    select
        p.place_id, c.venue_id, (p.name_key = c.name_key) as same_name,
        -- the distinctive part of the place name is, or contains, the park/school/centre name (or the reverse); 5+ characters so a stub never matches
        (length(trim(p.fac_key)) >= 5 and length(trim(c.parent_key)) >= 5 and not (trim(p.fac_key) = p.city_key and trim(c.parent_key) <> trim(p.fac_key))
         and (p.fac_key like '%' || c.parent_key || '%' or c.parent_key like '%' || p.fac_key || '%')) as facility_name,
        (p.addr_key is not null and length(p.addr_key) > 8
         and (p.addr_key = c.court_addr_key or p.addr_key = c.parent_addr_key)) as same_address,
        -- the address line's feature name is the court's or its park's name (5+ characters, not the bare city name)
        coalesce(length(trim(p.addr_fac_key)) >= 5 and trim(p.addr_fac_key) <> p.city_key
                 and (p.addr_fac_key = c.parent_key or p.addr_fac_key = c.court_fac_key), false) as address_feature,
        -- the place lies inside the bounding box of the court's park / community-centre parent (West Newport Park, James Kenney Park:
        -- gold sport_guard_split 'same'); a sports-centre parent does not count (Concord Table Tennis Club pin in a pickleball building: 'different')
        coalesce(p.lat between c.park_minlat and c.park_maxlat and p.lon between c.park_minlon and c.park_maxlon, false) as inside_park,
        sqrt(power((p.lat - c.lat) * 110540, 2)
           + power((p.lon - c.lon) * cos(radians(p.lat)) * 111320, 2)) as distance_m
    from places p
    cross join offsets dy
    cross join offsets dx
    join courts c on c.cy = p.cy + dy.d and c.cx = p.cx + dx.d
),

-- the place does not conflict with the venue when its name also names one of the venue's sports ("Squash y Tenis TERNI",
-- "Vancouver Lawn Tennis and Badminton Club") or one of its indoor sports is on the venue's courts
-- Only the guarded pairs the distance rule can see (without that, every such place x every venue of the sport: 3M rows at 1x, quadratic).
guard_pairs as (
    select distinct c.place_id, c.venue_id
    from candidates c
    where c.distance_m <= {{ radius }} and c.place_id in (select place_id from place_name_sports)
),

place_venue_sport_ok as (
    select distinct n.place_id, v.venue_id
    from guard_pairs g
    join place_name_sports n on n.place_id = g.place_id
    join venue_sports v on v.venue_id = g.venue_id and v.sport_id = n.sport_id
    union
    select distinct n.place_id, v.venue_id
    from guard_pairs g
    join place_name_sports n on n.place_id = g.place_id
    join {{ ref('sport_search_terms') }} t on n.rest_norm like '% ' || t.term || ' %'
    join {{ ref('dim_sport') }} s on s.sport_name = trim(t.sport)
    join venue_sports v on v.venue_id = g.venue_id and v.sport_id = s.sport_id
    union
    select distinct n.place_id, v.venue_id
    from guard_pairs g
    join place_name_sports n on n.place_id = g.place_id
    join venue_sports v on v.venue_id = g.venue_id
    join {{ ref('dim_sport') }} s on s.sport_id = v.sport_id and s.sport_name = 'Tennis'
    where n.rest_norm like '% tenis %' or n.rest_norm like '% tennis %'
),

ruled as (
    select place_id, venue_id, distance_m,
           case when distance_m <= {{ radius }}
                     and candidates.place_id not in (select place_id from non_racket_places)
                     -- sport guard: the place's name says an indoor sport the venue's tagged courts do not carry
                     and (same_address or inside_park or not (exists (select 1 from place_name_sports n where n.place_id = candidates.place_id and candidates.distance_m > n.guard_min_m)
                              and exists (select 1 from venue_sports v where v.venue_id = candidates.venue_id)
                              and candidates.venue_id in (select venue_id from venue_all_outdoor)
                              and (not exists (select 1 from place_venue_sport_ok o
                                              where o.place_id = candidates.place_id and o.venue_id = candidates.venue_id)
                                   or exists (select 1 from place_name_sports n2 where n2.place_id = candidates.place_id
                                              and n2.guard_min_m > 0 and candidates.distance_m > n2.guard_min_m
                                              and n2.rest_norm not like '% tennis %' and n2.rest_norm not like '% tenis %'))))
                then 'distance'
                when same_name and distance_m <= {{ name_radius }} then 'same_name'
                when (facility_name or same_address or address_feature) and distance_m <= {{ facility_radius }} then 'facility_name'
           end as match_rule
    from candidates
),

-- footprint boxes listed once per 0.02 deg grid cell they cover (as in int_court_parent), so the place-in-box test is an equi-join on cells
footprint_cells as (
    select par.parent_id, par.minlat, par.maxlat, par.minlon, par.maxlon, y.cy, x.cx
    from {{ ref('stg_osm_parents') }} par,
         unnest(generate_series({{ grid_cell('par.minlat', 0.02) }}, {{ grid_cell('par.maxlat', 0.02) }})) as y(cy),
         unnest(generate_series({{ grid_cell('par.minlon', 0.02) }}, {{ grid_cell('par.maxlon', 0.02) }})) as x(cx)
    where par.kind_group in ('school', 'park', 'community', 'sports_facility')
      and par.bbox_area_deg2 <= {{ inside_max_area }}
),

in_footprint as (
    select p.place_id, c.venue_id,
           sqrt(power((p.lat - c.lat) * 110540, 2) + power((p.lon - c.lon) * cos(radians(p.lat)) * 111320, 2)) as distance_m
    from places p
    join footprint_cells par
      on par.cy = {{ grid_cell('p.lat', 0.02) }}
     and par.cx = {{ grid_cell('p.lon', 0.02) }}
     and p.lat between par.minlat and par.maxlat and p.lon between par.minlon and par.maxlon
    join courts c on c.parent_id = par.parent_id
    where true
      -- a human 'reject' in place_sport_overrides means the page names no courts or facility (ADR 0016): never place it by footprint
      and not exists (select 1 from {{ ref('place_sport_overrides') }} o where o.place_id = p.place_id and lower(trim(o.verdict)) = 'reject')
      and p.category in ({% for c in inside_categories %}'{{ c }}'{{ ',' if not loop.last }}{% endfor %})
      {% for w in not_inside_words %}and p.name_lc not like '%{{ w }}%'
      {% endfor %}
),

-- A person checked that this Overture place is the same facility as one OSM court group although no radius reaches it (seeds/place_venue_link.csv, ADR 0031).
seeded as (
    select l.place_id, c.venue_id,
           sqrt(power((p.lat - c.lat) * 110540, 2) + power((p.lon - c.lon) * cos(radians(p.lat)) * 111320, 2)) as distance_m
    from {{ ref('place_venue_link') }} l
    join places p on p.place_id = l.place_id
    join courts c on c.court_id = l.court_id
),

all_ruled as (
    select place_id, venue_id, distance_m, 'seed_link' as match_rule from seeded
    union all
    select place_id, venue_id, distance_m, match_rule from ruled where match_rule is not null
    union all
    select place_id, venue_id, distance_m, 'inside_facility' from in_footprint where distance_m <= {{ inside_radius }}
)

select place_id, venue_id, distance_m, match_rule
from (
    select *, row_number() over (
        partition by place_id
        order by case match_rule when 'seed_link' then 0 when 'distance' then 1 when 'same_name' then 2 when 'facility_name' then 3 else 4 end, distance_m, venue_id
    ) as rn
    from all_ruled
) x
where rn = 1
