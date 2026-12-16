# Region queue (added 2026-12-16)

Raw-data refreshes for new or failed regions run by themselves, one at a time, with no Claude session checking in.

- **Queue:** `ingestion/region_queue.json`, in order. Each entry gives the add-region-raw inputs (`overture`, `osm`, `geocode`) and a `since` date.
- **Runner:** `.github/workflows/region-queue.yml` runs `ci/region_queue.py` after every add-region-raw or export-venues run and every 3 hours. If one of those is running it waits (it checks again 10 s before dispatching, because both share one concurrency group and a second pending run would cancel the first). Otherwise it dispatches the next entry. When all are done it dispatches export-venues once, so the new pins reach the map.
- **Done / stuck:** an entry is done when an add-region-raw run titled `add-region-raw <REGION>` succeeds on or after `since`. After `max_tries` failures it is skipped and the issue "Region queue: entries stuck" lists it with the failed run.
- **To add or rerun a region:** add an entry (or give it a new `since`) in a PR; the next queue run picks it up. Check the plan from anywhere: `python ci/region_queue.py --dry-run`.
- **Sessions:** don't dispatch add-region-raw by hand or schedule check-ins for it; edit the queue instead. A session is only needed when the stuck issue opens or a geocode PR fails `dbt-build`.
