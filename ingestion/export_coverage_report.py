"""Write docs/coverage_snapshot.md and docs/sport_name_review.md from the current DuckDB build.

    python ingestion/export_coverage_report.py          (or: make report)

Both are snapshots; the live source of truth is `marts.mart_sport_gaps` in DuckDB.
"""
from __future__ import annotations

import csv
import json
import sys
from datetime import date
from pathlib import Path

import duckdb

import overpass
from dbfile import db_path

# Hand-written notes for sports whose NAME may need a human check. Keyed by the name on the sheet.
NAME_NOTES = {
    "Frescoball": "Common spelling is 'Frescobol' (alias added)",
    "Smashball": "Also known as Kadima, Matkot, Raketa (aliases added)",
    "Touchtennis": "Only 1 OpenStreetMap use, inside a multi-sport tag",
    "Miniten Thug": "Possible stray word in the name - please check",
    "Pitton": "I could not verify this name - please check the spelling",
    "Biraq": "I could not verify this spelling - please check",
    "Qianball": "Transliterated name - please check the spelling",
    "Ketball": "I could not verify this name - please check the spelling",
}


def write_if_changed(path: Path, text: str) -> bool:
    """Write `text` only if it differs from the file on disk, ignoring the dated title line.

    A rerun on another day with the same numbers keeps the old file, so it makes no diff and no PR.
    Returns True when the file was written.
    """
    def body(s: str) -> str:
        return s.split("\n", 1)[1] if "\n" in s else s

    if path.exists() and body(path.read_text(encoding="utf-8")) == body(text):
        return False
    path.write_text(text, encoding="utf-8", newline="")
    return True


def venues_by_region_section(path: Path = Path("app/data/venues.json")) -> list[str]:
    """Markdown lines for "Venues by region", counted from the export (no database needed)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    counts: dict[str, list[int]] = {}
    for v in data["venues"]:
        c = counts.setdefault(v["r"], [0, 0, 0, 0])
        c[0] += 1
        c[1] += bool(v.get("n"))
        c[2] += v.get("q") == "c"
        c[3] += v.get("kd") == "w"
    tot = [sum(c[i] for c in counts.values()) for i in range(4)]
    return [f"\n## Venues by region (export of {data['meta']['generated']})\n",
            f"Counted from `app/data/venues.json`, not from the database: {tot[0]:,} venues in all. The sport table below stays as of the "
            "last `make report` run. Not checked: how current the underlying OSM and Overture data is. That needs the extract date, "
            "which isn't in the export.\n",
            "| Region | Venues | Named | Name confirmed | Hitting walls |", "|---|---:|---:|---:|---:|",
            *[f"| {r} | {c[0]:,} | {c[1]:,} | {c[2]:,} | {c[3]:,} |"
              for r, c in sorted(counts.items(), key=lambda kv: (-kv[1][0], kv[0]))],
            f"| **All** | {tot[0]:,} | {tot[1]:,} | {tot[2]:,} | {tot[3]:,} |"]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    con = duckdb.connect(str(db_path()), read_only=True)
    today = date.today().isoformat()

    rows = con.sql("""
        select sport_name, coverage_status, venues_found, courts_found, osm_venues, places_venues, weak_name_matches,
               recommended_next_source
        from marts.mart_sport_gaps
        order by case coverage_status when 'covered' then 1 when 'sparse' then 2 when 'possible_only' then 3
                                      when 'tagged_none_found' then 4 else 5 end,
                 venues_found desc, weak_name_matches desc, sport_name""").fetchall()
    tot = con.sql("""select (select count(*) from core.dim_court), (select count(*) from core.dim_venue),
                            (select count(*) from core.dim_venue where name_source <> 'unnamed'),
                            (select count(*) from core.dim_venue where name_source in ('court_name', 'operator', 'places_directory')),
                            (select count(*) from core.dim_venue where venue_source = 'osm+places'),
                            (select count(*) from core.dim_venue where venue_source = 'places_only'),
                            (select count(*) from core.dim_venue where venue_kind = 'hitting_wall')""").fetchall()[0]
    surf = con.sql("select surface_type, count(*) from core.dim_court where record_kind='court' group by 1 order by 2 desc").fetchall()
    sett = con.sql("select setting, count(*) from core.dim_court group by 1 order by 2 desc").fetchall()
    setting = con.sql("""select region, venues, indoor_confirmed, indoor_inferred, outdoor_confirmed, outdoor_likely, unknown, confirmed_pct, unknown_pct
                         from marts.mart_venue_setting_coverage order by venues desc, region""").fetchall()
    surf_cov = con.sql("""select region, venues, surface_confirmed, surface_inferred, surface_unknown, surface_unknown_pct
                          from marts.mart_venue_setting_coverage order by venues desc, region""").fetchall()
    status: dict[str, int] = {}
    for r in rows:
        status[r[1]] = status.get(r[1], 0) + 1

    by_region = con.sql("select region, count(*) from core.dim_venue group by 1 order by 1").fetchall()
    L = [f"# Coverage snapshot ({today})\n",
         "Covered regions: " + ", ".join(f"{c['name'].replace('_', ' ').title()} ({code})" for code, c in overpass.REGIONS.items()) + " (ADR 0014, 0028). Venues by region: "
         + ", ".join(f"{r} {n:,}" for r, n in by_region)
         + "".join(f"; {c['name'].replace('_', ' ').title()} has no data until its first extract" for code, c in overpass.REGIONS.items()
                   if not any(r == code for r, _ in by_region)) + ".\n",
         "Generated by `ingestion/export_coverage_report.py` from `marts.mart_sport_gaps`. Live numbers: query that table "
         "in DuckDB.\n",
         f"**{tot[0]:,} OSM court/facility records plus Overture places -> {tot[1]:,} venues. {tot[2]:,} venues have a name; "
         f"{tot[3]:,} of those are confirmed (tagged on the court, its operator, or an Overture place) and the rest are inferred from the "
         f"park, school or club the court sits inside. Overture places matched {tot[4]:,} OSM venues and added {tot[5]:,} venues "
         f"OpenStreetMap had no court for. {tot[6]:,} of the venues are hitting walls that stand at no listed court venue (ADR 0032).**\n",
         "Sports by status: " + ", ".join(f"**{k}** {v}" for k, v in status.items()) + ".\n",
         "`possible_only` means no confirmed venue, but some business names mention the sport (weak matches, never counted as venues). "
         "Review them in `marts.mart_places_to_review` and confirm real ones in `transform/seeds/place_sport_overrides.csv`.\n",
         *venues_by_region_section(),
         "\n## Every racket sport on the master sheet\n",
         "| Sport | Status | Venues | from OSM | from places | Courts | Weak name matches | Next source if not covered |",
         "|---|---|---:|---:|---:|---:|---:|---|"]
    for n, s, v, k, osm, pl, weak, rec in rows:
        L.append(f"| {n} | {s} | {v} | {osm} | {pl} | {k} | {weak} | {'' if s == 'covered' else rec} |")
    L += ["\n## Surfaces and indoor/outdoor: what the data can and cannot say\n",
          "Court records by playing surface: " + ", ".join(f"{a} {b:,}" for a, b in surf) + ".\n",
          "Court records by setting: " + ", ".join(f"{a} {b:,}" for a, b in sett) + ".\n",
          "Venues by indoor/outdoor setting (what the map's Indoor / Outdoor / Unknown chips filter; `marts.mart_venue_setting_coverage`; one bucket per venue, hitting walls left out):\n",
          "| Region | Venues | Confirmed % | Unknown % | Indoor confirmed | Indoor inferred | Outdoor confirmed | Outdoor likely | Unknown |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
          *[f"| {r[0]} | {r[1]:,} | {r[7]} | {r[8]} | {r[2]:,} | {r[3]:,} | {r[4]:,} | {r[5]:,} | {r[6]:,} |" for r in setting],
          "\nInferred indoor and likely outdoor are guesses, labelled inferred on the map; only the confirmed columns come from a tag or a hand entry.\n",
          "Venues by playing surface (`marts.mart_venue_setting_coverage`; stated for some sport = an OSM surface tag, a hand entry or a venue_surface row; inferred = `mart_venue_finder.surface_inferred_reason`, labelled inferred on the map):\n",
          "| Region | Venues | Surface stated | Surface inferred | Surface unknown | Unknown % |", "|---|---:|---:|---:|---:|---:|",
          *[f"| {r[0]} | {r[1]:,} | {r[2]:,} | {r[3]:,} | {r[4]:,} | {r[5]} |" for r in surf_cov],
          "",
          """**Read this before using the surface or indoor filters.**
