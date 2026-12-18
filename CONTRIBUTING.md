# Contributing to RacketConnect

Thank you for helping. RacketConnect is a map that links out to venues; it takes no bookings or payments. Honesty matters more than
polish: label what is guessed, and only mark something confirmed when you can show how you know.

## Two ways to help
1. **Short form, no account.** Every venue popup has "Report a problem or add info": pick what you saw, add a line, send. It takes
   under a minute. The owner's importer screens each report (spam, personal details, https links only) and a reviewer checks it. A sport
   you only heard about shows as "Reported, not independently confirmed" until more people or an official page back it.
2. **GitHub.** Open an issue (the "Suggest a change" form, or a plain issue for anything else) or send a pull request with a data or code
   fix (below). Approved issues become pull requests automatically.

## Editing data
Data lives in CSV seeds in `transform/seeds/`. Edit these, never the files noted as generated:
- `manual_venues.csv`: venues no dataset knows. Set `confirmation` to `visited`, `official` or `reported`, with `confirmed_on` and `evidence`.
- `venue_actions.csv`: link-outs (booking, open play, classes). Keep `verified_on` and `evidence`.
- `venue_leads.csv`: claims not yet placed or checked. Leads are not shown on the map.
- `watch_events.csv` (https links only), `place_sport_overrides.csv`, `sport_aliases.csv`, `closed_places.csv` (Overture places that no longer exist).

Do not edit `transform/seeds/all_racquet.csv`; it is overwritten from the Google Sheet.

Then run `make build` (needs Python, dbt and DuckDB; see the README) and include the result in your pull request.

## Rules
- Public pages and what you saw yourself only. Never use or share anyone's logins (Playtomic, PlayByPoint, Padel Up and similar), and
  never read logged-in pages.
- Do not use Google Maps or Google Places data (its terms forbid storing it). OpenStreetMap and Overture are fine.
- Do not copy text, reviews or photos from Yelp, Reddit or similar. Record the link in `source_url` and write your own summary.
- No personal information: no names or phone numbers of individuals.
- Every confirmation needs a date and evidence a reviewer can check. If you cannot confirm it, submit it as `reported` or as a lead.
- Keep changes small: one venue or one batch of related rows per pull request.

See [ADR 0007](docs/decisions/0007-confirmation-levels-and-leads.md) and [ADR 0008](docs/decisions/0008-contributors-and-confirmation-workflow.md).
By contributing you agree your contribution is released under the [PolyForm Noncommercial License 1.0.0](LICENSE), and that the owner may also license it to others, commercial use included.
