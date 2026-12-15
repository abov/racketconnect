{{ config(severity='warn') }}
-- Every Icelandic pin belongs to one of the 8 landshlutar (IS-1 to IS-8). Fails when a new or moved IS pin has no row in seeds/venue_subregion.csv:
-- run `python ingestion/subregion_from_boundaries.py --region IS` and rebuild.
select venue_id, venue_name, lat, lon
from {{ ref('dim_venue') }}
where region = 'IS' and subregion is null
