{#- The region files of the split manual_venues seed (transform/seeds/manual_venues/manual_venues_<region>.csv, ADR 0065).
    stg_manual_venues unions one seed per entry. A new region's first row needs its code here (and the file);
    ci/check_seed_evidence.py fails when this list and the files differ. -#}
{% macro manual_venue_regions() %}
{{ return(['ab', 'ak', 'ar', 'az', 'bc', 'br', 'ca', 'co', 'gl', 'hi', 'ia', 'id', 'is', 'ks', 'la', 'ma', 'mn', 'mo', 'mx', 'nc', 'ne', 'nl', 'nm', 'nv', 'ny', 'ok', 'on', 'or', 'qc', 'tx', 'ut', 'wa', 'wy']) }}
{% endmacro %}
