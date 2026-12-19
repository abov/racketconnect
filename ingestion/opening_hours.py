"""Parse the simple subset of OpenStreetMap `opening_hours` the map can honestly evaluate, and name a venue's time zone.

    parse("Mo-Fr 06:00-22:00; Sa,Su 08:00-20:00; PH off")  ->  [[[360, 1320]] * 5 + [[480, 1200]] * 2] shape: 7 lists (Mo..Su) of [start, end] minutes
    parse("dawn-dusk") -> None   (anything outside the subset: the popup then shows the posted text and says nothing about open or closed)

Supported: `24/7`; rules joined by `;`; day lists and ranges (`Mo-Fr`, `Sa,Su`, `Fr-Mo`); one or more `HH:MM-HH:MM` ranges (`,`-joined);
`off`; times past midnight (`22:00-02:00`, `18:00-00:00`); and `PH off` (public holidays are NOT applied: ignored, the popup says so).
Everything else (sunrise / dawn / dusk, months, weeks, `open`, comments, `+`, a rule with no days after another rule) returns None.
A later rule with days replaces the earlier rule for those days, as in OSM. Times are local to the venue (see `zone_for`).
Days only (ADR 0053): parse_days reads the venue_days.csv format, days_from_osm reads the days of OSM text whose times parse() cannot evaluate; days_mask makes the export bitmask.
Mirrored in the browser by app/opening-hours.js (which only evaluates the table this exports); ci/test_opening_hours.py checks this file.
"""
from __future__ import annotations

import re

DAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
_DAY = "(?:Mo|Tu|We|Th|Fr|Sa|Su)"
_DAYSEL = rf"{_DAY}(?:-{_DAY})?(?:,{_DAY}(?:-{_DAY})?)*"
_T = r"\d{1,2}:\d{2}"
_TIMES = rf"{_T}-{_T}(?:,{_T}-{_T})*"
_RULE = re.compile(rf"^(?:({_DAYSEL})\s+)?(?:({_TIMES})|(off))$")
_SPLIT = re.compile(rf"(?<=\d),\s*(?={_DAY}\b)")   # "Mo-Fr 08:00-12:00, Sa 09:00-12:00": a comma after a time and before a weekday starts the next rule


def _days(sel: str) -> set[int]:
    out: set[int] = set()
    for part in sel.split(","):
        a, _, b = part.partition("-")
        i = DAYS.index(a)
        j = DAYS.index(b) if b else i
        while True:   # a range may wrap the week (Fr-Mo)
            out.add(i)
            if i == j:
                break
            i = (i + 1) % 7
    return out


def _minutes(t: str) -> int:
    h, m = t.split(":")
    if int(m) > 59:
        raise ValueError(t)
    return int(h) * 60 + int(m)


def parse(text: str | None):
    """Weekly table [Mo..Su], each a sorted list of [start, end] minutes (0..1440), or None when the text is outside the subset."""
    if not text or not text.strip():
        return None
    s = " ".join(text.split())
    if s == "24/7":
        return [[[0, 1440]] for _ in range(7)]
    raw: dict[int, list[list[int]]] = {}   # per day, before midnight spill: end may pass 1440
    rules = [r.strip() for r in s.split(";") if r.strip()]
    if not rules:
        return None
    seen_rule = False
    saw_hours = False
    for rule in rules:
        if rule == "PH off":
            continue
        group_days: set[int] = set()
        for piece in _SPLIT.split(rule):
            m = _RULE.match(piece.strip())
            if not m:
                return None
            sel, times, off = m.groups()
            if sel is None and seen_rule:
                return None   # a day-less rule after another one: ambiguous in OSM, leave it as text
            days = _days(sel) if sel else set(range(7))
            if days & group_days:
                return None   # two comma-joined pieces on the same day: additive in OSM, not modelled
            group_days |= days
            if off:
                for d in days:
                    raw.pop(d, None)
                continue
            ranges = []
            for rng in times.split(","):
                a, b = (_minutes(x) for x in rng.split("-"))
                if b == 0:
                    b = 1440
                if a == b or b > 2880 or a >= 1440:
                    return None
                if b < a:
                    b += 1440   # overnight
                ranges.append([a, b])
            for d in days:
                raw[d] = ranges
            saw_hours = True
        seen_rule = True
    if not saw_hours:
        return None   # only "off" rules: nothing to evaluate
    week: list[list[list[int]]] = [[] for _ in range(7)]
    for d, ranges in raw.items():
        for a, b in ranges:
            week[d].append([a, min(b, 1440)])
            if b > 1440:
                week[(d + 1) % 7].append([0, b - 1440])
    out = []
    for day in week:   # merge touching or overlapping ranges, e.g. 08:00-24:00 then 00:00-02:00 kept apart by day, but 06:00-12:00,12:00-18:00 joined
        merged: list[list[int]] = []
        for a, b in sorted(day):
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        out.append(merged)
    return out


