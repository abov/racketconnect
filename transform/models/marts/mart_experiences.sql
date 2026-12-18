-- Experiences the map may show: verified rows only (ADR 0036). A discovery list; every row links out to the provider.
-- One row per offer; `sports` is the offer's semicolon list, each name checked against dim_sport by assert_experiences_valid.
select
    v.experience_id,
    v.experience_name,
    v.kind,
    v.destination,
    v.country,
    v.lat,
    v.lon,
    v.sports,
    v.who_can_play,
    v.price_note,
    v.info_url,
    v.evidence,
    v.verified_on
from {{ ref('stg_experiences') }} v
where v.status = 'verified'
