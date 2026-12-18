-- Experiences: stay-and-play resorts, camps, academies and tours, curated in seeds/experiences.csv.
-- Link-out only (ADR 0007, 0036): `info_url` is the provider's own page; nothing is booked or sold here.
-- `status` = verified (own page or a dated news item, with evidence + verified_on) or lead (stays in the seed, never shown).
select
    trim(experience_key)                                        as experience_key,
    md5('experience/' || trim(experience_key))                 as experience_id,   -- internal join key only (not exported)
    trim(name)                                                as experience_name,
    lower(trim(kind))                                         as kind,
    trim(destination)                                         as destination,
    upper(trim(country))                                      as country,
    cast(lat as double)                                       as lat,
    cast(lon as double)                                       as lon,
    trim(sports)                                              as sports,
    lower(trim(who_can_play))                                 as who_can_play,
    nullif(trim(price_note), '')                              as price_note,
    nullif(trim(info_url), '')                                as info_url,
    nullif(trim(evidence), '')                                as evidence,
    cast(verified_on as date)                                 as verified_on,
    lower(trim(status))                                       as status
from {{ ref('experiences') }}
