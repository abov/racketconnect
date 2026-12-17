# Beach tennis watch list (Santa Monica, Manhattan Beach, Hermosa Beach)

Added 2026-10-19 at the owner's request: keep an eye on the LA beach tennis organizers, which advertise tournaments on their own sites and Instagram before any governing-body calendar does. Read at every tournament refresh (`docs/tournament_refresh.md`, about every 2 weeks); public pages only, no logins (ADR 0007, ADR 0009 and its 2026-10-19 amendment).

| Organizer | Where | Instagram | What to read |
|---|---|---|---|
| Beach Tennis Santa Monica (BTSM) | https://www.beachtennissantamonica.com (Tournaments menu: Winter Kickoff Classic, Vision BT10s Series, Santa Monica Open) | @btsantamonica | The tournament pages; ITF BT10 / BT50 dates and fees |
| OLA Beach Tennis | https://olabeachtennis.com (home page links tournaments as `products/...`) | @olabeachtennis | Team Cup, Mixed Doubles, World Cup, Summer League |
| BT Cali Club (Manhattan and Hermosa Beach) | https://www.btcaliclub.com (home page banner links the event page) | @btcaliclub | Tournament pages such as `/halloween`; league page |
| Beach Tennis Love (aggregator, news and tournaments for all of the above) | https://beachtennislove.com/tournaments and `/blog` | @beachtennisluv | A good first read: it links each organizer's page. It lags the organizers (it still said Manhattan Beach for the November BT10s); the organizer's own page wins |

Courts used: Santa Monica Beach at Tower 26 (pins "Beach Tennis Santa Monica" and "OLA Beach Tennis"), Manhattan Beach 7th St, Hermosa Beach 14th St.

## Beyond LA (added 2026-12-04, owner request: don't miss beach tennis tournaments anywhere covered)
Part 3 does these too, and reports each as read or failed:
- One standard web search: `"beach tennis" tournament <this month> <year>` plus the covered regions (San Diego, San Francisco Bay, Texas, Arizona, Hawaii, British Columbia, Mexico), and one for next month. Add only what meets the rules below; out-of-region stops (Florida ITF BT10s) are not added.
- San Francisco Beach Tennis: https://www.sfbeachtennis.com/ and @sanfranciscobeachtennis (the site returned 404 on 2026-12-04; retry each run).
- Vancouver Beach Tennis Open (Vancouver Beach Tennis Club; the 2026 edition was Aug 22-23 at Locarno Beach per its Zeffy page `zeffy.com/en-CA/ticketing/vancouver-beach-tennis-open--2026`, which returns 403 to a fetch tool but opens in the browser pane): search for the next edition from May.
- ITF World Tennis beach tour calendar (https://www.world.tennis/en/tournament-calendar/beach-tennis-tour-calendar/): loads empty without a browser and has a bot check (2026-12-04): no cloud path; don't work around it, list it as unread.
- Instagram handles above are often unreadable in the cloud (429). Small tournaments may be posted only there: a run that cannot read them says so, by handle, in the PR body; no cloud path, so events seen only there stay unread until an organizer page posts them.

## Weekly page watch (added 2026-12-04)
`.github/workflows/event-source-watch.yml` hashes the organizer pages above, Beach Tennis Love, sfbeachtennis.com and the Vancouver Zeffy page every Monday (plain GET, one try, no workaround; Instagram and the ITF calendar are never fetched). A change opens or updates the issue "Event source watch: pages changed or unread", which Part 3 reads first. Zeffy (403) and sfbeachtennis.com (404) are expected to show as unread; at 2 runs they appear in `make exception-queue` for a local read.

## Rules
- Add an event only with a stated year and date; use the organizer's own page over any post or aggregator and note disagreements in `source_note`.
- Level: ITF BT10 / BT50 are `pro`; club and community events are `amateur`. A league's finals day is an event (owner decision 2026-10-19); the league season itself is not.
- Past events (the Sept 20 and Oct 18 BT10s, the July Santa Monica Open) are not added.
- Spectators: the owner says watching is usually free at beach tennis events (2026-10-19). The organizers' pages mostly do not say, so rows carry it as the owner's report, not as a confirmed fact; replace it with the page's wording when an organizer states admission.

## Read on 2026-10-19
Added: OLA Team Cup (Oct 25, sold out), Winter Kickoff Classic 2nd Edition (Nov 20-22), Vision BT10 Nov 20 and Nov 22 (ITF), and, from the BT Cali Club sweep, the CaliClub Halloween Tournament (Oct 25, PR for the Instagram sweep).
Added later the same day (owner request): BT Cali Club League 3rd Edition semifinals and finals (Nov 7) and BTSM League 3rd Edition Finals Day (Nov 14). Not added: the league seasons themselves, OLA Summer League (season), OLA Mixed Doubles (page has no dates).
Next: recheck in early November for a December / 2027 calendar (Santa Monica Open 2027, more BT10s).

## Read on 2026-12-04 (owner asked about Dec 12)
The CaliClub Christmas Tournament (Manhattan Beach, Dec 12) is already seeded (added 2026-11-24). No other tournament dated Dec 1 or later found in a covered region on the BT Cali Club, BTSM, OLA or Beach Tennis Love pages or by two web searches. Not read: Instagram, the ITF calendar, sfbeachtennis.com, the Vancouver Zeffy page.

## Read on 2026-12-04, local browser pane (logged out)
- Instagram, read: @btcaliclub, @btsantamonica, @olabeachtennis, @beachtennisluv, @sanfranciscobeachtennis (captions of the first 12 grid posts each; stories and images not read). No tournament dated Dec 5 or later other than the seeded CaliClub Christmas Tournament; BTSM and OLA mention 2027 without dates; OLA's Dec 4 holiday party is not a tournament.
- Vancouver Zeffy page, read: Aug 22-23, 2026 is past, not added.
- sfbeachtennis.com: 404 again. ITF calendar: unread (Incapsula bot check).
