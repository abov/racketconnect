-- Session dates of the experiences the map shows (verified rows only, ADR 0036 / 0047). Link-out only: dates are the camp's own, availability is not known.
select
    s.experience_id,
    s.start_date,
    s.end_date,
    s.session_label
from {{ ref('stg_experience_sessions') }} s
join {{ ref('mart_experiences') }} v on v.experience_id = s.experience_id
