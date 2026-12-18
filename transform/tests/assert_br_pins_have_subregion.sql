{{ config(severity='warn') }}
-- Every Brazilian pin belongs to one of the 27 states (BR-AC to BR-TO). Fails when a new or moved BR pin has no row in seeds/venue_subregion.csv:
-- run `python ingestion/subregion_from_boundaries.py --region BR` and rebuild.
select venue_id, venue_name, lat, lon
from {{ ref('dim_venue') }}
where region = 'BR' and subregion is null
