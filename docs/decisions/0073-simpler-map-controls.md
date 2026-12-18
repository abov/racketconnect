# 0073. Simpler map controls: search, tabs, Sport and Filters

Date: 2026-12-18. Status: proposed; steps 1 to 3 built on phones (owner 2026-12-18: "propose a plan to simplify the full map", then "Write the ADR first", then "build step 1 for phones only", then "build step 2 for phones only", then "build step 3 for phones only"). Builds on ADR 0045 phase 3 (the "Your picks" results view) and ADR 0058 (start page); step 2 partly supersedes 0045 phase 3. The data, the filters themselves, `#` link keys and the "label inferred data" rules are unchanged.

## Context
On a 390x844 phone the full map (`app/index.html`, no `from=start`) shows about 65 controls before the first result: place search and Near me; four sport-type chips (All, Established, Organized, Casual: our inferred classes); the Play / Events / Experiences tabs; a Day picker; the sport picker; a Filters button (9 groups: who can play and open now, indoor/outdoor, surface, lights, cost, what they offer, listing details, filters on, when); a count line ("56,760 of 56,781 venues · at least 149,600 courts · 1,393 hitting walls"); the map key; then the list.

GoatCounter, 2026-10-20 to 2026-12-18 (directional; much of it the owner's own testing): sport picks about 150, tab switches 84, sport-type chips 35, Filters 17, map key 1. Visitors who answer the start-page questions already get a folded view (0045 phase 3), and since 2026-12-18 so do those who skip them (ADR 0058 note). Two layouts for one map is itself a cost: two sets of wording, two places to fix.

## Decision (proposed)
Above the list, everyone sees three things: the place search (with Near me), the tabs, and one row with **Sport** and **Filters (n)**. Everything else is one tap deeper, nothing is removed. Built in three PRs, each shipped and checked before the next.

1. **Fold the extras (small).**
   - The Day picker moves into the Filters sheet's "When" group. On the Events tab it stays on top: there the day is the main question, and the Watch count applies it.
   - The sport-type chips move inside the sport picker as a "Show only: Established / Organized / Casual" row, still marked inferred.
   - The map key moves into the Filters sheet (and stays reachable from the pin legend).
   - The count line shortens to "56,760 places"; courts and hitting walls move into the key.
2. **One layout for everyone.** Search + Near me, the tabs, then Sport and "Filters (n)". Active picks show as removable chips in the existing "Filters on" row, directly under that row, so the visitor always sees what narrows the list. `from=start` then changes only the wording ("Change my answers" next to the chips), not which controls show.
3. **Retire the "Your picks" box.** Its chips, count and "Show everything" are covered by step 2's chip row and the Filters sheet's Clear; "Change my answers" moves into the chip row when `from=start`. `initWiz`, `renderWiz` and `body.wiz-simple` go.

## Rules for every step
- Shared and saved links (`#sport=`, `#on=`, `#mode=`, `#date=`, `#scope=` ...) open exactly what they open today; a link that sets a folded filter shows it as a chip.
- Inferred-data labels stay where people read them (sport-type wording, "most courts are not tagged" notes in the sheet, "Name guessed" on rows).
- Desktop (over 800 px) may keep more on screen; the phone layout is the target.
- No new GoatCounter event names; existing ones (`mode`, `sport-pick`, `tier`, `filter`, `map-key`, `results-more`) keep counting.

## Measuring
The 2027-01-04 check-in (start-page drop-off) also counts map control taps and link-outs per visit, before and after step 1. Traffic is small: say directional.

## Open questions for the owner
- Step 1: keep the sport-type chips on desktop, or fold them there too?
- Step 2: should the tabs become a compact segmented control or stay as now?

## Note 2026-12-18: step 1 built for phones
Owner ruling 2026-12-18: "build step 1 for phones only"; desktop stays as it was. On phones (max-width 800px, `placeControls()` in `app/index.html`): the sport-type chips sit at the top of the sport picker as "Show only (sport type, inferred)"; the Day picker sits at the top of Filters on Play (Events, Experiences and the start-page simple view keep it on top); a picked day or sport type shows as a removable chip under the sport row and counts in "Filters (n on)"; the map key opens from a "Key" row in Filters (with "Hide key" in the key); the count line shows venues only (the court basis stays in the key). Headless check at 390x844 on `#all`: 18 visible controls on the first screen before, 12 after; desktop unchanged; `#` links open as before. Both open questions above stay open.

## Note 2026-12-18: step 2 built for phones
Owner ruling 2026-12-18: "build step 2 for phones only"; desktop unchanged. On phones, `from=start` no longer folds anything: everyone sees search + Near me, the tabs, then Sport and "Filters (n)", with the "Filters on" chip row right under them. With `from=start` the chip row ends in "Change my answers" ("Narrow it down" when nothing was picked); the "Your picks" box shows only its note on listed-only filters (hours, lights, cost, offers), under the chip row. Its chips, count, "Show everything" and "More options" do not show on phones (sport and place show in their own boxes, the rest as chips; Clear resets). Step 3 (retiring `initWiz`, `renderWiz`, `body.wiz-simple`) is not done. Headless check at 390x844 and 1280x800 (`#all`, `#all&from=start`, a Tennis + Fresno pick, Events): desktop control lists unchanged, `#` links open as before, no page errors.

## Note 2026-12-18: step 3 built for phones
Owner ruling 2026-12-18: "build step 3 for phones only". On phones the "Your picks" box (`#wiz`) no longer shows; its listed-only note (hours, lights, cost, offers) moves under the chip row so the honesty wording stays, and "Change my answers" stays in the chip row (step 2). "Show everything" is covered by the Clear link beside Filters (it runs the same reset); getting the picks back is "Change my answers". Desktop keeps `#wiz`, `initWiz`, `renderWiz` and `body.wiz-simple` as before; that code stays. Headless check at 390x844 and 1280x800 (`#all&from=start`, Tennis + Fresno, Tennis + lit, Events): phone controls as in step 2, desktop unchanged, `#` links unchanged, no page errors.
