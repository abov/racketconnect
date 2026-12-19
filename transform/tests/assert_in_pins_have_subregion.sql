{{ config(severity='warn') }}
-- Every Indian pin (region IU) belongs to one of the 36 states and union territories (in_entities, IN-AN to IN-WB). Fails when a new or moved IU pin has no row in seeds/venue_subregion.csv:
-- run `python ingestion/subregion_from_boundaries.py --region IU` and rebuild.
select venue_id, venue_name, lat, lon
from {{ ref('dim_venue') }}
where region = 'IU' and subregion is null
