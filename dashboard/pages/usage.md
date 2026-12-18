---
title: RacketConnect usage dashboard
---

```sql build
select env, built_at, "commit", strftime(cast(usage_through as date), '%Y-%m-%d') as usage_through from courtconnect.build_info
```

```sql totals
select
  (select coalesce(sum(page_views), 0) from courtconnect.views) as page_views,
  (select count(*) from courtconnect.views) as days,
  coalesce(sum(count) filter (where event = 'venue-open'), 0) as venue_opens,
  coalesce(sum(count) filter (where event = 'linkout'), 0) as linkouts,
  coalesce(sum(count) filter (where event = 'linkout'), 0) * 1.0
    / nullif(sum(count) filter (where event = 'venue-open'), 0) as linkout_rate,
  coalesce(sum(count) filter (where event = 'sport-pick'), 0) as sport_picks
from courtconnect.events
```

```sql weekly
select date_trunc('week', cast(day as date)) as week, sum(page_views) as page_views
from courtconnect.views group by 1
```

```sql weekly_events
select date_trunc('week', cast(day as date)) as week,
  sum(count) filter (where event = 'venue-open') as venue_opens,
  sum(count) filter (where event = 'linkout') as linkouts,
  sum(count) filter (where event = 'sport-pick') as sport_picks
from courtconnect.events group by 1 order by 1
```

```sql funnel
select step, n from (
  select '1. Picked a sport' as step, sum(count) as n from courtconnect.events where event = 'sport-pick'
  union all select '2. Opened a venue', sum(count) from courtconnect.events where event = 'venue-open'
  union all select '3. Clicked out to the venue or provider', sum(count) from courtconnect.events where event = 'linkout'
) order by step
```

```sql start_totals
select
  coalesce(sum(count) filter (where event = 'start-open'), 0) as started,
  coalesce(sum(count) filter (where event = 'start-open' and detail = 'first-visit'), 0) as first_visits,
  coalesce(sum(count) filter (where event = 'start-open' and detail = 'change'), 0) as changes,
  coalesce(sum(count) filter (where event = 'start-finish'), 0) as finished,
  coalesce(sum(count) filter (where event = 'start-skip'), 0) as skipped,
  sum(count) filter (where event = 'start-finish') * 1.0 / nullif(sum(count) filter (where event = 'start-open'), 0) as completion_rate
from courtconnect.events
```

```sql start_steps
with reached as (
  select 'step-1' as step, sum(count) as n from courtconnect.events where event = 'start-open'
  union all select detail, sum(count) from courtconnect.events where event = 'start-step' group by 1
), ended as (
  select detail as step, sum(count) filter (where event = 'start-finish') as finished, sum(count) filter (where event = 'start-skip') as skipped
  from courtconnect.events where event in ('start-finish', 'start-skip') group by 1
)
select replace(r.step, 'step-', 'Step ') as step, r.n as reached, coalesce(e.finished, 0) as finished, coalesce(e.skipped, 0) as skipped,
  greatest(r.n - coalesce(e.finished, 0) - coalesce(e.skipped, 0) - coalesce(lead(r.n) over (order by r.step), 0), 0) as left_or_closed
from reached r left join ended e using (step) where r.n is not null order by r.step
```

```sql start_picks
select case event when 'start-intent' then 'First question' when 'start-typed' then 'Typed question went to' when 'start-activity' then 'Activity (before ADR 0046)' when 'start-finish-via' then 'Button' else 'Sport' end as answer, detail as pick, sum(count) as times
from courtconnect.events where event in ('start-intent', 'start-typed', 'start-activity', 'start-finish-via', 'start-sport') group by 1, 2 order by 1, 3 desc, 2
```

```sql linkout_domain
select detail as provider, sum(count) as clicks
from courtconnect.events where event = 'linkout-domain' group by 1 order by 2 desc, 1 limit 10
```

```sql linkout_kind
select case when detail = 'trip-page' then 'experience-page' else detail end as kind, sum(count) as clicks   -- 'trip-page' = experience-page before the 2026-12-18 rename
from courtconnect.events where event = 'linkout-kind' group by 1 order by 2 desc, 1
```

```sql linkout_sport
select detail as sport, sum(count) as clicks
from courtconnect.events where event = 'linkout-sport' group by 1 order by 2 desc, 1 limit 10
```

