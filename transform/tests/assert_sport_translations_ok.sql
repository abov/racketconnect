-- ADR 0072 item 3: no blank name or blurb, blurb at most 200 characters (as the sheet's), one row per sport and language.
select sport, lang, 'blank name or blurb' as problem from {{ ref('sport_translations') }}
where trim(coalesce(name, '')) = '' or trim(coalesce(blurb, '')) = ''
union all
select sport, lang, 'blurb over 200 characters' from {{ ref('sport_translations') }}
where length(blurb) > 200
union all
select sport, lang, 'duplicate row' from {{ ref('sport_translations') }}
group by sport, lang having count(*) > 1
