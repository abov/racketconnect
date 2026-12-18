# RacketConnect

A free map of places to play every racket sport: tennis, pickleball, padel, squash, badminton, table tennis and more. It covers the western, central and northeastern US, British Columbia and parts of Mexico.

**[Open the live map](https://abov.github.io/racketconnect/)**

| Play | Watch |
|---|---|
| ![Pickleball venues across LA and Orange County, clustered, with filters](docs/screenshots/map-play.png) | ![Upcoming pro events across California, with dates and organizer links](docs/screenshots/map-watch.png) |

## Why it's different
- **Every place, not only bookable ones:** parks, hitting walls, YMCAs and rec centers sit next to clubs.
- **Every racket sport on one map**, tennis, padel, squash, badminton, table tennis and many others including the lesser-known ones.
- **Honest labels:** official, reported or inferred, with a last-checked date. A listing cannot be bought; there is no paid or featured placement.
- **Links out, never books:** no accounts, fees or payments. Compared with [other apps](docs/competitor_scan.md): court finders cover one sport, booking apps cover only bookable clubs.

## Use it
- Find a court, an event to watch or a group to play with. No sign-in, no app to install.
- A first visit opens a few quick questions (what, which sport, where, what matters), then the map of what fits; "Skip, show me everything" is on every step. Shared links and return visits go straight to the map.
- Each place says how sure we are (official, reported or inferred) and when it was last checked.
- We link to the venue's own site. We never take bookings or payments.

## Help (2 ways)
1. **Short form, no account.** Every venue popup has "Report a problem or add info": pick what you saw, add a line, send. It takes under a minute.
2. **GitHub.** Open an issue, or send a pull request with a data or code fix. See [how to contribute](CONTRIBUTING.md).

## Run it locally
You need Python 3.12. No database or account.
```bash
pip install -r requirements.txt          # the only install most people need
python ingestion/split_app_data.py       # prepare the map's data files
python -m http.server 8765 --bind 127.0.0.1 --directory app   # this computer only; open http://localhost:8765
```
To change the data, see the [data guide](docs/data_guide.md). Every command: [docs/commands.md](docs/commands.md).

## Learn more
- [Project hub](https://abov.github.io/racketconnect/hub.html): every doc, page and tool, with a "start here" list.
- [How it's built](docs/architecture.md): the data pipeline and its checks.
- Dashboards: [data quality](https://abov.github.io/racketconnect/dashboard/quality) and [usage](https://abov.github.io/racketconnect/dashboard/usage) and [operations](https://abov.github.io/racketconnect/dashboard/ops) (production; local and testing links in [dashboard/README.md](dashboard/README.md)).
- Data for builders and AI tools: [`venues.json`](app/data/venues.json), the [data dictionary](app/data-dictionary.md), [`llms.txt`](app/llms.txt).
- Map data comes from OpenStreetMap and Overture Maps ([NOTICE.md](NOTICE.md)). License: [PolyForm Noncommercial 1.0.0](LICENSE) (free for noncommercial use; work up to 2026-12-18 also MIT, [LICENSE-MIT](LICENSE-MIT)).