```sql picks
select detail as sport, sum(count) as picks
from courtconnect.events where event = 'sport-pick' group by 1 order by 2 desc, 1 limit 12
```

```sql modes
select case when detail = 'trips' then 'experiences' else detail end as mode, sum(count) as switches
from courtconnect.events where event = 'mode' group by 1 order by 2 desc
```

```sql filters
select detail as filter, sum(count) as times_on
from courtconnect.events where event = 'filter' group by 1 order by 2 desc, 1
```

```sql empty
select event as kind, detail as sport, sum(count) as times
from courtconnect.events where event in ('empty-play', 'empty-watch') group by 1, 2 order by 3 desc, 2
```

```sql misses
select case when detail = 'place-no-trips' then 'place-no-experiences' else detail end as reason, sum(count) as times
from courtconnect.events where event = 'search-miss' group by 1 order by 2 desc
```

```sql wanted_not_found
select * from ${empty} order by times desc limit 10
```

```sql where_cities
select detail as city, sum(count) as opens
from courtconnect.events where event = 'demand-where' group by 1 order by 2 desc, 1 limit 10
```

```sql most_viewed_city
select detail as city, sum(count) as opens, sum(count) >= 20 as popular
from courtconnect.events
where event = 'demand-where' and cast(day as date) > (select max(cast(day as date)) from courtconnect.events) - interval 30 day
group by 1 order by 2 desc, 1 limit 15
```

```sql most_viewed_sport
select detail as sport_city, sum(count) as opens, sum(count) >= 20 as popular
from courtconnect.events
where event = 'demand-sport-where' and cast(day as date) > (select max(cast(day as date)) from courtconnect.events) - interval 30 day
group by 1 order by 2 desc, 1 limit 15
```

```sql when_parts
select
  split_part(detail, '-', 1) as weekday,
  case split_part(detail, '-', 2) when 'am' then 'Morning' when 'pm' then 'Afternoon' when 'eve' then 'Evening' else 'Other' end as part,
  sum(count) as looks
from courtconnect.events where event = 'demand-when' group by 1, 2
```

```sql when_weekday
select weekday, sum(looks) as looks from ${when_parts}
group by 1
order by case weekday when 'mon' then 1 when 'tue' then 2 when 'wed' then 3 when 'thu' then 4 when 'fri' then 5 when 'sat' then 6 else 7 end
```

```sql refs
select replace(detail, 'ref ', '') as source, sum(count) as visits
from courtconnect.events where event = 'ref' group by 1 order by 2 desc, 1 limit 10
```

```sql features
select event as feature, sum(count) as uses, strftime(max(cast(day as date)), '%Y-%m-%d') as last_used
from courtconnect.events
where event in ('mode', 'filter', 'focus-on', 'welcome-back', 'this-week-open', 'map-key', 'sheet-up', 'share',
  'shortlist-add', 'shortlist-open', 'shortlist-copy', 'players-open', 'court-open', 'suggest-change', 'suggest-shown',
  'suggest-pick', 'osm-edit', 'report-form', 'tier', 'ask-open', 'ask-kind', 'ask-map', 'results-show-all', 'results-more')
group by 1 order by 2 desc, 1
```

> **{build[0].env} build** · built {build[0].built_at} · commit {build[0].commit} · usage counts through {build[0].usage_through}

