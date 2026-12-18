# Feedback: beta round plan and findings

Merged 2026-11-12 from `feedback_round.md`, `feedback_findings.md`; each is now a section below.

## Owner checklist (read this first; nothing has been sent)

Round postponed with no date (owner 2026-12-04). Invite wording was checked against the app code on 2026-12-08; what code cannot show is in the phone check.
- [x] GoatCounter (ADR 0013, site `courts`): own visits excluded. Date done: 2026-11-29 (laptop), 2026-11-29 (phone). Do not quote usage numbers from before it. To redo on a new device or browser: open `https://abov.github.io/courtconnect-ca/#toggle-goatcounter` once (visit it again to turn counting back on).
- [ ] **Pick the start date.** Write it in "Feedback findings" below (start, and end = start + 14 days), then fill `[date]` (day 14) in every invite message. Refresh the baseline there from `make quality` first (it is marked stale).
- [ ] **Hard-refresh** the live map after the last deploy (Pages caches up to 10 minutes), then do the phone check.
- [ ] **Phone check** (about 5 minutes, live map on your phone): the steps below match the code; confirm they match the screens:
  - "Play" / "Events" tabs sit below the All / Established / Organized / Casual pills, above the sport picker.
  - Pick a sport: a "Find people to play (N groups, M apps) ›" line appears under the sport picker (it is hidden when a sport has no group and no app).
  - Tap Filters: "Find by court size" is the first row (labelled "Size"). The popover no longer has "Open play today/tonight" chips (removed 2026-12-04); "Open now" and "Open at a time" remain.
  - Open a place: the correction links are inside the collapsed "Details, sources and corrections" ("Report a problem or add info", then "Or suggest it on GitHub"). There is no button called "Suggest a change".
  - Tap a website or club Instagram link in a popup: it opens in a new tab and reads as expected (link-out, step 3).
  - Open `https://abov.github.io/courtconnect-ca/?ref=friend-test` once and check nothing looks different; it should be counted as `ref/friend-test` in GoatCounter.
- [ ] **Who to ask:** see the mix below (8 messages ready to paste). Pick the real person for each tag, ask individually (not a group chat), at least 2 outside the Bay Area and LA. No mailing list.

## Feedback round plan (friends beta, December 2026)

Goal: learn whether RacketConnect helps people find a place to play, watch or find people to play with, and what is missing, before choosing between staying personal, open source or a paid layer. Output: a ranked backlog (`docs/feedback.md`) and real numbers for the scorecard. Dates are TBD (owner picks the start; the round is 2 weeks).

### Who (6 to 10 people, ask first, no mailing list)
Mix on purpose: 2 tennis, 2 pickleball, 1 padel, 1 beach tennis or squash, 1 badminton or table tennis, 1 person not into apps (usability check) = 8 people. At least 2 live outside the Bay Area and LA (Sacramento, Central Valley, San Diego, Nevada) to test coverage elsewhere.

### Timeline
Day 1 invite (individually, not a group chat) -> day 7 to 10 one check-in -> day 14 replies due -> within 3 days write the findings.

### Invite messages
One message per person, sent individually (not a group chat). Replace `[name]`, the bracketed place or sport, and `[date]` (day 14 of the round). Tags are sport or area only (`friend-<a-z0-9-, up to 20>`, checked by `REF_RE` in `app/index.html`; never initials); GoatCounter then shows one `ref/friend-<tag>` row per group. Wording checked against the app 2026-12-08. The areas below are suggestions: swap them for where each person lives, and keep the tag matching.

**1. Tennis, Bay Area** (`?ref=friend-tennis-bay`)