- Most OpenStreetMap courts have **no surface tag**, so "unknown" is the biggest bucket. Clay, grass and sand courts exist,
  but only a handful are tagged as such.
- `likely_outdoor` means the court is an untagged outdoor pitch. It is an assumption, not data. Only `outdoor`, `indoor` and
  `covered` come from an explicit tag.
- Indoor courts are mostly mapped as buildings or sports centres, not as individual courts, so indoor court counts are low.
- Beach / sand courts are almost unmapped (a few courts statewide). Beach tennis needs another source.

Filling these gaps needs a second source (Google Places, club and league directories). See `docs/decisions/0004`.
"""]
    snap_written = write_if_changed(Path("docs/coverage_snapshot.md"), "\n".join(L))

    with open("transform/seeds/all_racquet.csv", encoding="utf-8", newline="") as f:
        sheet = list(csv.DictReader(f))
    mapped = {r["sport"] for r in csv.DictReader(open("transform/seeds/osm_sport_map.csv", encoding="utf-8", newline=""))}
    unmapped = [r for r in sheet if r["sport"].strip() not in mapped]
    R = [f"# Sport name review ({today})\n",
         f"The master list (`all_racquet`, synced from the Google Sheet) has {len(sheet)} racket sports. OpenStreetMap (our first "
         f"court source) has a tag for **{len(sheet) - len(unmapped)}** of them. These are the **{len(unmapped)} that are not on the sport map**, and why.\n",
         "**How to read it.** \"No OpenStreetMap tag exists\" means the sport is real but nobody has a way to map its courts there, so we "
         "need another source (Google Places keyword search, club directories, governing-body sites). It does **not** mean your "
         "spelling is wrong. Rows that say \"please check\" are names I could not verify.\n",
         "If a sport goes by another name, add it to `transform/seeds/sport_aliases.csv`; the Places / directory searches will use it.\n",
         "| # | Sport | Players | Why it is not on the map |", "|---|---|---|---|"]
    for i, r in enumerate(unmapped, 1):
        s = r["sport"].strip()
        note = NAME_NOTES.get(s) or "No OpenStreetMap tag exists" + ("" if r["url"] else " and no website listed")
        R.append(f"| {i} | {s} | {r['players'] or '-'} | {note} |")
    review_written = write_if_changed(Path("docs/sport_name_review.md"), "\n".join(R) + "\n")
    print(f"coverage_snapshot.md: {'written' if snap_written else 'unchanged (no diff)'} ({len(rows)} sports); "
          f"sport_name_review.md: {'written' if review_written else 'unchanged (no diff)'} ({len(unmapped)} unmapped)")


if __name__ == "__main__":
    main()