_SUN = r"(?:sunrise|sunset|dawn|dusk)"
_TL = rf"(?:\d{{1,2}}:\d{{2}}|{_SUN})"
_TIMES_L = rf"{_TL}\s*-\s*{_TL}(?:\s*,\s*{_TL}\s*-\s*{_TL})*"
_RULE_L = re.compile(rf"^(?:({_DAYSEL})\s+)?(?:({_TIMES_L})|(off|closed))$")
_ZONE_RULE = re.compile(r"^(?:PH|SH)\b(?!\s*,)")   # public / school holiday rules: ignored, as in parse()
_DAYS_ONLY = re.compile(rf"^{_DAYSEL}$")


def days_mask(days) -> int:
    """[Mo..Su] booleans -> weekday bitmask, Monday = bit 0 (the series `dw` encoding in the export and app/date-pick.js)."""
    return sum(1 << i for i, on in enumerate(days) if on)


def days_problem(text: str | None) -> str | None:
    """Why `text` is not a valid venue_days.csv `days` value (None = valid). The seed holds only a day selector: `Mo-Fr`, `Tu-Su`, `Mo,We,Sa`, `Fr-Mo`."""
    s = " ".join((text or "").split())
    if not s:
        return "days is empty"
    if re.search(r"\d", s):
        return "has times or numbers: put hours in venue_hours.csv, days here are only Mo-Su names"
    if re.search(r"\b(off|closed|PH|SH)\b", s):
        return "has off / closed / PH: list only the days the venue is open"
    if re.search(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|week|summer|winter|season)", s, re.I):
        return "has a month or season: seasonal days are not entered"
    if not _DAYS_ONLY.match(s.replace(", ", ",").replace(" ,", ",")):
        return "unknown token: use Mo Tu We Th Fr Sa Su, ranges (Tu-Su, Fr-Mo) and commas (Mo,We,Sa)"
    return None


def parse_days(text: str | None):
    """Strict, the venue_days.csv format: a day selector only (`Tu-Su`, `Sa,Su`, `Mo-Su`). Returns 7 booleans [Mo..Su] or None when invalid (see days_problem)."""
    if days_problem(text) is not None:
        return None
    s = " ".join(text.split()).replace(", ", ",").replace(" ,", ",")
    open_days = _days(s)
    return [i in open_days for i in range(7)]


def days_from_osm(text: str | None):
    """Days an OSM `opening_hours` text says the venue is open, when its times cannot be evaluated (`sunrise-sunset`, `07:00-dusk`) or parse() refuses it for
    another reason. Same rule shape as parse(): rules joined by `;`, day selector optional (none = every day, only as the first rule), `24/7`, `off` / `closed`, `PH` / `SH` rules
    ignored; times may be HH:MM or sunrise / sunset / dawn / dusk. Returns 7 booleans [Mo..Su] or None for months, weeks, years, `[n]`, comments, free text or no open day: a day that cannot be read is not guessed."""
    if not text or not text.strip():
        return None
    s = " ".join(text.split())
    if s == "24/7":
        return [True] * 7
    open_days: set[int] = set()
    seen_rule = False
    for rule in (r.strip() for r in s.split(";")):
        if not rule or _ZONE_RULE.match(rule):
            continue
        for piece in _SPLIT.split(rule):
            m = _RULE_L.match(piece.strip())
            if not m:
                return None
            sel, times, off = m.groups()
            if sel is None and seen_rule:
                return None
            days = _days(sel) if sel else set(range(7))
            if times:
                for t in re.findall(r"\d{1,2}:(\d{2})", times):
                    if int(t) > 59:
                        return None
                open_days |= days
            else:
                open_days -= days
        seen_rule = True
    return [i in open_days for i in range(7)] if open_days else None


