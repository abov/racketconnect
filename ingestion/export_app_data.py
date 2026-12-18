"""Export the venue finder to a compact JSON file for the static map app (app/data/venues.json).

    python ingestion/export_app_data.py            (or: make app-data)
    python ingestion/export_app_data.py --allow-drop   write even if a region lost >20% of its venues vs the committed file

Deliberately NOT exported: phone numbers (some belong to individual instructors), Google IDs, and raw record ids.
Websites are exported only when `website_usable` is set, so dead links never reach the page.

File shape (kept small on purpose; ~2 MB for ~10,000 venues):
  meta    : counts, generation date, attribution
  sports  : [{n: name, v: venues, s: status, r: recommended next source, d blurb, f facts {p players, c court, g gear, o governing body, y year, ou official site},
              u links {l learn more, r rules, c court size, g gear} (https only),
              ws 1 = a hitting-wall sport (its venues are hitting walls and court venues with walls on site; 2 = only walls mapped public count, ADR 0032), cd standard court [length, width] ft, nh net height(s) in inches, nn 1 = the sheet lists no net for the sport (wall and solo sports), su surfaces c concrete/g grass/s sand, sx the one special surface a sport needs when it lists none of those (t turf, a aluminum, k tabletop, q curved table, i indoor-only), in 1 = played indoors (all from the sheet's standard court, never measured at a venue; the "Find by court" dialog matches on them),
              t INFERRED competitive tier 1 established (world-federation sport) / 2 organized (competing, named governing body) / 3 casual; from the sheet only, never a venue claim}], ordered by venues found
  venues  : [{i, n, q, s, y, x, c, r, a, w, o, f, p:[[sportIndex, courts, flagMask], ...], ac, ru, xu}]   (court venues and hitting-wall venues, ADR 0032)
     kd 'w' = a hitting-wall venue (absent = a court venue): a wall that stands at no listed court venue; hw has its details (below); its p lists the sports the wall type suits
        (INFERRED from the type, never confirmed play) with courts = walls
     hw {t [wall types], sp [sports tagged in OpenStreetMap], nv near venue, su surface, l lit 1/0 (absent = unknown), f free 1/0 (absent = unknown), ac access, cf confirmation
        tagged/inferred/reported/official, d reported on, ev evidence, pr location precision, wn walls at this pin (absent = 1)}   (only with kd)
     a street address; ai 1 + ad metres = nearest address point (inferred); ap 1 = address of the enclosing park/school/club (inferred); ns = nearest road name when no address (shown "Near <street>", inferred)
     r region, a state code from regions.json (CA/NV today; ADR 0014, 0028); ac link-outs [type,title,url,provider,start,end,price]; ru notes (hand-curated); xu 1 = public access not confirmed; cf v/o/r confirmation; cd date; cn number of different people who confirmed it; up 'Opening soon' = confirmed but not open yet, or 'Reported: opening soon' with ul 1 = only a directory said so (ud = date checked)
     oh posted hours text; hv [source URL, verified on] = the text and the hs table come from a venue's own page (seeds/venue_hours.csv, wins over OSM), absent = OSM opening_hours (third party, unchecked)
     dw weekday bitmask of the days the venue is open, bit 0 = Monday (as the series dw), only when days are known and there is no hs (a venue with hs has its days in the table); no times (ADR 0053).
        With hv = a venue's own page (seeds/venue_days.csv, no oh); without hv = read from the OSM `oh` text whose times do not parse (third party, unchecked)
     op open play / drop-in windows stated on an official page: [[sport index, index into `hours` (venue-local weekly table), access p public / m members / n not stated, note, source name, source URL, verified on]] (seeds/open_play_schedule.csv; app/open-play.js)
     wl hitting walls on site (int_wall_venue_link): [[wall types joined by ';', walls at this venue, confirmation tagged/inferred/reported/official, access label or ''], ...], only on court venues
        with a wall pin at them; the wall sports they suit join p (flag 128), the walls themselves are not courts (tagged = from OpenStreetMap tags, not checked)
  events  : [{n name, sp sport, l level, f watch format, v venue, c city, y, x, pr location precision, s start, e end, d date status,
              t ticket info, u info link, k tickets link, vo verified on, z IANA zone of the pin (inferred from its region; for the Today filter)}]   (events to WATCH; every one links out to the organizer)
  social  : [{n series name, sp sport, k kind, o organizer, v venue, c city, y, x, pr location precision, sc schedule (organizer's wording), ll last listed date, sl skill level,
              au audience women/men/mixed, ag age focus, ct courts at the venue, pi price info, sk how it was found, u info link, g signup link, vo verified on}]   (recurring social get-togethers;
              every one links out to the organizer; au/ag are only what the organizer states, absent = not stated;
              dw weekday bitmask read from the schedule wording (bit 0 = Monday), absent = no readable day (ingestion/schedule_days.py, ADR 0043); z IANA zone as for events;
              hs index into `hours` (the zone and per-day time ranges read from the wording), only when every named day states a clear start-end time; absent = "time not listed")
  platforms : [{n name, sp [sport indexes], d what it does, p price note, u https link, vo verified on}]   (player-matching apps, link-outs only)
  gear      : [{n shop, sp [sport indexes], k buy/rent/both, c city, y, x, u https link, d note, vo verified on}]   (hand-confirmed shops for the "Get started" guide; link-outs only)
     q name quality: c confirmed (court/operator name or hand-curated), p business listing, i inferred from nearby park/school, u unnamed
                (q i names shared in a city carry a computed "(north courts, 6 courts)" suffix: position + court count, not a source)
     s source: o OpenStreetMap, p places, b both, m hand-curated
     f venue bits: 1 lit (tagged lit=yes), 2 public, 4 free (fee=no tag or a venue_fee page), 32 paid (fee=yes tag or a venue_fee page; 4 and 32 can both be set; neither = fee unknown, fs = [source, date] when a page states it), 8 members-only (marked private/members, not marked public), 16 tagged unlit (a court is tagged lit=no and none is lit), 64 lit INFERRED (a court is indoor, stated or inferred, and no lit tag says otherwise; none of 1, 16, 64 = lights unknown)      p[i][2] sport bits: 1 indoor, 2 outdoor (tagged or likely), 4 sand, 8 clay, 16 grass, 32 hard, 64 turf, 256 outdoor confirmed (tag or hand entry; 2 without 256 = inferred), 512 indoor INFERRED (no stated setting; untagged pitch inside a mapped building, indoor-only sport per the sheet or 'indoor' in the venue name; never with 1), 4096 = that inference is 'inside a mapped building' (always with 512), 2048 covered (roofed, open sides; always with 2 and 256: still outdoor), 8192 setting agreed by players' reports (venue_setting_reports; with 1 or 256, never over a tag or a page; the venue's sr = month of the newest report), 16384 surface INFERRED (no tag, hand entry or venue_surface row states one: the surface bits set here are a guess; reason: turf for Padel, sand for sand-only sports, otherwise hard for an outdoor concrete-only sport or park tennis), 32768 = that hard guess is from shared basketball markings (always with 16384),
        128 = only hitting walls support this sport here (inferred from the wall type, courts = walls); no surface bits then
  meta.venues counts every venue in `venues`; meta.hitting_walls the hitting-wall ones (kd 'w'); meta.walls the individual walls; meta.walls_unchecked the mapped handball/wall courts of unchecked type (left out)
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent))
from opening_hours import parse as parse_hours, zone_for, parse_days, days_from_osm, days_mask
from open_play import week_table
from overpass import region_at
from schedule_days import weekday_mask, weekly_slots
from dbfile import db_path

OUT = Path("app/data/venues.json")
HOLDBACK = Path(__file__).resolve().parent / "link_holdback.txt"   # domains whose website link is not published yet (batched by ci/check_new_links.py's 50-domain limit)
QUALITY = {"court_name": "c", "operator": "c", "manual": "c", "places_directory": "p", "enclosing_feature": "i", "unnamed": "u"}
SOURCE = {"osm": "o", "osm+places": "b", "places_only": "p", "manual": "m"}
OFFER_CODES = {"open_play": "O", "clinics": "C", "private_lessons": "L", "group_classes": "G", "drop_in": "D", "tournaments": "T",
               "leagues": "E", "social_events": "S"}
# venue_actions.action_type -> offering code (club_page is a plain link, not an offering)
ACTION_OFFER = {"open_play": "O", "clinic": "C", "private_lesson": "L", "group_class": "G", "drop_in": "D", "tournament": "T",
                "league": "E", "social_event": "S"}


def https_only(url: str) -> str:
    url = (url or "").strip()
    if url and not url.startswith("https://"):
        raise SystemExit(f"Sport link must be https: {url!r} (fix it in the Google Sheet, then make sync-sports)")
    return url


def add_sport_details(con, sports: list, sport_index: dict) -> None:
    """Mini description for the sport card: blurb + facts + rules/court/gear links, all from the Google Sheet via the all_racquet seed.
    The link/blurb columns may not exist yet (sheet not extended): then only the facts are exported."""
    have = {r[0] for r in con.execute("select column_name from information_schema.columns where table_schema = 'raw' and table_name = 'all_racquet'").fetchall()}
    col = lambda c: f"trim(cast({c} as varchar))" if c in have else "''"   # cast: an all-blank sheet column loads as INTEGER
    for row in con.execute(f"""select trim(sport), {col('players')}, {col('court_dim')}, {col('base_gear')}, {col('org')}, {col('year_origin')},
                               {col('url')}, {col('blurb')}, {col('learn_url')}, {col('rules_url')}, {col('court_url')}, {col('gear_url')}
                        from raw.all_racquet""").fetchall():
        name, players, court, gear, org, year, official, blurb, learn, rules, court_url, gear_url = (v or "" for v in row)
        if name not in sport_index:
            continue
        if len(blurb) > 200:
            raise SystemExit(f"Blurb for {name} is {len(blurb)} characters (max 200): shorten it in the Google Sheet")
        facts = {k: v for k, v in (("p", players), ("c", court), ("g", gear), ("o", org), ("y", year), ("ou", https_only(official))) if v}
        links = {k: https_only(v) for k, v in (("l", learn), ("r", rules), ("c", court_url), ("g", gear_url)) if v}
        entry = sports[sport_index[name]]
        if blurb:
            entry["d"] = blurb
        if facts:
            entry["f"] = facts
        if links:
            entry["u"] = links


NL = chr(10)


def dump_lines(doc):
    """Compact JSON with one record per line (still plain valid JSON). A minified single line made every pair of PRs that
    touched this file conflict; with one venue per line git merges edits to different venues by itself. Line 1 is the
    meta object (ingestion/merge_venues.py merges that line by arithmetic). Keep this layout in sync with that script."""
    def j(x):
        return json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    parts = ['{"meta":' + j(doc["meta"])]
    for key, rows in doc.items():
        if key == "meta":
            continue
        body = ("," + NL).join(j(r) for r in rows)
        parts.append('"' + key + '":[' + (NL + body + NL if rows else "") + "]")
    return ("," + NL).join(parts) + "}" + NL


def committed_region_counts() -> dict:
    """Venues per region in the committed venues.json (git HEAD; the file on disk if git has none)."""
    try:
        text = subprocess.run(["git", "show", "HEAD:" + OUT.as_posix()], capture_output=True, text=True, encoding="utf-8",
                              check=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        text = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    counts: dict = defaultdict(int)
    for v in (json.loads(text).get("venues", []) if text else []):
        counts[v.get("r")] += 1
    return counts


def check_region_drop(out_venues: list, allow: bool) -> None:
    """Stop before writing when a region loses >20% of its venues (100+ before) versus the committed file.

    A cloud checkout missing a raw file (osm_courts_bc.csv, 2026-12-01: BC 1,272 -> 334) otherwise exports silently.
    """
    old, new = committed_region_counts(), defaultdict(int)
    for v in out_venues:
        new[v["r"]] += 1
    drops = [f"{r} {old[r]:,} -> {new[r]:,}" for r in sorted(old, key=str) if old[r] >= 100 and new[r] < 0.8 * old[r]]
    if drops and not allow:
        sys.exit("venues.json NOT written: venues dropped sharply by region versus the committed file: " + "; ".join(drops)
                 + ". A raw file is probably missing (compare data/raw with the raw-data release; refresh it with add-region-raw.yml). "
                 "Pass --allow-drop if the drop is real.")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    allow_drop = "--allow-drop" in sys.argv[1:]
    con = duckdb.connect(str(db_path()), read_only=True)

    gaps = con.execute("""
        select g.sport_name, g.coverage_status, g.venues_found, g.recommended_next_source
        from marts.mart_sport_gaps g order by g.venues_found desc, g.sport_name""").fetchall()
    sport_index = {r[0]: i for i, r in enumerate(gaps)}
    sports = [{"n": r[0], "v": int(r[2]), "s": r[1], "r": r[3]} for r in gaps]
    add_sport_details(con, sports, sport_index)
    tier_no = {"established": 1, "organized": 2, "casual": 3}
    special = {"turf": "t", "aluminum": "a", "tabletop": "k", "curved_table": "q", "indoor": "i"}
    for name, tier, length, width, net_type, net, net2, conc, grass, sand, indoors, spec in con.execute(
            "select sport_name, competitive_tier, court_length_ft, court_width_ft, net_type, net_height_in, net_height_alt_in, plays_on_concrete, plays_on_grass, plays_on_sand, plays_indoors, special_surface from core.dim_sport").fetchall():
        if name in sport_index:
            e = sports[sport_index[name]]
            e["t"] = tier_no[tier]
            if length and width:   # standard court from the sheet (feet), never measured at a venue
                e["cd"] = [length, width]
            if net:
                e["nh"] = [round(h, 1) for h in (net, net2) if h]
            if not net_type:   # the sheet lists no net for it (wall and solo sports); a sport with a net but no height just has no nh
                e["nn"] = 1
            su = "".join(c for c, on in (("c", conc), ("g", grass), ("s", sand)) if on)
            if su:
                e["su"] = su
            if spec:
                e["sx"] = special[spec]
            if indoors:
                e["in"] = 1
    # hitting-wall sports (seed wall_type_sports.csv, ADR 0032): ws 1 = any wall of a suited type counts, 2 = only walls mapped public (Knuckle Racket)
    for name, public_only in con.execute("select sport, min(case when lower(trim(coalesce(public_only, ''))) = 'yes' then 1 else 0 end) from raw.wall_type_sports group by sport").fetchall():
        if name in sport_index:
            sports[sport_index[name]]["ws"] = 2 if public_only else 1
    # sports that need no fixed court (any beach): w = where, wn = note; the map lists them without pinpointing a place
    for name, where, note in con.execute("select trim(sport), trim(where_played), trim(note) from raw.sport_play_anywhere").fetchall():
        if name in sport_index:
            sports[sport_index[name]].update({"w": where, "wn": note})

    # sports played on another sport's courts: b = indexes of the court sports they share (the panel groups them, not counts them again)
    # st = same equipment, equally valid (Teqis on a Teqpong table): the popup lists it next to the base sport, not as an optional note
    for name, base, same in con.execute("select trim(also_sport), trim(sport), lower(trim(coalesce(same_table, ''))) from raw.sport_also_played").fetchall():
        if name in sport_index and base in sport_index:
            sports[sport_index[name]].setdefault("b", []).append(sport_index[base])
            if same == "yes":
                sports[sport_index[name]]["st"] = 1

    # curated "if you like X, try Y" pairs (seed sport_related.csv): rl = [[index of suggested sport, reason, tie, effort]], inferred, not measured
    for name, sug, why, tie, eff in con.execute("select trim(sport), trim(suggest), trim(reason), trim(tie), trim(effort) from raw.sport_related").fetchall():
        if name in sport_index and sug in sport_index and name != sug:
            sports[sport_index[name]].setdefault("rl", []).append([sport_index[sug], why, tie, eff])

    rows = con.execute("""
        select venue_id, venue_name, name_source, venue_source, venue_kind, in_courts, sport_name, courts_for_sport, lat, lon, city, region, address_line,
               website_usable, offerings, address_source, address_distance_m, has_indoor, has_outdoor, has_outdoor_tagged, has_covered, indoor_inferred, indoor_inferred_reason, has_sand_beach, has_clay, has_grass, has_hard, has_turf,
               surface_inferred_reason, has_lit_courts, has_unlit_courts, is_confirmed_public, has_free_courts, is_members_only, also_listed_as, near_street, is_home_like, setting_report_on, opening_hours,
               has_paid_courts, fee_basis, fee_source, fee_verified_on, hours_basis, hours_source, hours_verified_on, days_text, days_source, days_verified_on
        from marts.mart_venue_finder
        order by venue_id, sport_name""").fetchall()   # fixed order: the `hours` table (and every hs index) is filled in this order

    # Hitting-wall venues (ADR 0032): one row per wall pin that stands at no listed court venue. Unknown lit / free flags are left out of hw, never exported as 0.
    wall_info: dict[str, dict] = {}
    for (vid, near, surf, lit, free, access, conf, rep, evid, prec, wtype, suited, count) in con.execute("""
            select md5('wall:' || wall_key), near_venue_name, surface, is_lit, free_to_use, access, confirmation, reported_on, evidence, location_precision,
                   wall_type, sports_suited, wall_count
            from marts.mart_wall_pins""").fetchall():
        w = {"t": [x.strip() for x in wtype.split(";") if x.strip()], "sp": [x.strip() for x in (suited or "").split(";") if x.strip()], "cf": conf, "d": str(rep), "ev": evid or "",
             "pr": prec or ""}
        if near: w["nv"] = near
        if surf: w["su"] = surf
        if lit is not None: w["l"] = 1 if lit else 0
        if free is not None: w["f"] = 1 if free else 0
        if access: w["ac"] = access
        if count > 1: w["wn"] = int(count)
        wall_info[vid] = w

    # Things to do at a venue: link-outs to the provider's own page (RacketConnect books nothing). Current ones only.
    actions: dict[str, list] = defaultdict(list)
    for vid, atype, title, provider, url, price, start, end in con.execute("""
            select venue_id, action_type, title, provider, url, price_info, start_date, end_date
            from marts.mart_venue_actions where is_current order by action_type, title""").fetchall():
        actions[vid].append([atype, title, url, provider, str(start) if start else "", str(end) if end else "", price or ""])
    ORDER = ["open_play", "drop_in", "group_class", "clinic", "private_lesson", "court_booking", "league", "tournament", "social_event", "club_page", "social"]
    for lst in actions.values():                       # show ways to PLAY first, then dated events soonest first, then the general club page
        lst.sort(key=lambda x: (ORDER.index(x[0]) if x[0] in ORDER else 99, x[4] or "9999", x[1]))

    # Notes from the hand-curated paddle tennis map: court rules, and whether public access is confirmed (merged venues included).
    manual = {}
    for vid, rules, unconfirmed, rank, cdate in con.execute("""
            select mm.effective_venue_id, min(case when lower(m.rules_note) <> 'unknown' then m.rules_note end),
                   max(case when m.access_type = 'unknown' then 1 else 0 end),
                   min(case m.confirmation_level when 'visited' then 1 when 'official' then 2 else 3 end),
                   max(m.confirmed_on)
            from staging.stg_manual_venues m join intermediate.int_manual_venue_match mm on mm.venue_key = m.venue_key
            group by 1""").fetchall():
        manual[vid] = {"r": rules or "", "u": int(unconfirmed), "cf": {1: "v", 2: "o", 3: "r"}[rank], "cd": str(cdate) if cdate else ""}

    # Venues confirmed but not open yet (venue_opening_status.csv): shown with a hollow pin and an "Opening soon" badge. Merged venues included.
    opening = {vid: (status, ev, str(vo)) for vid, status, ev, vo in con.execute("""
            select mm.effective_venue_id, s.opening_status, s.evidence, s.verified_on
            from raw.venue_opening_status s join intermediate.int_manual_venue_match mm on mm.venue_key = trim(s.venue_key)""").fetchall()}

    # How many different people confirmed (visited / official) and how many only reported (word of mouth) each hand-added venue
    # (venue_confirmations.csv; handles only, never shown). Someone who also confirmed is not counted again as a reporter.
    confirmers: dict[str, int] = {}
    reporters: dict[str, int] = {}
    for vid, nconf, nrep in con.execute("""
            with people as (
                select mm.effective_venue_id as vid, c.confirmed_by, max(case when c.method <> 'reported' then 1 else 0 end) as confirmed
                from staging.stg_venue_confirmations c join intermediate.int_manual_venue_match mm on mm.venue_key = c.venue_key
                group by 1, 2)
            select vid, sum(confirmed), sum(1 - confirmed) from people group by 1""").fetchall():
        if nconf:
            confirmers[vid] = int(nconf)
        if nrep:
            reporters[vid] = int(nrep)

    # ADR 0044: inferred "private lessons likely" rules (seed lesson_likely_rules.csv), one rule set for every region
    lesson_rules = [(sp, re.compile(pat, re.I), re.compile(exc, re.I) if exc else None)
                    for sp, pat, exc in con.execute("select trim(sport), name_pattern, name_exclude from raw.lesson_likely_rules").fetchall()]

    venues: dict[str, dict] = {}
    entries: dict[str, list] = defaultdict(list)
    for (vid, name, nsrc, vsrc, kind, in_courts, sport, courts, lat, lon, city, region, addr, web, offers, asrc, adist, indoor, outdoor, outdoor_tagged, covered, indoor_inf, indoor_why, sand, clay, grass, hard, turf,
         surf_why, lit, unlit, public, free, members, also, near, home, report_on, hours_text, paid, fee_basis, fee_src, fee_on, hours_basis, hours_src, hours_on, days_text, days_src, days_on) in rows:
        if lat is None or lon is None:
            continue
        if vid not in venues:
            venues[vid] = {
                "i": vid[:10],
                "n": name if nsrc != "unnamed" else "",
                "q": QUALITY.get(nsrc, "u"),
                "s": SOURCE.get(vsrc, "o"),
                "y": round(float(lat), 5),
                "x": round(float(lon), 5),
                "c": (city.title() if city and city.isupper() else city) or "",   # county point data gives ALL CAPS cities
                "r": region,
                "a": (addr.title() if addr and asrc == "overture_nearest" and addr.isupper() else addr) or "",   # county point data is often ALL CAPS
                "w": web or "",
                "o": "".join(OFFER_CODES[o] for o in (offers or "").split(";") if o in OFFER_CODES),
                "f": (1 if lit else 0) | (2 if public else 0) | (4 if free else 0) | (8 if members else 0) | (16 if unlit and not lit else 0) | (32 if paid else 0),
            }
            if fee_basis == "manual_seed" and fee_src:
                venues[vid]["fs"] = [fee_src, str(fee_on)]   # free/paid from a public page (seeds/venue_fee.csv): shown "per <source>, <date>"; absent = from OSM fee tags
            if kind == "hitting_wall":
                venues[vid]["kd"] = "w"
                venues[vid]["hw"] = wall_info[vid]
            if asrc in ("overture_nearest", "nominatim"):   # inferred: nearest Overture address point or cached Nominatim lookup, shown as "Nearest address (inferred)"
                venues[vid]["ai"] = 1
                venues[vid]["ad"] = int(adist)   # metres from the pin
            if asrc == "osm_parent":   # address mapped on the enclosing park / school / club (inferred for these courts)
                venues[vid]["ap"] = 1
            if home:                   # likely a private residence court: no street is shown, so the dashboard scorecard leaves it out of completeness
                venues[vid]["h"] = 1
            if near and not addr:      # no address, but a named road: shown as "Near <street>", inferred
                venues[vid]["ns"] = near
            if hours_text and hours_text.strip():   # OSM opening_hours as posted (a third party's text, shown labelled); hs below only when it parses
                venues[vid]["oh"] = " ".join(hours_text.split())
                if hours_basis == "venue_page" and hours_src:   # a venue_hours row (the venue's own page, seeds/venue_hours.csv) won over OSM: shown "from the venue's page, verified <date>"; absent = from OSM
                    venues[vid]["hv"] = [hours_src, str(hours_on)]
            if days_text and days_text.strip():   # days a venue_days row (the venue's own page, ADR 0053) states, no times: dw + hv below; the mart hid any OSM hours for this venue
                days_week = parse_days(days_text)
                if days_week is not None:   # ci/check_venue_days.py keeps the seed valid; an unreadable row is left out rather than guessed
                    venues[vid]["dw"] = days_mask(days_week)
                    venues[vid]["hv"] = [days_src, str(days_on)]
            if also:
                venues[vid]["al"] = also   # other listed names at the same address (merged duplicates)
        mask = sum(bit for flag, bit in ((indoor, 1), (outdoor, 2), (sand, 4), (clay, 8), (grass, 16), (hard, 32), (turf, 64), (outdoor and outdoor_tagged, 256), (indoor_inf and not indoor, 512), (covered and outdoor, 2048), (report_on is not None, 8192), (indoor_inf and not indoor and indoor_why == 'in_building', 4096), (surf_why is not None, 16384), (surf_why == 'basketball', 32768)) if flag) if in_courts else 128   # 128: only walls support this sport here
        entries[vid].append([sport_index[sport], int(courts or 0), mask])
        if report_on is not None and in_courts:   # setting from players' reports (ADR 0008 update 2026-12-01): month of the newest report, shown as "reported by players"
            venues[vid]["sr"] = max(venues[vid].get("sr", ""), str(report_on)[:7])
        venues[vid]["_o"] = venues[vid].get("_o", set()) | {c for c in (venues[vid]["o"] or "")}

    # Walls standing at a listed venue (int_wall_venue_link): shown in that venue's popup as "Hitting walls on site", grouped by wall type and confirmation.
    # The walls themselves are not courts; the wall sports they suit join `p` through bridge_venue_sport (flag 128).
    wall_links: dict[str, dict] = defaultdict(dict)
    for vid, wtype, conf, access, count in con.execute("""
            select l.venue_id, w.wall_type, w.confirmation, coalesce(w.access, ''), w.wall_count
            from intermediate.int_wall_venue_link l join marts.mart_wall_pins w on w.wall_key = l.wall_key
            order by l.venue_id, w.wall_type, w.confirmation, 4""").fetchall():
        key = (wtype, conf, access)
        wall_links[vid][key] = wall_links[vid].get(key, 0) + int(count)

    # Posted hours the app can evaluate: hs = index into the top-level `hours` table [IANA time zone, weekly [Mo..Su] of [start, end] minutes].
    # Only the simple subset parses (ingestion/opening_hours.py); everything else keeps `oh` (the text) and no hs, so the app never says open or closed for it.
    hours_table: list = []
    hours_index: dict = {}
    hours_stats: dict = defaultdict(lambda: [0, 0])   # region -> [venues with hours, parsed]
    days_only_osm = 0   # venues whose OSM hours do not parse but whose days read (dw without hs)
    # Open play / drop-in windows stated on the venue's own or an official page (seeds/open_play_schedule.csv): op = [[sport index, index into
    # `hours` (same [zone, week] shape as posted hours), access code (p public, m members, n not stated), note, source name, source URL, verified_on]].
    op_groups: dict = defaultdict(list)
    for r in con.execute("""select venue_id, sport, weekdays, start_time, end_time, access, coalesce(note, ''), source_name, source_url, cast(verified_on as varchar)
                            from marts.mart_open_play_schedule order by venue_id, sport, note, start_time, end_time, weekdays, access, source_url, source_name, verified_on""").fetchall():
        op_groups[(r[0], r[1], r[5], r[6], r[7], r[8], r[9])].append({"weekdays": r[2], "start": r[3], "end": r[4]})
    out_venues = []
    for vid, v in venues.items():
        if v.get("oh"):
            st = hours_stats[v["r"]]
            st[0] += 1
            week, zone = parse_hours(v["oh"]), zone_for(v["r"], v["y"], v["x"])
            if week is not None and zone:
                key = json.dumps([zone, week], separators=(",", ":"))
                v["hs"] = hours_index.setdefault(key, len(hours_table))
                if v["hs"] == len(hours_table):
                    hours_table.append([zone, week])
                st[1] += 1
            elif "dw" not in v:   # times the parser cannot read (sunrise-sunset, 07:00-dusk): the days may still be clear (ADR 0053); OSM text, so no hv
                osm_days = days_from_osm(v["oh"])
                if osm_days is not None:
                    v["dw"] = days_mask(osm_days)
                    days_only_osm += 1
        for (gvid, gsport, gacc, gnote, gsrc, gurl, gon), grows in op_groups.items():
            if gvid != vid or gsport not in sport_index:
                continue
            zone = zone_for(v["r"], v["y"], v["x"])
            if not zone:
                continue
            key = json.dumps([zone, week_table(grows)], separators=(",", ":"))
            idx = hours_index.setdefault(key, len(hours_table))
            if idx == len(hours_table):
                hours_table.append([zone, week_table(grows)])
            v.setdefault("op", []).append([sport_index[gsport], idx, {"public": "p", "members": "m"}.get(gacc, "n"), gnote, gsrc, gurl, gon])
        v["p"] = sorted(entries[vid])
        if not (v["f"] & 17) and any(e[2] != 128 and e[2] & (1 | 512) for e in v["p"]):
            v["f"] |= 64   # lit INFERRED: indoor courts (stated or inferred) are almost always lit; never set over a lit=yes / lit=no tag
        codes = set(v.pop("_o", set())) | {ACTION_OFFER[a[0]] for a in actions.get(vid, []) if a[0] in ACTION_OFFER}
        v["o"] = "".join(sorted(codes))
        if "L" not in codes and v["n"] and v["w"] and not v.get("h") and any(
                r[0] in {sports[e[0]]["n"] for e in entries[vid] if e[2] != 128} and r[1].search(v["n"]) and not (r[2] and r[2].search(v["n"])) for r in lesson_rules):
            v["lk"] = 1   # INFERRED: a named club / academy / centre with a website in a coaching sport (seeds/lesson_likely_rules.csv, ADR 0044); never sets L
        if actions.get(vid):
            v["ac"] = actions[vid]               # link-outs: [type, title, url, provider, start, end, price]
        if vid in manual:
            if manual[vid]["r"]:
                v["ru"] = manual[vid]["r"]       # court rules from the hand-curated map
            v["cf"] = manual[vid]["cf"]          # confirmation: v visited in person, o stated by the operator, r reported only
            if manual[vid]["cf"] == "v" and manual[vid]["cd"]:
                v["cd"] = manual[vid]["cd"]
            if confirmers.get(vid):
                v["cn"] = confirmers[vid]       # number of different people who confirmed it
            if reporters.get(vid):
                v["rn"] = reporters[vid]        # number of different people who reported it (word of mouth, not confirmed)
            if manual[vid]["u"]:
                v["xu"] = 1                      # public access not confirmed on the source map
        if vid in wall_links:
            v["wl"] = [[t, n, c, a] for (t, c, a), n in wall_links[vid].items()]   # hitting walls on site: [wall types, walls, confirmation, access]
        if vid in opening:
            v["up"] = opening[vid][0]            # not open yet: the badge text; the popup adds the caveat
            v["ud"] = opening[vid][2]            # date the page was read
            if opening[vid][0].startswith("Reported"):
                v["ul"] = 1                      # only a directory / press listing says it is coming: lighter pin, softer caveat
        out_venues.append(v)
    held = {l.split("#")[0].strip().lower() for l in HOLDBACK.read_text(encoding="utf-8").splitlines()} - {""} if HOLDBACK.exists() else set()
    def _link_key(url):   # scheme, "www." and a trailing slash do not matter: a line with a "/" holds back one exact link, a bare domain holds back every link on it
        return re.sub(r"^www\.", "", re.sub(r"^\w+://", "", url.strip().lower())).rstrip("/")
    held_links = {_link_key(h) for h in held if "/" in h and not h.startswith("region:")}
    reviewed = {l.split("#")[0].strip().lower() for l in (HOLDBACK.parent.parent / "ci" / "reviewed_link_domains.txt").read_text(encoding="utf-8").splitlines()} - {""}
    held_regions = {h[len("region:"):].upper() for h in held if h.startswith("region:")}   # a domain on ci/reviewed_link_domains.txt is released   # "region:BR" holds back every website of that region's pins
    held_domains = {h for h in held if "/" not in h and not h.startswith("region:")}
    def _domain(url):
        return re.sub(r"^www\.", "", re.sub(r"^\w+://", "", url.strip().lower()).split("/")[0].split("?")[0])
    for v in out_venues:   # last step, so nothing derived from the site (lesson-likely, confidence) changes; the pin stays, only the link waits
        if v["w"] and ((v["r"] in held_regions and _domain(v["w"]) not in reviewed) or re.sub(r"^www\.", "", re.sub(r"^\w+://", "", v["w"].strip().lower()).split("/")[0].split("?")[0]) in held_domains
                       or _link_key(v["w"]) in held_links):
            v["w"] = ""
    out_venues.sort(key=lambda v: (v["y"], v["x"], v["i"]))   # id last: pins on the same spot keep one stable order, so the diff stays small

    def zone_at(lat, lon):
        r = region_at(float(lat), float(lon))
        return zone_for(r, float(lat), float(lon)) if r else ""

    # Watch events: link-out discovery only (nothing is sold or booked here). Dates stay ISO strings; the page hides past events itself.
    events = []
    for (name, sport, level, fmt, age, venue, city, lat, lon, prec, start, end, dstat, tix, info, tickets, verified) in con.execute("""
            select event_name, sport_name, level, watch_format, age_focus, venue_name, city, lat, lon, location_precision,
                   start_date, end_date, date_status, ticket_info, info_url, tickets_url, verified_on
            from marts.mart_watch_events order by coalesce(start_date, date '2999-01-01'), event_name""").fetchall():
        events.append({"n": name, "sp": sport, "l": level, "f": fmt, "v": venue, "c": city, "y": round(float(lat), 5), "x": round(float(lon), 5),
                       "pr": prec or "", "s": str(start) if start else "", "e": str(end) if end else "", "d": dstat,
                       "t": tix or "", "u": info or "", "k": tickets or "", "vo": str(verified)})
        if age: events[-1]["ag"] = age      # stated ages only; no key = not stated
        zn = zone_at(lat, lon)
        if zn: events[-1]["z"] = zn          # the Today filter reads the date on the pin's own clock

    # Experiences, formerly racket vacations (ADR 0036): verified rows only, link-out only. `sp` is the offer's sports as a list of names.
    # `ss` = camp session dates as the camp's own page states them, [[start, end] or [start, end, label]] (owner 2026-12-10, ADR 0047); absent = not listed, never guessed.
    sessions = {}
    for vid, start, end, lab in con.execute("""
            select experience_id, start_date, end_date, session_label from marts.mart_experience_sessions order by experience_id, start_date, end_date""").fetchall():
        sessions.setdefault(vid, []).append([str(start), str(end)] + ([lab] if lab else []))
    experiences = []
    for (vid, name, kind, dest, country, lat, lon, sps, who, price, info, verified) in con.execute("""
            select experience_id, experience_name, kind, destination, country, lat, lon, sports, who_can_play, price_note, info_url, verified_on
            from marts.mart_experiences order by country, destination, experience_name""").fetchall():
        vac = {"n": name, "k": kind, "d": dest, "co": country, "y": round(float(lat), 5), "x": round(float(lon), 5),
               "sp": [s.strip() for s in sps.split(";") if s.strip()], "w": who, "u": info, "vo": str(verified)}
        if price: vac["p"] = price
        if vid in sessions: vac["ss"] = sessions[vid]
        experiences.append(vac)

    # Social get-togethers: recurring series (not dates), link-out only. Audience and age focus are organizer-stated; absent keys mean "not stated", never a guess (ADR 0021).
    social, social_slots = [], 0
    for (name, sport, kind, org, venue, city, lat, lon, prec, sched, last, skill, aud, age, courts, price, skind, info, signup, verified) in con.execute("""
            select series_name, sport_name, kind, organizer, venue_name, city, lat, lon, location_precision, schedule, last_listed_date, skill_level,
                   audience, age_focus, courts, price_info, source_kind, info_url, signup_url, verified_on
            from marts.mart_social_events order by sport_name, city, series_name""").fetchall():
        e = {"n": name, "sp": sport, "k": kind, "o": org, "v": venue, "c": city, "y": round(float(lat), 5), "x": round(float(lon), 5), "pr": prec or "",
             "sc": sched, "sk": skind, "vo": str(verified)}
        for key, val in (("ll", str(last) if last else ""), ("sl", skill), ("au", aud), ("ag", age), ("ct", courts), ("pi", price), ("u", info), ("g", signup)):
            if val: e[key] = val
        # "Today" / "On now" (ADR 0043): the organizer's wording read in the pin's own zone. dw = weekdays, hs = index into `hours` (same [zone, week] shape as
        # posted hours) only when every named day states a clear start-end time; absent = not listed, never guessed.
        zone, mask, slots = zone_at(lat, lon), weekday_mask(sched), weekly_slots(sched)
        if zone: e["z"] = zone
        if mask is not None: e["dw"] = mask
        if zone and slots is not None:
            key = json.dumps([zone, slots], separators=(",", ":"))
            e["hs"] = hours_index.setdefault(key, len(hours_table))
            if e["hs"] == len(hours_table):
                hours_table.append([zone, slots])
            social_slots += 1
        social.append(e)

    # Walls counted for the headline: every individual wall (side-by-side walls share a pin), and the handball/wall courts of unchecked type that the sports leave out.
    walls_total, walls_unchecked = con.execute("select coalesce(sum(wall_count), 0), coalesce(sum(case when wall_type = 'other' then wall_count end), 0) from marts.mart_wall_pins").fetchone()

    # Player-matching apps (social phase A): link-outs shown under "Find people to play with". Sports are indexes into `sports`.
    platforms = []
    for name, sps, what, price, url, verified in con.execute(
            "select trim(platform), trim(sports), trim(what), trim(price_note), trim(url), trim(verified_on) from raw.player_platforms order by platform").fetchall():
        platforms.append({"n": name, "sp": [sport_index[s.strip()] for s in sps.split(";") if s.strip() in sport_index], "d": what, "p": price,
                          "u": https_only(url), "vo": verified})

    # Hand-confirmed gear shops for the "Get started" guide (docs/sport_recommendation_plan.md). Link-outs only.
    gear = []
    for name, sps, kind, city, lat, lon, url, note, verified in con.execute(
            "select trim(shop), trim(sports), trim(kind), trim(city), lat, lon, trim(url), trim(note), trim(verified_on) from raw.gear_shops order by shop").fetchall():
        gear.append({"n": name, "sp": [sport_index[s.strip()] for s in sps.split(";") if s.strip() in sport_index], "k": kind, "c": city,
                     "y": round(lat, 5), "x": round(lon, 5), "u": https_only(url), "d": note, "vo": verified})

    named = sum(1 for v in out_venues if v["q"] != "u")
    meta = {
        "generated": date.today().isoformat(),
        "venues": len(out_venues),
        "named": named,
        "confirmed": sum(1 for v in out_venues if v["q"] in ("c", "p")),
        "sports_total": len(sports),
        "sports_with_venues": sum(1 for s in sports if s["v"] > 0),
        "events": len(events),
        "social": len(social),
        "experiences": len(experiences),
        "hitting_walls": sum(1 for v in out_venues if v.get("kd")),
        "walls": int(walls_total),
        "walls_unchecked": int(walls_unchecked),
        "link_outs": sum(len(v.get("ac", [])) for v in out_venues),
        "attribution": "Venue data: OpenStreetMap contributors (ODbL) and Overture Maps Foundation (CDLA-Permissive / Apache / CC0), plus hand-curated entries.",
    }
    check_region_drop(out_venues, allow_drop)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(dump_lines({"meta": meta, "sports": sports, "venues": out_venues, "hours": hours_table, "events": events, "social": social, "experiences": experiences, "platforms": platforms, "gear": gear}),
                   encoding="utf-8", newline=NL)   # LF on Windows too: the merge driver and .gitattributes expect it
    size = OUT.stat().st_size / 1e6
    with_hours = sum(1 for v in out_venues if v.get("oh"))
    print(f"Days (ADR 0053): {sum(1 for v in out_venues if 'dw' in v):,} venues have days without a weekly table ({days_only_osm} from OSM text whose times do not parse, the rest from venue_days.csv)")
    print(f"Posted hours: {with_hours:,} venues have OSM opening_hours, {sum(1 for v in out_venues if 'hs' in v):,} parse ({len(hours_table)} distinct schedules); by region (with hours / parse): "
          + ", ".join(f"{r} {a}/{b}" for r, (a, b) in sorted(hours_stats.items())))
    print(f"Social series: {len(social)}; {sum(1 for e in social if 'dw' in e)} name readable days (Today), {social_slots} state clear times (On now); the rest show 'not listed' (python ci/check_schedule_coverage.py)")
    print(f"Wrote {OUT}: {len(out_venues):,} venues ({meta['hitting_walls']:,} hitting-wall venues), {len(sports)} sports, {size:.2f} MB  (named {named:,}; confirmed {meta['confirmed']:,})")


if __name__ == "__main__":
    main()
