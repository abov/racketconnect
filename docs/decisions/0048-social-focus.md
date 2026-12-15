# 0048. Social focus: find games, leagues and people, and show what is popular

Date: 2026-12-09. Status: partly built (owner asked for this direction on 2026-12-09). Built 2026-12-11: social-first ordering, dashboard "Most viewed", the "Popular on RacketConnect" tag; leagues pass partly done; "Start one" kit (B) deferred, accounts (C) not planned; see Phases. Invitations decided (owner 2026-12-09): A now, B after the beta. Builds on ADR 0015 (mission), 0040 (open play), 0045-0047 (question flow and dates).

## Context
The owner wants RacketConnect to lean social: besides finding a court or an event, a visitor should find leagues, open play and other games to join, and see which places and activities are popular. A check of the export on 2026-12-09 shows how far the data goes:
- **Recurring games** (`social_events`, 170 series): kinds `open_play`, `social_night`, `mixer`, `club_night`, `match_play`, `meetup`. No `league` kind. 99 state weekdays (`dw`), 82 a clear time (`hs`).
- **Leagues** appear only as a link kind on venues (`venue_actions.kind = league`), with no days, season or level.
- **Player groups** (`player_groups`, 58) and apps (`player_platforms`, 10): no days.
- **Venue hours**: 44 `venue_hours` seed rows, 158 of about 32,000 venues with any hours text (2026-12-14); events 179 of 181 dated.
- **Popularity data**: GoatCounter counts venue opens and link-outs (usage dashboard), and `search_interest.csv` has Google Trends interest by metro. Both measure interest, not play (`docs/court_usage_plan.md`).

## Decision (proposed)
1. **Social first in the question flow.** "Join a game or event that's on" and "I need players" (ADR 0046) lead with leagues, open play, drop-ins and social series, then venues. Every listing links out to the organiser for sign-up. RacketConnect still takes no bookings, payments or sign-ups.
2. **Leagues become listings.** Add `league` as a `social_events` kind, with season dates and level only where the organiser's page states them (blank otherwise, never guessed). Same evidence rules as other seeds: public pages only, `verified_on`, link out. The data pass runs as its own session (scope below).
3. **Days on social listings.** The weekday gaps in existing series are filled from their own pages before the date picker (ADR 0047) is built, so "what's on my days" works for games first. Venue hours stay a gradual effort, most-opened venues first.
4. **Popularity, honestly labelled.**
   - Dashboard: a "Most viewed" section per region and sport (venue opens and link-outs, last 30 days) next to the existing usage pages.
   - App and question flow: a light "Popular on RacketConnect" tag only above a minimum count (e.g. 20 opens in 30 days), worded as views, never as "busy" or "players". No tag below the threshold, so a few clicks never make a place look busy. Counts are aggregates from GoatCounter; nothing about individual visitors.
   - Search interest (Trends) may show as "Most searched sport here" at metro level, labelled with its source.
5. **No accounts, no hosting, no matching (unchanged).** The app does not host games, invite people or store data about individuals (ADR 0015, `docs/player_finding_plan.md`).

## Invitations (owner ruling 2026-12-09: A now, B after the beta or next year, C not planned)
"Being invited onto games" needs accounts, profiles or contact details, moderation and a privacy policy, and makes the app a host, not a directory. Options:
- **A. Link out only (chosen, now):** list games and groups; the organiser handles invites (Meetup, WhatsApp, club pages, booking apps).
- **B. "Start one" kit** (next: after the beta or next year; do not build yet; plan in `docs/player_finding_plan.md`): post text and a suggested venue for the visitor to share on their own channels. Still no accounts.
- **C. Accounts and invites in the app (not planned):** would need a separate ADR covering identity, safety, minors, moderation, data retention and cost. Not started without the owner's ruling.

## Consequences
- The social path works with data we can verify, with no new personal data.
- Popularity is shown as interest, with a threshold, so it cannot overstate thin traffic.
- Leagues need a new seed kind and a research pass; days on existing series need a fill pass. Both are data work, not app work.

## Phases (later builds)
1. Leagues pass and weekday fill on social series (separate session). Leagues partly done (2026-12-11): CA, WA, OR and MX rows exist; Texas pickleball added 2 (Pickle Lab, The Woodlands). Remaining: other Texas, AZ, NV and western-state leagues; Pickleball Social (Houston) leagues; recheck Pickle Mania and Falls Town Courts.
2. Dashboard "Most viewed" section (built 2026-12-11: usage page, city and sport-in-city, 30 days, 20-open threshold flag).
3. Popular tag built 2026-12-11: `ingestion/popular_views.py` writes `app/data/popular.json` (city and sport-in-city, 30 days, 20+ opens, rounded down; refreshed weekly by `usage-refresh.yml`); the map shows "Popular on RacketConnect" on list rows and the venue panel. City level only, no per-venue count. Social-first ordering built 2026-12-11: Join a game / I need players add `lead=games`; the results list opens with up to 3 series in view (leagues first, then nearest), each linking out to the organiser, then "All N games and leagues" (Watch & Social), then venues. The Popular tag stays on venue rows only. With no series in view the list says "No games or leagues listed here yet; venues below." and still lists venues; series with blank days stay listed with the "Day not listed" badge under a date pick (checked 2026-12-11). This was the last phase 3 item.
4. Invitations: A is the rule now (no work). B ("Start one" kit) after the beta or next year, not before. C not planned.
