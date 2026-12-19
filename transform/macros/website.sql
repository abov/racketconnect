{# Reduce a website to its bare domain: 'HTTPS://www.Example.com:8080/a?b#c' -> 'example.com'.
   MUST stay in step with domain_of() in ingestion/check_websites.py, or checked domains will not join back.
   Plain string functions only (no regex). #}
{% macro website_domain(col) -%}
  case
    when {{ col }} is null or trim({{ col }}) = '' then null
    when split_part(split_part(split_part(split_part(replace(replace(lower(trim({{ col }})), 'https://', ''), 'http://', ''), '/', 1), '?', 1), '#', 1), ':', 1) like 'www.%'
      then substr(split_part(split_part(split_part(split_part(replace(replace(lower(trim({{ col }})), 'https://', ''), 'http://', ''), '/', 1), '?', 1), '#', 1), ':', 1), 5)
    else split_part(split_part(split_part(split_part(replace(replace(lower(trim({{ col }})), 'https://', ''), 'http://', ''), '/', 1), '?', 1), '#', 1), ':', 1)
  end
{%- endmacro %}

{# ok / dead / unknown from the website check; 'unchecked' when we have a website but no check row yet; null when no website. #}
{% macro website_status(website_col, status_col) -%}
  case
    when {{ website_col }} is null or trim({{ website_col }}) = '' then null
    when {{ status_col }} is null then 'unchecked'
    else {{ status_col }}
  end
{%- endmacro %}

{# Trim a website and drop invisible zero-width characters (U+200B-U+200D, U+2060, U+FEFF) that some sources paste into links
   (Overture: 'http://www.\u200bfoxmeadowtennisclub.\u200bcom'); they make a look-alike host and fail ci/check_new_links.py.
   Plain replace() only, so it runs on any engine. Empty -> null. #}
{# A website must name a real host: 'http://www.ldbalive/' (Overture, SMR Badminton club Latur, 2026-12-19) has none, so it is dropped (null). #}
{% macro clean_website(col) -%}
  case when {{ website_domain("nullif(trim(" ~ strip_invisible(col) ~ "), '')") }} like '%.%'
    then nullif(trim({{ strip_invisible(col) }}), '')
  end
{%- endmacro %}

{# The same zero-width characters, dropped from any text (OSM addr:* tags put two into a Bellingham WA address line). #}
{% macro strip_invisible(col) -%}
  replace(replace(replace(replace(replace({{ col }}, chr(8203), ''), chr(8204), ''), chr(8205), ''), chr(8288), ''), chr(65279), '')
{%- endmacro %}
