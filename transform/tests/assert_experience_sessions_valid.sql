-- Fails on a camp session row that cannot be trusted: a experience_key not in experiences, a row on a resort (resorts carry no dates,
-- owner 2026-12-10), an end before the start, a session over 120 days (a typo), or no evidence / verified_on.
select s.experience_key, 'unknown experience_key' as problem
from {{ ref('stg_experience_sessions') }} s left join {{ ref('stg_experiences') }} v using (experience_key)
where v.experience_key is null
union all
select s.experience_key, 'session dates on a ' || v.kind || ' (camps only)'
from {{ ref('stg_experience_sessions') }} s join {{ ref('stg_experiences') }} v using (experience_key)
where v.kind <> 'camp'
union all
select experience_key, 'missing or reversed dates' from {{ ref('stg_experience_sessions') }}
where start_date is null or end_date is null or end_date < start_date or end_date - start_date > 120
union all
select experience_key, 'missing evidence or verified_on' from {{ ref('stg_experience_sessions') }}
where evidence is null or verified_on is null
