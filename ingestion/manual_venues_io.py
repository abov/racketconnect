"""manual_venues is split by region (ADR 0065 step 5): transform/seeds/manual_venues/manual_venues_<region>.csv, one dbt seed
per region, unioned by stg_manual_venues (macro manual_venue_regions() lists them). Every script reads and appends through
here, so no script needs to know the layout.

    rows()            every row of every region file, as dicts (file order: region, then line)
    files()           the region files, sorted
    path_for(region)  the file a row of that region belongs in (may not exist yet)
    append(row)       append a row (list in HEADER order, or dict) to its region's file, creating the file with HEADER if new
"""
import csv
import re
from pathlib import Path

SEEDS = Path(__file__).resolve().parents[1] / "transform" / "seeds"
DIR_NAME = "manual_venues"
HEADER = ["venue_key", "venue_name", "sport", "city", "lat", "lon", "location_precision", "website", "surface_type", "setting",
          "offerings", "courts", "access", "rules", "confirmation", "confirmed_on", "evidence", "region", "added_by"]


def folder(seeds: Path | None = None) -> Path:
    return (seeds or SEEDS) / DIR_NAME


def files(seeds: Path | None = None) -> list[Path]:
    return sorted(folder(seeds).glob("manual_venues_*.csv"))


def region_of(path: Path) -> str:
    return path.stem.removeprefix("manual_venues_").upper()


def path_for(region: str, seeds: Path | None = None) -> Path:
    code = (region or "").strip().upper()
    if not re.fullmatch(r"[A-Z0-9]{1,4}", code):
        raise ValueError(f"manual_venues row needs a region code (ingestion/regions.json), got {region!r}")
    return folder(seeds) / f"manual_venues_{code.lower()}.csv"


def rows(seeds: Path | None = None) -> list[dict]:
    out = []
    for p in files(seeds):
        with p.open(newline="", encoding="utf-8") as f:
            out += list(csv.DictReader(f))
    return out


def text(seeds: Path | None = None) -> str:
    """All region files as one text (for substring checks)."""
    return "\n".join(p.read_text(encoding="utf-8") for p in files(seeds))


def append(row, seeds: Path | None = None) -> Path:
    values = [row.get(h, "") for h in HEADER] if isinstance(row, dict) else list(row)
    if len(values) != len(HEADER):
        raise ValueError(f"manual_venues row has {len(values)} fields, the header has {len(HEADER)}")
    path = path_for(values[HEADER.index("region")], seeds)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerow(HEADER)
    data = path.read_bytes()
    eol = "\r\n" if b"\r\n" in data else "\n"   # keep the file's own line endings (mixed endings break DuckDB's CSV sniffer)
    with path.open("a", newline="", encoding="utf-8") as f:
        if not data.endswith(b"\n"):
            f.write(eol)
        csv.writer(f, lineterminator=eol).writerow(values)
    return path


def all_seed_files(seeds: Path | None = None) -> list[Path]:
    """Every seed CSV: the top-level files plus the manual_venues region files (a plain glob('*.csv') misses the folder)."""
    return sorted((seeds or SEEDS).glob("*.csv")) + files(seeds)


def seed_name(path: Path) -> str:
    """The seed a file belongs to: its stem, or `manual_venues` for a region file."""
    return DIR_NAME if path.parent.name == DIR_NAME else path.stem