{#if build[0].env === 'production'}

This is the **production** page: it is rebuilt from the repository on every push to main and once a day, and pulls fresh GoatCounter counts when the token is set.

{:else if build[0].env === 'testing'}

This is a **testing** build from a branch, not main: numbers can be ahead of or behind production.

{:else}

This is a **local** build from your working copy. Production is at <https://abov.github.io/racketconnect/dashboard/usage>.

{/if}

[Map](https://abov.github.io/racketconnect/) · [Data quality](https://abov.github.io/racketconnect/dashboard/quality) · [All dashboards](https://abov.github.io/racketconnect/dashboard/) · **Usage** · [Operations](https://abov.github.io/racketconnect/dashboard/ops) · [Hub](https://abov.github.io/racketconnect/hub.html) · [Source](https://github.com/abov/racketconnect)

What visitors do on the map, from anonymous GoatCounter counts (ADR 0013). No cookies, no visitor ids, no search text; every detail is a fixed list (sport, provider, city). Traffic is small and ad blockers hide some visits, so read the shapes and the order, not the exact numbers. Your own visits count unless you excluded your browser.

## Does the map deliver?

<BigValue data={totals} value=page_views title="Page views" fmt=num0 />
<BigValue data={totals} value=sport_picks title="Sport picks" fmt=num0 />
<BigValue data={totals} value=venue_opens title="Venues opened" fmt=num0 />
<BigValue data={totals} value=linkouts title="Link-outs" fmt=num0 />
<BigValue data={totals} value=linkout_rate title="Link-out rate (target 25%)" fmt=pct0 />

Over {totals[0].days} days with any traffic. The link-out rate is link-outs divided by venues opened: of the visitors who looked at a venue, how many went on to its website, tickets or booking page. RacketConnect links out and takes no bookings, so this is the north-star number.

<FunnelChart data={funnel} nameCol=step valueCol=n />

## Trend, by week

<LineChart data={weekly_events} x=week y={["sport_picks","venue_opens","linkouts"]} title="Picks, venue opens and link-outs per week" />

<LineChart data={weekly} x=week y=page_views title="Page views per week" />

## "Find my court" questions

The question flow before the map (`start.html`, ADR 0045, 0058): first visits land there, and anyone can open it. Started counts each time the questions open (first visits are the ones the map sent there; "Change my answers" on the results counts as a start too); finished means the "Show ..." button, skipped means "Just show me the map" ("Skip, show me everything" before 2026-12-16) or the logo. Answers typed (place, distance, location, the words of a typed question) are never counted; only the last choice (`start-intent`: a scope id such as `set.book`, `set.players`, `spectate`, `join` (new 2026-12-16, ADR 0058) or `practice.wall`, plus `all-sports` and `closest-venue` from the sports list; `near-me` only 2026-12-12 to 2026-12-16; ADR 0046 card names before 2026-12-12, `start-activity` before 2026-12-10), where a typed question went (scopes, chatbot or none), sports and the button (`start-finish-via`: `show-on-map` since 2026-12-12; also `closest-venue` and `learn-more` from the all-sports list).

{#if start_totals[0].started > 0}

<BigValue data={start_totals} value=started title="Started" fmt=num0 />
<BigValue data={start_totals} value=first_visits title="Of those, first visits" fmt=num0 />
<BigValue data={start_totals} value=changes title="Of those, Change my answers" fmt=num0 />
<BigValue data={start_totals} value=finished title="Finished" fmt=num0 />
<BigValue data={start_totals} value=skipped title="Skipped" fmt=num0 />
<BigValue data={start_totals} value=completion_rate title="Completion rate" fmt=pct0 />

Drop-off by step: how many reached each step, finished or skipped there, and left another way (closed the tab, went back). Since 2026-12-16 (ADR 0058) step 1 is the four goals and step 2 is the chosen goal's one screen; step 3 rows are from the earlier flows (ADR 0046, 0051). "Previous" can make a step's split approximate.

<DataTable data={start_steps}>
  <Column id=step />
  <Column id=reached fmt=num0 />
  <Column id=finished fmt=num0 />
  <Column id=skipped fmt=num0 />
  <Column id=left_or_closed title="Left or closed" fmt=num0 />
</DataTable>

<DataTable data={start_picks} rows=20>
  <Column id=answer />
  <Column id=pick title="Picked (at finish)" />
  <Column id=times fmt=num0 />
</DataTable>

{:else}

No question-flow visits counted yet (events start with ADR 0045 phase 4, 2026-12-08).

{/if}

## Who gets the clicks

Which providers and kinds of link visitors followed. Providers that get clicks are the ones whose pages are worth verifying first. (Map credits and the source link also count as link-outs.)

{#if linkout_domain.length > 0}

<BarChart data={linkout_domain} x=provider y=clicks title="Link-outs by site" swapXY=true />

<BarChart data={linkout_kind} x=kind y=clicks title="Link-outs by kind" />

<DataTable data={linkout_sport} rows=10>
  <Column id=sport title="Sport filter on at the click" />
  <Column id=clicks fmt=num0 />
</DataTable>

{:else}

No provider-level link-outs counted yet.

{/if}

## What people want

<BarChart data={picks} x=sport y=picks title="Most picked sports" swapXY=true />

<BarChart data={modes} x=mode y=switches title="Play, Watch or Experiences" />

{#if filters.length > 0}

<DataTable data={filters} rows=10>
  <Column id=filter title="Filter turned on" />
  <Column id=times_on fmt=num0 />
</DataTable>

{/if}

## Where people find nothing

Sports and searches that left the map empty are the next facility scans and data fixes. Cross-check a sport that shows up here against its status in the [data quality coverage table](https://abov.github.io/racketconnect/dashboard/quality#where-the-data-is-thin).

{#if wanted_not_found.length > 0}

<DataTable data={wanted_not_found} rows=10>
  <Column id=sport title="Sport (or 'any sport')" />
  <Column id=kind title="Play or Watch" />
  <Column id=times fmt=num0 />
</DataTable>

{/if}

{#if misses.length > 0}

<BarChart data={misses} x=reason y=times title="Searches that found nothing, by reason" />

`no-match` is a typed search that matched no place or venue, `zip-outside` is a ZIP code outside the covered regions, and `place-no-venues` / `place-no-events` / `place-no-experiences` (`place-no-trips` before 2026-12-18) is a known place with nothing to show for the current mode.

{/if}

## Where and when

Which venue cities visitors opened, and the visitor's weekday and part of day. This is interest, not play: a venue opened on Tuesday morning does not mean anyone plays then ([court usage plan](https://github.com/abov/racketconnect/blob/main/docs/court_usage_plan.md)).

<DataTable data={where_cities} rows=10>
  <Column id=city title="Venue city" />
  <Column id=opens fmt=num0 />
</DataTable>

<BarChart data={when_weekday} x=weekday y=looks title="Venue looks by weekday" sort=false />

<BarChart data={when_parts} x=weekday y=looks series=part type=stacked title="By part of day" sort=false />

## Most viewed (last 30 days)

Venue cities, and sport-in-city pairs, whose venues visitors opened most in the 30 days to the latest counted day (ADR 0048). These are **views, not play and not "busy"**: aggregate GoatCounter counts only, nothing about individual visitors, and ad blockers hide some visits. "Popular" is yes only at 20 or more opens in the window, the threshold the map uses for its "Popular on RacketConnect" tag (`ingestion/popular_views.py`); below it a few clicks must not make a place look busy.

{#if most_viewed_city.length > 0}

<DataTable data={most_viewed_city} rows=15>
  <Column id=city title="Venue city" />
  <Column id=opens title="Opens, 30 days" fmt=num0 />
  <Column id=popular title="Popular (20+)" />
</DataTable>

<DataTable data={most_viewed_sport} rows=15>
  <Column id=sport_city title="Sport (filter on) and city" />
  <Column id=opens title="Opens, 30 days" fmt=num0 />
  <Column id=popular title="Popular (20+)" />
</DataTable>

{:else}

No venue opens counted in the last 30 days.

{/if}

## Who sends visitors

Shared links carry `?ref=<source>`, so a post or a message can be tied to the visits it brought.

{#if refs.length > 0}

<DataTable data={refs} rows=10>
  <Column id=source />
  <Column id=visits fmt=num0 />
</DataTable>

{:else}

No tagged visits yet.

{/if}

## Which features are used

A feature at zero after a few weeks of traffic is a candidate to simplify or move.

<DataTable data={features} rows=25>
  <Column id=feature />
  <Column id=uses fmt=num0 />
  <Column id=last_used title="Last used" />
</DataTable>

## About these numbers

- Source: GoatCounter site `courts`, rolled up by `ingestion/usage_daily.py` into `docs/usage_daily.csv` and `docs/usage_events.csv` (counts and dates only). The weekly `usage-refresh` workflow opens a PR with the new counts; the daily Pages build also pulls live views when the token is set.
- Definitions of every event: [`docs/goat_analysis.md`](https://github.com/abov/racketconnect/blob/main/docs/goat_analysis.md). Ask-box questions are on the [data quality page](https://abov.github.io/racketconnect/dashboard/quality#are-people-finding-what-they-ask-for).
- Raw counts, referrers and browsers live in [GoatCounter](https://courts.goatcounter.com/) (owner login).
