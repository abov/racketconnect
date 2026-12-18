# 0072. Localization: when and how the map speaks other languages

Date: 2026-12-18. Status: accepted; groundwork done, pt-BR first pass live 2026-12-18 (machine translated, labelled). Proposed after the owner asked 2026-12-18: "consider when and how we update for the countries' language so this can be used by people from their own country outside of US"). Follows ADR 0071 (Brazil first, English UI for v1) and ADR 0034 (Mexico: Spanish UI is a later ADR). Groundwork step 1 started 2026-12-18 (see Built so far).

## Context
The UI is English only: `app/index.html` (289 KB, strings inline), `app/start.html`, `app/ask.js` (an English question parser, 70 KB), About, privacy and how-it-works pages, `llms.txt`, the issue forms and the sports sheet (names and 63 blurbs). There is no string catalog, `<html lang>` is fixed to `en`, and the page loads a Latin-only font. Venue `rules` text and event titles are kept in the source language (English or local) by rule. GoatCounter has a country split (API `stats/locations`): 2026-09-01 to 2026-12-18 it shows 695 of 707 visits from the US and none from Brazil, India or Mexico, so there is no usage signal yet.

## Built so far
- 2026-12-18: `app/i18n.js` (`I18n.t(key, vars)`, English fallback, `{name}` fill, `?lang=` > saved `cc.lang` in localStorage > browser language, `<html lang>` set once a catalog loads, `Intl` helpers `I18n.n`/`I18n.d`), `app/i18n/en.json` (49 keys), `ci/check_i18n.py` and `ci/test_i18n.js` in CI. Converted: the About card in `index.html` (English text unchanged, proven by the test); elements carry `data-i18n`, English stays in the HTML so there is no fetch for English. Not converted: the rest of the map chrome, `start.html`, privacy and how-it-works pages, `llms.txt`. `ask.js` untouched.
- Distances are still formatted in miles at `index.html` (`distLabel`, the guide's `miLabel`); metric for non-US regions is a later step.
- 2026-12-18 (pt-BR first pass, owner "start the pt-BR translations"): `app/i18n/pt-BR.json` (232 keys, all of `en.json`; machine translated by the session, informal "você", Brazilian sport terms) and `AVAILABLE = ["pt-BR"]`. Converted: the honesty labels (inferred, name confirmed/guessed, confirmation levels, access words, opening-soon legend, address and lighting/indoor "inferred" lines, hitting-wall confidence), `start.html` (goals, sport/place/day screens, notices) and the map chrome a visitor meets first (search, tier and day filters, tabs, sport picker, who chips, legend, popup field labels and report link, empty states, filter button). JS strings use `tr(key, "English default", vars)` (`I18n.t(key, vars, default)`), so English needs no fetch; `ci/test_i18n.js` proves every default and every `data-i18n` text equals `en.json` (242 sites). Switcher: a `#langRow` line (English · Português) under the map search and below the start page; `?lang=` and `localStorage cc.lang` only, no redirect, no cookie. While a non-English language is active the same line says "Tradução automática, pode conter erros." with a "Relatar um problema" link to GitHub issues.
- Not converted yet: the rest of `index.html` (filter panel chips and notes, popup bodies with dynamic sentences such as hours and lessons, events, experiences, players, court-size and coverage dialogs, guide, share, sport blurbs), the privacy and how-it-works pages, `llms.txt`, the suggest-a-change form. `ask.js` untouched (English). Distances are still miles (`start.html` chips, `distLabel`); metric for BR is a separate step. Data (venue `rules`, event titles, place names) stays as written.
- Assumed pt-BR, not pt-PT: any `pt*` browser language gets the pt-BR catalog; a pt-PT file would be separate if demand shows.
- Machine translation stays labelled until a native reviewer has gone through the catalog; reviews arrive as issues or PRs on `app/i18n/pt-BR.json`. `ci/check_i18n.py` only warns on pt-BR gaps (English shows for a missing key) but fails on differing `{placeholders}`.

## Decision (proposed)
**Order: catalog first, then Portuguese, then the rest. Do not translate before there are pins to use.**
1. **Groundwork (English only, no visible change; about 3-4 sessions).** A `t(key, vars)` helper and catalogs in `app/i18n/<lang>.json`, English fallback for any missing key; move UI chrome strings (filters, popups, buttons, About, empty states, the start page) behind it. Numbers, dates, distances and lists go through `Intl` (units stay metric where the country uses it; miles stay for the US). `<html lang>` and `hreflang` follow the chosen language. `ci/check_i18n.py`: an English key missing from the code or unused fails; a missing key in another language only warns. Can run in parallel with Brazil's extract.
2. **Portuguese (pt-BR) UI (about 2-3 sessions), before any Brazil hand-checked metro research.** Research that people in Brazil cannot read is not usable by them. Covers the map, start page, About, privacy page and the suggest-a-change form. Language comes from `?lang=` or the browser language, with a visible switcher; the choice is kept in the browser only (no cookie, no account).
3. **Sports sheet.** Add pt-BR (and es) name and blurb columns to the Google Sheet, synced by `make sync-sports`; sport names already have aliases (`sport_aliases.csv`: "Tenis de mesa", "Frescobol"). A missing translation shows the English blurb.
4. **Ask the data (`ask.js`) stays English-only at first** and says so in the other languages; it is an English pattern parser, so localizing it is its own task (2-4 sessions, or route it through the question rewriter of ADR 0061 if that handles Portuguese: test first).
5. **Spanish (MX) comes almost free** once the catalog exists (about 1-2 sessions); this lifts ADR 0034's "Spanish UI later".
6. **Hindi and other scripts (India) last.** Needs a font subset or system fallback for Devanagari (the loaded font is Latin only), search that works across scripts (`fold` strips accents but does not transliterate), and Hindi aliases in the sports sheet. English is widely used for sports venues in India, so this waits on demand.

## Rules
- Machine translations are labelled as such in the page (a small "machine translated, tell us what's wrong" note linking the suggest-a-change form) until a native speaker has reviewed that language; never shown as reviewed. Reviews arrive as issues or PRs through the existing form.
- Data content is not translated: venue `rules`, event titles, venue and place names stay as written in the source (honesty over polish); the popup shows the source language ("from the venue's page, in Portuguese") when it differs from the UI.
- Inferred labels, confirmation levels and access words ("members only", "inferred") are the highest-priority strings to translate exactly, because they carry the honesty rules.
- English stays the default for any visitor with no clear signal; no automatic redirect.
- Cost: $0 hosting; translations drafted in sessions (no API spend); the catalogs are small (a few hundred UI keys plus 63 blurbs per language).

## When
- **Groundwork** after Brazil's pins are live (the extract is queued), as one task per session (CLAUDE.md).
- **Portuguese UI** next, as part of Brazil's usable launch, ahead of Brazil metro research. The trigger is the owner's goal (usable outside the US), not a traffic threshold; GoatCounter's country split is the check afterwards (an exit test: Brazilian visits and `place-pick` BR picks after launch).
- **Spanish** after Portuguese; **Hindi** when India starts and demand shows.

## Open
- Owner: confirm pt-BR (not pt-PT) and that machine-translated-and-labelled is acceptable until a reviewer exists.
- Whether `ask.js` is worth localizing or the chatbot (ADR 0061/0062) already answers in the visitor's language.
- Font and `lang` handling for Devanagari (India).
