# 0064. Source registry and a common source interface

Date: 2026-12-17. Status: proposed. Part of `docs/global_scale_plan.md`.

## Context
Only OSM and Overture are scripted. City rec pages, booking-platform club pages (public pages only, ADR 0007), federation calendars and club sites are researched by hand; `docs/event_sources.csv` and `docs/recheck_queue.csv` cover ~200 sources. Worldwide this means tens of thousands of sources; hand rechecks do not scale.

## Decision (proposed)
- One registry seed (`source_registry.csv`, superseding the two docs CSVs): `source_id, url, kind (osm|overture|city_rec|platform_club|federation|club_site|social_link), sports, region, cadence_days, last_checked, last_changed, last_yielded, status, robots_ok`.
- Each kind implements fetch -> change detection (hash / Last-Modified, as `make check-pages` does) -> extract candidate facts -> propose seed rows with evidence. Only changed pages reach extraction.
- Extraction uses `ingestion/page_reader.py`; its Claude engine switches on under ADR 0019's spend cap once its precision bar is met.
- Instagram/Facebook/WhatsApp: no scraping (terms); found via search or community reports and stored as link-outs only.
- Cadence adapts: sources that never yield get checked less often.

## Progress
- Step 1 (2026-12-17): `ingestion/build_source_registry.py` writes `docs/source_registry.csv`, a generated inventory (1,803 hosts, 7,259 seed citations; playtomic.com 1,012, seattle.gov 205). Kinds outside `event_sources.csv` are inferred from the host. Not in CI (a check would make every seed PR touch the file); rerun at each sync.
- Step 2 (2026-12-17): `yield_90d`, `last_yielded`, `cadence_days` (7 event sources, 14/30/60/90/180 by facts and yield, blank for social links and rejected/blocked) and `next_check`; 311 hosts due on 2026-12-17.
- Step 3 (2026-12-17): `check_page_changes.py` (`make check-pages`) takes each page's due date from its host's `cadence_days` (30 for unlisted hosts), never fetches blank-cadence hosts (78 social/blocked pages of 2,064), and runs never-checked pages first, then hosts with the most facts. `--max-age-days` still forces one age for all.
- Step 4 (2026-12-17): the page set is every URL any fact seed cites (`build_source_registry.cited_urls`), 3,718 pages on 1,803 hosts (was 2,064 from `venue_actions` + `manual_venues` websites); 3,614 fetchable.
- Step 5 (2026-12-17): `make sources` reads `data/raw/page_checks.csv` when present and adds `pages`, `last_checked`, `pages_changed`, `pages_unread`; a host with a changed page gets half its cadence (min 7), and `next_check` counts from the later of last verified and last checked. The results file is local, so regenerate the registry on the machine that ran `make check-pages` (a run without it blanks those columns).
- Step 6 (owner OK 2026-12-17): `.github/workflows/page-watch.yml`, daily 11:17 UTC from 2027-01-15 (end of the recheck pause), 400 pages a run (steady load ~1,150/week, first full pass ~9 days), results kept as the `page-checks` release asset, one registry PR per run listing changed/gone pages; merged by a session, no auto-merge (ADR 0019). $0: no model, public-repo Actions.
- Step 7 (2026-12-17): `ingestion/reader_queue.py` maps `changed` pages back to the venue rows citing them (`venue_ref, venue_name, city, url`, the `page_reader.py --input` shape); `gone` pages stay closure leads. The page watch runs the free rules engine on that queue and commits `docs/page_watch_candidates.csv` (inferred) in its PR. Claude engine: off until ADR 0017's bar, a key and a cap.
- Step 8 (2026-12-17): `ingestion/apply_reader_candidates.py` triages each candidate against the seeds (agree / conflict / new / skip) into `docs/reader_triage.csv` and prints agreement per field (the pilot's 48 candidates: 20 comparable, all agree). `--apply` appends only `new` court counts and settings for venue_id pins, with lat/lon from the venue's other seed rows and evidence naming the automated read and its quote; manual_venues rows, conflicts, sport, access, address and booking links stay for a session. The page watch runs triage only; a session runs `--apply` and reviews the diff.
- Next: once a field's agreement stays high over several runs, propose to the owner that its `new` rows auto-merge (ADR 0019).

## Consequences
Rechecks become a scheduled job, not sessions. Needs a spend cap decision and a precision gate per kind. Robots.txt and rate limits honoured per domain via `ingestion/useragent.py`.
