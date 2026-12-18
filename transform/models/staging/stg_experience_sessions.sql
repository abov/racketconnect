-- Camp session dates as the camp's own page states them (owner 2026-12-10, ADR 0047): one row per start-end pair, from seeds/experience_sessions.csv.
-- Only rows whose page lists dates; resorts and "dates not posted" camps have none (never guessed). The date picker matches a camp when a session overlaps the picked days.
select
    trim(experience_key)                                        as experience_key,
    md5('experience/' || trim(experience_key))                 as experience_id,   -- internal join key only (not exported)
    cast(start_date as date)                                  as start_date,
    cast(end_date as date)                                    as end_date,
    nullif(trim(session_label), '')                           as session_label,
    nullif(trim(evidence), '')                                as evidence,
    cast(verified_on as date)                                 as verified_on
from {{ ref('experience_sessions') }}