def zone_for(region: str, lat: float, lon: float) -> str:
    """IANA time zone of a venue, from its region plus a few known exceptions. A region default, so a venue near a zone line may be wrong
    by an hour (documented in docs/decisions or the data dictionary: 'time zone is inferred from the pin')."""
    if region in _ONE_ZONE:
        return _ONE_ZONE[region]
    if region == "CA" or region == "WA":
        return "America/Los_Angeles"
    if region == "NV":
        return "America/Boise" if lon > -114.1 and lat > 40.6 else "America/Los_Angeles"   # West Wendover keeps Mountain time
    if region == "OR":
        return "America/Boise" if lat < 44.35 and lon > -117.5 else "America/Los_Angeles"   # Ontario / Vale (Malheur County) keep Mountain time
    if region == "ID":
        return "America/Los_Angeles" if lat > 45.45 else "America/Boise"   # north of the Salmon River is Pacific
    if region == "UT" or region == "NM":
        return "America/Denver"
    if region == "AZ":
        return "America/Phoenix"   # no daylight saving (the Navajo Nation, which observes it, is not separated here)
    if region == "HI":
        return "Pacific/Honolulu"
    if region == "IN":   # Indiana: Eastern except the Chicago and Evansville counties (Central); the line is approximate
        return "America/Chicago" if lon < -87.1 else "America/New_York"
    if region == "KY":   # Kentucky: Eastern, western counties (Central); approximate line
        return "America/Chicago" if lon < -86.5 else "America/New_York"
    if region == "TN":   # Tennessee: Central west (Memphis), Eastern east (Knoxville); approximate line
        return "America/Chicago" if lon < -85.5 else "America/New_York"
    if region == "MI":   # Michigan: Central in the western Upper Peninsula, Eastern elsewhere
        return "America/Chicago" if lon < -87.5 else "America/New_York"
    if region == "NU":   # Nunavut: Eastern (Iqaluit); the west (Cambridge Bay, Kugluktuk) keeps Mountain time
        return "America/Edmonton" if lon < -102.0 else "America/Iqaluit"
    if region == "FL":   # the Panhandle west of the Apalachicola River (about 85 W) keeps Central time, the rest Eastern
        return "America/Chicago" if lon < -85.0 else "America/New_York"
    if region == "TX":
        return "America/Denver" if lon < -105.0 else "America/Chicago"   # El Paso and Hudspeth counties are Mountain
    if region == "BC":
        return "America/Edmonton" if lon > -116.3 else "America/Vancouver"   # Metro Vancouver, Victoria, Okanagan and Kamloops are Pacific; the East Kootenay is Mountain
    if region == "QC":
        if lat > 50.0 and lon > -63.7:
            return "America/Blanc-Sablon"   # the Lower North Shore (Blanc-Sablon) stays on Atlantic Standard Time all year
        return "America/Moncton" if lat < 48.0 and lon > -62.5 else "America/Toronto"   # Magdalen Islands are Atlantic; the rest of Quebec is Eastern
    if region == "ON":
        return "America/Winnipeg" if lon < -90.0 else "America/Toronto"   # Kenora, Dryden and Fort Frances are Central; the rest of Ontario is Eastern
    if region == "MX":
        if lat > 28.0 and lon <= -114.85:
            return "America/Tijuana"      # Baja California (Tijuana, Mexicali, Ensenada, Tecate): follows US daylight saving
        if lon > -114.85 and lon < -108.4 and (lat >= 28.0 and lat < 32.6 or lat > 26.3 and lon > -111.3):
            return "America/Hermosillo"   # Sonora: no daylight saving
        if lat < 28.0 and lon < -109.0:
            return "America/Mazatlan"     # Baja California Sur: no daylight saving
        return "America/Mexico_City"
    if region == "AK":   # the Aleutians (west of 169 W, and Attu past 180) keep Hawaii-Aleutian time; the rest of Alaska is Alaska time, like Anchorage
        return "America/Adak" if lon < -169.0 or lon > 170.0 else "America/Anchorage"
    if region == "KS":   # Sherman, Wallace, Greeley and Hamilton counties (on the Colorado line) keep Mountain time
        edge = -101.39 if 39.13 <= lat < 39.57 else -101.48 if 38.70 <= lat < 39.13 else -101.54 if 37.73 <= lat < 38.70 else -999
        return "America/Denver" if lon < edge else "America/Chicago"
    if region == "NE":   # the Panhandle and the Sandhills west of Hooker / western Cherry County are Mountain (approximate line)
        edge = -101.0 if lat >= 42.09 else -100.85 if lat >= 41.74 else -101.25
        return "America/Denver" if lon < edge else "America/Chicago"
    if region == "SD":   # west river is Mountain, except Jones, Lyman, Mellette, Todd, Tripp and Gregory (approximate line)
        edge = -100.5 if lat >= 45.0 else -100.36 if lat >= 44.17 else -101.06 if lat >= 43.8 else -101.23
        return "America/Denver" if lon < edge else "America/Chicago"
    if region == "ND":   # the southwest (Stark, Dunn, Billings, Golden Valley, Slope, Bowman, Adams, Hettinger, Grant, Sioux) is Mountain (approximate)
        return "America/Denver" if (lat < 46.45 and lon < -100.6) or (lat < 47.6 and lon < -101.85) else "America/Chicago"
    if region == "BR":   # no daylight saving since 2019; approximate lines (a state-level lookup replaces them once BR sub-regions exist, ADR 0071)
        if lon > -34.0:
            return "America/Noronha"        # Fernando de Noronha and Atol das Rocas (UTC-2); the mainland ends at about 34.8 W
        if lon < -66.6 and lat < -3.0:
            return "America/Rio_Branco"     # Acre and the far southwest of Amazonas (UTC-5)
        if lon < (-57.0 if lat > -7.3 else -53.5 if lat > -17.5 else -50.9 if lat > -24.1 else -57.7):
            return "America/Manaus" if lat > -13.0 and lon < -57.0 else "America/Cuiaba"   # Amazonas, Roraima, Rondonia, Mato Grosso, Mato Grosso do Sul (UTC-4)
        return "America/Sao_Paulo"          # Brasilia time (UTC-3): the rest of the country
    if region == "GL":
        if lat > 75.0 and lon < -55.0:
            return "America/Thule"          # Pituffik
        if lon > -30.0:
            return "America/Danmarkshavn" if lat >= 73.0 else "America/Scoresbysund"   # Northeast Greenland / Ittoqqortoormiit
        return "America/Nuuk"
    return ""   # unknown region: the app then shows the posted text only