> Hey [name]! I built a free map of racket-sport spots across the western U.S. (tennis, pickleball, padel, squash and more) and I'd love your honest take before I decide what to do with it.
>
> Link: https://abov.github.io/courtconnect-ca/?ref=friend-tennis-bay
>
> About 10 minutes over the next two weeks, phone is fine:
> 1. Find a place near you to play tennis this week. Is there one you didn't know?
> 2. Look up a Bay Area club or park court you know. Is it there and correct?
> 3. Open a place and tap a link (its website, open play, a club's Instagram). Did it go where you expected?
> 4. Tap "Events" for tournaments and matches, or pick a sport and tap "Find people to play" under the sport picker (it only shows when a group or app is listed). Anything useful?
> 5. Optional: if something is wrong, open that place, tap "Details, sources and corrections", then "Report a problem or add info".
> 6. Optional: tap Filters, then "Find by court size", pick a sport you want to play and see if the bigger courts it says it fits inside (and the close seconds) make sense.
>
> A text back is fine: did you find what you wanted, what was missing or wrong, would you use it again and for what, anything confusing (like "confirmed" vs "inferred")?
>
> It's early and some areas are thin, so gaps and mistakes are exactly what I want to hear. It only counts anonymous visits (no accounts, no cookies, no names), and I won't share what you tell me with your name on it. Could you get back to me by [date]? Thank you!

**2. Tennis, Sacramento area (outside Bay Area / LA)** (`?ref=friend-tennis-sac`)

> Hey [name]! I built a free map of racket-sport spots across the western U.S. (tennis, pickleball, padel, squash and more) and I'd love your honest take before I decide what to do with it.
>
> Link: https://abov.github.io/courtconnect-ca/?ref=friend-tennis-sac
>
> About 10 minutes over the next two weeks, phone is fine:
> 1. Find a place near you to play tennis this week. Is there one you didn't know?
> 2. Look up a Sacramento-area club or park court you know. Is it there and correct?
> 3. Open a place and tap a link (its website, open play, a club's Instagram). Did it go where you expected?
> 4. Tap "Events" for tournaments and matches, or pick a sport and tap "Find people to play" under the sport picker (it only shows when a group or app is listed). Anything useful?
> 5. Optional: if something is wrong, open that place, tap "Details, sources and corrections", then "Report a problem or add info".
> 6. Optional: tap Filters, then "Find by court size", pick a sport you want to play and see if the bigger courts it says it fits inside (and the close seconds) make sense.
>
> A text back is fine: did you find what you wanted, what was missing or wrong, would you use it again and for what, anything confusing (like "confirmed" vs "inferred")?
>
> It's early and some areas are thin, so gaps and mistakes are exactly what I want to hear. It only counts anonymous visits (no accounts, no cookies, no names), and I won't share what you tell me with your name on it. Could you get back to me by [date]? Thank you!

**3. Pickleball, San Diego area (outside Bay Area / LA)** (`?ref=friend-pickle-sd`)

> Hey [name]! I built a free map of racket-sport spots across the western U.S. (tennis, pickleball, padel, squash and more) and I'd love your honest take before I decide what to do with it.
>
> Link: https://abov.github.io/courtconnect-ca/?ref=friend-pickle-sd
>
> About 10 minutes over the next two weeks, phone is fine:
> 1. Find a place near you to play pickleball this week. Is there one you didn't know?
> 2. Look up a San Diego-area court you know. Is it there and correct?
> 3. Open a place and tap a link (its website, open play, a club's Instagram). Did it go where you expected?
> 4. Tap "Events" for tournaments and matches, or pick a sport and tap "Find people to play" under the sport picker (it only shows when a group or app is listed). Anything useful?
> 5. Optional: if something is wrong, open that place, tap "Details, sources and corrections", then "Report a problem or add info".
>
> A text back is fine: did you find what you wanted, what was missing or wrong, would you use it again and for what, anything confusing (like "confirmed" vs "inferred")?
>
> It's early and some areas are thin, so gaps and mistakes are exactly what I want to hear. It only counts anonymous visits (no accounts, no cookies, no names), and I won't share what you tell me with your name on it. Could you get back to me by [date]? Thank you!

**4. Pickleball, LA area** (`?ref=friend-pickle-la`)

> Hey [name]! I built a free map of racket-sport spots across the western U.S. (tennis, pickleball, padel, squash and more) and I'd love your honest take before I decide what to do with it.
>
> Link: https://abov.github.io/courtconnect-ca/?ref=friend-pickle-la
>
> About 10 minutes over the next two weeks, phone is fine:
> 1. Find a place near you to play pickleball this week. Is there one you didn't know?
> 2. Look up an LA-area court you know. Is it there and correct?
> 3. Open a place and tap a link (its website, open play, a club's Instagram). Did it go where you expected?
> 4. Tap "Events" for tournaments and matches, or pick a sport and tap "Find people to play" under the sport picker (it only shows when a group or app is listed). Anything useful?
> 5. Optional: if something is wrong, open that place, tap "Details, sources and corrections", then "Report a problem or add info".
>
> A text back is fine: did you find what you wanted, what was missing or wrong, would you use it again and for what, anything confusing (like "confirmed" vs "inferred")?
>
> It's early and some areas are thin, so gaps and mistakes are exactly what I want to hear. It only counts anonymous visits (no accounts, no cookies, no names), and I won't share what you tell me with your name on it. Could you get back to me by [date]? Thank you!

**5. Padel** (`?ref=friend-padel`)

> Hey [name]! I built a free map of racket-sport spots across the western U.S. (tennis, pickleball, padel, squash and more) and I'd love your honest take before I decide what to do with it.
>
> Link: https://abov.github.io/courtconnect-ca/?ref=friend-padel
>
> About 10 minutes over the next two weeks, phone is fine:
> 1. Find a place near you to play padel this week. Is there one you didn't know?
> 2. Look up a padel club you know. Is it there and correct?
> 3. Open a place and tap a link (its website, open play, a club's Instagram). Did it go where you expected?
> 4. Tap "Events" for tournaments and matches, or pick a sport and tap "Find people to play" under the sport picker (it only shows when a group or app is listed). Anything useful?
> 5. Optional: if something is wrong, open that place, tap "Details, sources and corrections", then "Report a problem or add info".
>
> A text back is fine: did you find what you wanted, what was missing or wrong, would you use it again and for what, anything confusing (like "confirmed" vs "inferred")?
>
> It's early and some areas are thin, so gaps and mistakes are exactly what I want to hear. It only counts anonymous visits (no accounts, no cookies, no names), and I won't share what you tell me with your name on it. Could you get back to me by [date]? Thank you!

**6. Beach tennis (for a squash player: use the sport name and tag `friend-squash`)** (`?ref=friend-beachtennis`)

> Hey [name]! I built a free map of racket-sport spots across the western U.S. (tennis, pickleball, padel, squash and more) and I'd love your honest take before I decide what to do with it.
>
> Link: https://abov.github.io/courtconnect-ca/?ref=friend-beachtennis
>
> About 10 minutes over the next two weeks, phone is fine:
> 1. Find a place near you to play beach tennis this week. Is there one you didn't know?
> 2. Look up a beach or club you know. Is it there and correct?
> 3. Open a place and tap a link (its website, open play, a club's Instagram). Did it go where you expected?
> 4. Tap "Events" for tournaments and matches, or pick a sport and tap "Find people to play" under the sport picker (it only shows when a group or app is listed). Anything useful?
> 5. Optional: if something is wrong, open that place, tap "Details, sources and corrections", then "Report a problem or add info".
>
> A text back is fine: did you find what you wanted, what was missing or wrong, would you use it again and for what, anything confusing (like "confirmed" vs "inferred")?
>
> It's early and some areas are thin, so gaps and mistakes are exactly what I want to hear. It only counts anonymous visits (no accounts, no cookies, no names), and I won't share what you tell me with your name on it. Could you get back to me by [date]? Thank you!

**7. Badminton (for a table tennis player: use the sport name and tag `friend-tabletennis`)** (`?ref=friend-badminton`)

> Hey [name]! I built a free map of racket-sport spots across the western U.S. (tennis, pickleball, padel, squash and more) and I'd love your honest take before I decide what to do with it.
>
> Link: https://abov.github.io/courtconnect-ca/?ref=friend-badminton
>
> About 10 minutes over the next two weeks, phone is fine:
> 1. Find a place near you to play badminton this week. Is there one you didn't know?
> 2. Look up a gym or club you know. Is it there and correct?
> 3. Open a place and tap a link (its website, open play, a club's Instagram). Did it go where you expected?
> 4. Tap "Events" for tournaments and matches, or pick a sport and tap "Find people to play" under the sport picker (it only shows when a group or app is listed). Anything useful?
> 5. Optional: if something is wrong, open that place, tap "Details, sources and corrections", then "Report a problem or add info".
>
> A text back is fine: did you find what you wanted, what was missing or wrong, would you use it again and for what, anything confusing (like "confirmed" vs "inferred")?
>
> It's early and some areas are thin, so gaps and mistakes are exactly what I want to hear. It only counts anonymous visits (no accounts, no cookies, no names), and I won't share what you tell me with your name on it. Could you get back to me by [date]? Thank you!

**8. Not into apps** (`?ref=friend-noapp`; short on purpose, it is a usability check)

> Hey [name]! I made a free map of places to play racket sports in the western U.S. and I'd like to see if a non-techie can use it. I'm testing the map, not you.
>
> Link: https://abov.github.io/courtconnect-ca/?ref=friend-noapp
>
> Five minutes on your phone, whenever you have it:
> 1. Look for a place near you where you could play [their sport, or any racket sport you've tried].
> 2. Look up [a place you know]. Is it there and correct?
> 3. Open a place and tap one of its links. Did it go where you expected?
>
> Text me back whatever you got stuck on or found confusing, even tiny things ("I didn't know what to tap"). It only counts anonymous visits (no accounts, no cookies, no names). Could you get back to me by [date]? Thank you!

Check-in (day 7 to 10):

> Quick check-in: have you tried the map? Even one thing missing or wrong helps. Did you use it to decide where to play this week?

When they reply, ask what they did, not whether they liked it ("What did you search for first?"). If they would pay for something, ask what and how much, once, at the end.

### Questions to cover (any order, async is fine)
1. Did you find what you wanted (yes / partly / no)? What was missing?
2. Anything wrong or out of date? Which place?
3. Did the labels (confirmed, inferred, reported, members only) make sense? More or less trust because of them?
4. What would make you open this instead of Google Maps, weekly?
5. Would you pay for anything (club-managed listings, open-play alerts)? How much, honestly?
6. Who else would use it?
7. Did you find someone to play with through the site (a group, open play, an app we link)? Would you want to post that you are looking for a partner? (Evidence for ADR 0024; "no" is a useful answer.)

#### Built since the first draft (questions 12 and 13: one line each)
12. Do the Established / Organized / Casual pills (top of the panel, above the tabs) help you pick a sport, or confuse you? They are inferred from the sport sheet (world federation, named governing body), not from pro play: would you want a real pro-tour label? (`docs/archive/session_digest.md`)
13. Did you ever want to search by court size or net height, or ask "I have a tennis court, what else fits?" Did "Find by court size" (top of Filters) give results that made sense? (`docs/archive/session_digest.md`)

#### Ask-first ideas (questions 8 to 11, 14 and 15: one line each, a quick yes / maybe / no is enough; skip if the person is short on time)
These four ideas are marked "ask in the beta first" in CLAUDE.md. Nothing is built for them; the answers decide whether they are.
8. When you look for people to play with, what matters: their level, their age group, both, or neither? Where do you look today (an app, Facebook, WhatsApp, Reddit, Meetup, your club)? If nobody near you has a group, would a ready-to-post "start one" kit with a suggested court help? (`docs/player_finding_plan.md`)
9. If you often look at one sport, would a single dismissible card suggesting a related sport nearby ("Like Pickleball? Try Padel, 2 miles away") be helpful, annoying, or ignored? Where would you expect it? (`docs/sport_recommendation_plan.md`, section 6)
10. Would you want an email when something changes at a spot you saved, or when a new court opens near you? How often is too often? (ADR 0025; "no" is a useful answer)
11. Would a rough cost label ("Free / $ / $$ / $$$") on each place help you choose? Would you trust it if it said "estimated"? (No tier is built; members-only places would get none.)
14. Would you tap a quick "how busy is it right now?" (empty / some / full) when you are at a court, if it took one tap and no sign-in? Would you trust the same from strangers before you drive there? (`docs/court_usage_plan.md`; nothing is built)
15. Would you use a link to a racket-sport dating app (e.g. Date a Player, PickleMatch, PickleDate, Dink Date!, GRASS, or the dating options in Playtomic and DiNKR) next to the player apps in Watch & Social, or would it feel out of place on a court map? Have you tried any of them? (Link-out only, no accounts or matching; `docs/status.md`, after beta; nothing is built)

### Numbers (GoatCounter, directional only with 6 to 10 people; say so wherever they are shared)
| Question | Measure | First target |
|---|---|---|
| Is it used? | visits per `ref=friend-*` tag | most invitees open it 2+ times |
| Does it deliver? | `linkout` / `venue-open` | 25% or more |
| Where do people look? | `sport` events vs venues per sport | top 3 requested sports have 20+ venues |
| Do people contribute? | `suggest-change` + `report-form` + `osm-edit` | at least 3 in two weeks |
| Do the extras land? | `this-week-open`, `shortlist-add`, `share` | note counts, no target yet |
| Do the new finders land? | `tier/*`, `court-open/*`, `court-pick/*`, `suggest-pick/*` | note counts, no target yet |

### How to record (in `docs/feedback.md`)
1. **Log** one row per finding: date, who (sport + area, no names or initials), type (bug / missing place / wrong data / confusing label / feature idea / pricing), what happened, severity 1-3, source (call / message / analytics). Nothing people would not want public.
2. **Fix wrong or missing data now** through the normal seed workflow (evidence + `make build`); mark the row "fixed" with the PR.
3. **Score the rest with RICE** in one table: Reach (people of N who hit it), Impact (3 big, 2 medium, 1 small, 0.5 minimal), Confidence (100 / 80 / 50 %), Effort (person-days), score = R x I x C / E. Take the top three into "Open, in order" in `docs/status.md`.
4. **Close the loop:** short "you said, we did" message to the testers; fill the placeholders and the scorecard trend.
5. **Decision note** (new ADR if direction changes): stay personal, open source, or test a paid layer.

### Risks
- Low sample: discovery, not proof. People are kind: ask what they did.
- Gaps outside the Bay Area and LA will dominate feedback; record them, then compare with `docs/data_quality.md` before building anything.
- Do not change the look or labels mid-round (visual polish PRs wait until findings are in, or ship before the invite).

## Feedback findings (friends beta)

Plan and method: `docs/feedback.md`. Fill in when the round starts.

Round: start ____, end ____ (postponed 2026-12-04, no date set). GoatCounter own-IP excluded since 2026-11-29 (laptop and phone).
Baseline (STALE: from the 2026-12-03 export; the 2026-12-08 line below is newer but is not a `make quality` run either). Refresh both from `make quality` when a start date is set. The 2026-12-08 sandbox could not run it: no DuckDB/dbt and no raw data, so numbers are read from the committed `app/data/venues.json` (generated 2026-12-08, main at 3fd0deb), with no service-level count.
- 2026-12-08 (export): venues 29,795 (12 regions; CA 10,427, TX 5,558, MX 3,157, AZ 2,239, WA 2,099, UT 1,609, BC 1,372, OR 1,216, NV 565, ID 549, NM 538, HI 466), sports with a venue 47 of 84, named 15,342 (51.5%: any name, including ones inferred from a nearby park or school), real names 7,143 (23.9%: named by a source or person or a business listing; not the same measure as the scorecard's "real name" rule, 28.1% on 2026-11-25), hitting-wall venues 497, link-outs 1,058, upcoming events 82 (178 listed; upcoming = end date today or later), social series 170.
- 2026-12-03 (export, main at 75af885): venues 29,785, sports with a venue 46 of 82, named 15,331 (51.5%), real names 7,131 (23.9%), hitting-wall venues 492, link-outs 1,055, upcoming events 95 (175 listed), social series 165.
- Last full scorecard: `docs/data_quality.md` 2026-11-25, 6 of 8 service levels met (breaches: oldest event check, venues seen in 35 days).

### Log
All feedback (issues, comments, messages, form reports), beta or not, is tracked in `docs/feedback_log.csv` (`make feedback`). The table below is for the beta round only.

| Date | Who (sport, area) | Type | What happened | Sev (1-3) | Source | Status / PR |
|---|---|---|---|---|---|---|

Type: bug / missing place / wrong data / confusing label / feature idea / pricing. Source: call / message / analytics.

### RICE (score = Reach x Impact x Confidence / Effort)
Reach = people hit (of N). Impact: 3 big, 2 medium, 1 small, 0.5 minimal. Confidence: 100 / 80 / 50 %. Effort: person-days.

| Theme | Reach | Impact | Conf. | Effort | Score | Decision |
|---|---|---|---|---|---|---|

Top three go into "Open, in order" in `docs/status.md`.

### Numbers (GoatCounter, directional only)
| Measure | Result | Target |
|---|---|---|
| Invitees opening 2+ times | | most |
| `linkout` / `venue-open` | | 25%+ |
| Suggestions (`suggest-change` + `report-form` + `osm-edit`) | | 3+ |

### Decision
Stay personal / open source / paid layer: ____ (ADR if direction changes).
