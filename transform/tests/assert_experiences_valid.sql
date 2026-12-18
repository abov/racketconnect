-- Fails on a experience row that is internally inconsistent or unsafe to show:
--  * coordinates outside every covered region (typo)      * a sport that is not in the sport list
--  * a verified row with no evidence, date or https link   * a link that is not https
select experience_key, 'bad coordinates' as problem from {{ ref('stg_experiences') }}
where {{ outside_all_region_bboxes('lat', 'lon') }}
union all
select experience_key, 'unknown sport: ' || trim(s.sport)
from (select experience_key, unnest(string_split(sports, ';')) as sport from {{ ref('stg_experiences') }}) s
left join {{ ref('dim_sport') }} d on d.sport_name = trim(s.sport)
where d.sport_name is null
union all
select experience_key, 'link is not https' from {{ ref('stg_experiences') }}
where info_url is not null and info_url not like 'https://%'
union all
select experience_key, 'verified row missing evidence, date or official link' from {{ ref('stg_experiences') }}
where status = 'verified' and (evidence is null or verified_on is null or info_url is null)
