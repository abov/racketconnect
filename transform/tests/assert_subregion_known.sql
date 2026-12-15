-- Every subregion code in seeds/venue_subregion.csv is a known entity: a Mexican federal entity (mx_entities) or an Icelandic region (is_entities, ADR 0055).
select subregion from {{ ref('venue_subregion') }}
where subregion not in (select subregion from {{ ref('mx_entities') }} union select subregion from {{ ref('is_entities') }})
union all
select subregion from {{ ref('dim_venue') }}
where subregion is not null and subregion not in (select subregion from {{ ref('mx_entities') }} union select subregion from {{ ref('is_entities') }})
