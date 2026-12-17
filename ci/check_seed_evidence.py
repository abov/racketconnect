"""Fail when a hand-edited seed row lacks the evidence ADR 0008 requires. Run in CI before dbt."""
import csv, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "transform" / "seeds"
sys.path.insert(0, str(ROOT / "ingestion"))
import manual_venues_io as mv  # noqa: E402


def paths(name):
    """The files of a seed: manual_venues.csv is a folder of region files (ADR 0065)."""
    return mv.files(SEEDS) if name == "manual_venues.csv" else [SEEDS / name]


def where_in(path, i):
    return f"{path.relative_to(SEEDS).as_posix()}:{i}"

ISO = re.compile(r"\d{4}-\d{2}-\d{2}")
RULES = {  # file: (date column, columns that must be non-empty, columns that must be https links when set)
    "manual_venues.csv": ("confirmed_on", ["evidence", "confirmation"], []),
    "venue_actions.csv": ("verified_on", ["evidence", "url"], ["url"]),
    "venue_confirmations.csv": ("confirmed_on", ["evidence", "confirmed_by", "method"], []),
    "watch_events.csv": ("verified_on", ["source_note"], ["info_url", "tickets_url"]),
    "racket_vacations.csv": ("verified_on", ["evidence", "info_url"], ["info_url"]),
    "social_events.csv": ("verified_on", ["source_note", "schedule", "info_url"], ["info_url", "signup_url"]),
    "player_platforms.csv": ("verified_on", ["evidence", "url", "sports"], ["url"]),
    "venue_setting.csv": ("verified_on", ["evidence", "venue_id", "setting"], []),
    "open_play_schedule.csv": ("verified_on", ["evidence", "venue_key", "sport", "weekdays", "start", "end", "source_name", "source_url"], ["source_url"]),
    "venue_hours.csv": ("verified_on", ["evidence", "venue_id", "hours", "source"], ["source"]),
    "venue_days.csv": ("verified_on", ["evidence", "venue_id", "days", "source"], ["source"]),
    "venue_fee.csv": ("verified_on", ["evidence", "venue_id", "fee", "source"], []),
    "venue_surface.csv": ("verified_on", ["evidence", "venue_id", "surface"], []),
    "venue_setting_reports.csv": ("verified_on", ["evidence", "venue_id", "setting", "reports"], []),
    "gear_shops.csv": ("verified_on", ["evidence", "url", "sports", "kind"], ["url"]),
    "player_groups.csv": ("verified_on", ["evidence", "url", "published_at", "sports"], ["url", "published_at"]),
}
# ADR 0065 pilot: these seeds carry source_kind, and a new row must set it from this list.
SOURCE_KIND = {"manual_walls.csv", "place_sport_overrides.csv", "osm_wall_overrides.csv", "venue_address_official.csv",
               "venue_court_counts.csv", "venue_setting_reports.csv"}
SOURCE_KINDS = {"page", "dataset", "owner", "community", "imagery", "derived", "unknown"}
# ADR 0065: who added a row. The edit tools write their own name; blank on older and hand-edited rows (no backfill).
ADDED_BY = {"manual_venues.csv", "venue_actions.csv", "venue_confirmations.csv", "venue_setting_reports.csv",
            "venue_court_counts.csv", "venue_setting.csv"}
ADDED_BY_VALUES = {"", "owner", "community", "issue_to_pr", "aggregate_setting_reports", "apply_reader_candidates"}
# Older rows that predate this check and have no date. Date them (or lower them to reported) and delete the entry.
GRANDFATHERED = set()
errors = []
# The manual_venues split: the region files, the dbt macro that unions them and the rows' region must agree.
macro = (ROOT / "transform" / "macros" / "manual_venue_regions.sql").read_text(encoding="utf-8")
listed = set(re.findall(r"'([a-z0-9]+)'", macro.split("return(", 1)[1]))
on_disk = {mv.region_of(p).lower() for p in mv.files(SEEDS)}
if (SEEDS / "manual_venues.csv").exists():
    errors.append("transform/seeds/manual_venues.csv: manual_venues is split by region; add rows to manual_venues/manual_venues_<region>.csv")
for code in sorted(on_disk - listed):
    errors.append(f"manual_venues/manual_venues_{code}.csv: add '{code}' to transform/macros/manual_venue_regions.sql (dbt unions only listed regions)")
for code in sorted(listed - on_disk):
    errors.append(f"transform/macros/manual_venue_regions.sql lists '{code}' but manual_venues/manual_venues_{code}.csv does not exist")
for p in mv.files(SEEDS):
    with p.open(newline="", encoding="utf-8") as f:
        rd = csv.reader(f)
        if next(rd, None) != mv.HEADER:
            errors.append(f"{where_in(p, 1)}: header must be {','.join(mv.HEADER)} (same in every region file)")
            continue
        for i, row in enumerate(rd, start=2):
            if len(row) != len(mv.HEADER):
                errors.append(f"{where_in(p, i)}: {len(row)} fields, the header has {len(mv.HEADER)}")
            elif row[mv.HEADER.index("region")].strip().upper() != mv.region_of(p):
                errors.append(f"{where_in(p, i)}: region {row[mv.HEADER.index('region')]!r} belongs in manual_venues_{row[mv.HEADER.index('region')].strip().lower()}.csv")
for name in sorted(SOURCE_KIND):
    with (SEEDS / name).open(newline="", encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            if (r.get("source_kind") or "").strip() not in SOURCE_KINDS:
                errors.append(f"{name}:{i}: source_kind must be one of {', '.join(sorted(SOURCE_KINDS))} (ADR 0065)")
for name in sorted(ADDED_BY):
    for path in paths(name):
        with path.open(newline="", encoding="utf-8") as f:
            for i, r in enumerate(csv.DictReader(f), start=2):
                if (r.get("added_by") or "").strip() not in ADDED_BY_VALUES:
                    errors.append(f"{where_in(path, i)}: added_by must be blank or one of {', '.join(sorted(ADDED_BY_VALUES - {''}))} (ADR 0065)")
for name, (datecol, required, https) in RULES.items():
    for path in paths(name):
        with path.open(newline="", encoding="utf-8") as f:
            for i, r in enumerate(csv.DictReader(f), start=2):
                where = where_in(path, i)
                if name == "manual_venues.csv" and r.get("venue_key") in GRANDFATHERED and not (r.get("confirmed_on") or "").strip():
                    continue
                reported = name == "manual_venues.csv" and (r.get("confirmation") or "").strip() == "reported"   # the floor level needs evidence, not a date
                if not reported and not ISO.fullmatch((r.get(datecol) or "").strip()):
                    errors.append(f"{where}: {datecol} must be YYYY-MM-DD")
                errors += [f"{where}: {c} is empty" for c in required if not (r.get(c) or "").strip()]
                if name == "venue_actions.csv" and (r.get("action_type") or "").strip() == "social" and not re.match(r"https://((www\.)?(instagram|facebook)\.com|chat\.whatsapp\.com|(www\.)?whatsapp\.com/channel|(www\.)?meetup\.com|partiful\.com/e)/\S+$", (r.get("url") or "").strip()):
                    errors.append(f"{where}: a social link must be an instagram.com, facebook.com, chat.whatsapp.com, whatsapp.com/channel, meetup.com or partiful.com/e https URL")
                errors += [f"{where}: {c} must be an https link" for c in https if (r.get(c) or "").strip() and not r[c].strip().startswith("https://")]
if errors:
    print("\n".join(errors))
    sys.exit(1)
print("seed evidence check passed")
