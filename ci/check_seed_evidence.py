"""Fail when a hand-edited seed row lacks the evidence ADR 0008 requires. Run in CI before dbt."""
import csv, re, sys
from pathlib import Path

SEEDS = Path(__file__).resolve().parents[1] / "transform" / "seeds"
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
for name in sorted(SOURCE_KIND):
    with (SEEDS / name).open(newline="", encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            if (r.get("source_kind") or "").strip() not in SOURCE_KINDS:
                errors.append(f"{name}:{i}: source_kind must be one of {', '.join(sorted(SOURCE_KINDS))} (ADR 0065)")
for name in sorted(ADDED_BY):
    with (SEEDS / name).open(newline="", encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            if (r.get("added_by") or "").strip() not in ADDED_BY_VALUES:
                errors.append(f"{name}:{i}: added_by must be blank or one of {', '.join(sorted(ADDED_BY_VALUES - {''}))} (ADR 0065)")
for name, (datecol, required, https) in RULES.items():
    with (SEEDS / name).open(newline="", encoding="utf-8") as f:
        for i, r in enumerate(csv.DictReader(f), start=2):
            where = f"{name}:{i}"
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