# Regions on one zone everywhere covered (the US ones ignore unofficial local practice such as Kenton, OK).
_ONE_ZONE = {"CO": "America/Denver", "MT": "America/Denver", "WY": "America/Denver",
             "AR": "America/Chicago", "IA": "America/Chicago", "LA": "America/Chicago", "MN": "America/Chicago", "MO": "America/Chicago",
             "OK": "America/Chicago", "MA": "America/New_York", "NY": "America/New_York", "NC": "America/New_York", "IS": "Atlantic/Reykjavik", "IU": "Asia/Kolkata",
             "AL": "America/Chicago", "MS": "America/Chicago", "IL": "America/Chicago", "WI": "America/Chicago",
             "GA": "America/New_York", "CT": "America/New_York", "DE": "America/New_York", "MD": "America/New_York", "ME": "America/New_York",
             "NH": "America/New_York", "NJ": "America/New_York", "OH": "America/New_York", "PA": "America/New_York", "RI": "America/New_York",
             "SC": "America/New_York", "VT": "America/New_York", "VA": "America/New_York", "WV": "America/New_York",
             "AB": "America/Edmonton", "SK": "America/Regina", "MB": "America/Winnipeg", "NB": "America/Moncton", "NS": "America/Halifax",
             "PE": "America/Halifax", "NL": "America/St_Johns", "YT": "America/Whitehorse", "NT": "America/Edmonton"}
_ONE_ZONE.update({k: "Asia/Kolkata" for k in ["AN", "AP", "AU", "AS", "BI", "CH", "CI", "DL", "DN", "GO", "GJ", "HP", "HR", "JH", "JK", "KA", "KL", "LD", "LK", "MH", "ML", "MP", "MY", "MZ", "NA", "OD", "PB", "PY", "RJ", "SI", "TG", "TA", "TR", "UK", "UP", "WB"]})   # India's 36 states and territories: one zone (ADR 0071)
