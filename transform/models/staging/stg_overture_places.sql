-- Racket-related places from Overture Maps (businesses, clubs, venues). Licensed CDLA-Permissive-2.0 / Apache-2.0 / CC0,
-- so unlike Google Places content it can be stored and republished with attribution (NOTICE.md).
select
    place_id,
    trim(name)                                                as place_name,
    {{ normalize_name('name') }}                              as name_norm,
    category,
    top_category,
    sub_category,
    cast(lat as double)                                       as lat,
    cast(lon as double)                                       as lon,
    cast(confidence as double)                                as confidence,
    {{ clean_website('website') }}                            as website,
    nullif(trim(phone), '')                                   as phone,
    nullif(trim(address), '')                                 as address_line,
    nullif(trim(city), '')                                    as city,
    nullif(trim(postcode), '')                                as postcode,
    license,
    source_dataset,
    release,
    {{ region_code('region') }}                               as region   -- from the border polygon at extract time (ADR 0014), not the address
from {{ source('raw', 'overture_places') }}
where lat is not null and lon is not null
  and coalesce(lower(operating_status), 'open') not in ('closed', 'permanently_closed')
  -- seeds/closed_places.csv: places that Overture still lists as open but that no longer exist (owner or public-page evidence)
  and place_id not in (select place_id from {{ ref('closed_places') }})
