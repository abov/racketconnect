"""Build transform/seeds/sport_search_terms.csv: business-name words that suggest a place offers a sport.

Terms come from the master sheet (sport names with parentheticals stripped, split on '/' and ','), plus the alias seed.
Each term gets a reliability:
  distinctive - a name containing it almost certainly offers the sport ("padel", "pickleball", "squash" ...)
  ambiguous   - a name containing it MAY mean something else ("Real Tennis" matches "Camino Real Tennis Center",
                "Beach Tennis" matches "Pacific Beach Tennis Club", "Ricochet" matches a horse ranch). Matches
                on these are kept as weak evidence and never counted as a confirmed venue for the sport.

Edit DISTINCTIVE below (or add aliases to sport_aliases.csv) and re-run:   python ingestion/build_search_terms.py
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

SEEDS = Path("transform/seeds")

# Terms trusted on their own. Everything else is 'ambiguous'.
DISTINCTIVE = {
    "tennis", "pickleball", "padel", "squash", "racquetball", "badminton", "table tennis", "ping pong",
    "platform tennis", "paddle tennis", "pop tennis", "frescobol", "tamburello", "jai alai", "soft tennis",
    "jokari", "smolball", "speedminton", "crossminton", "matkot", "racquet club", "racket club", "pickle ball",
    "paddleball", "touchtennis",
    "club de tenis", "cancha de tenis", "tenis de mesa", "raquetbol", "racquetbol", "raquetball",
    "canchas de tenis", "clubes de tenis", "academia de tenis", "escuela de tenis", "tenis de campo", "tenis de playa",
    "frontenis", "picklebol",   # Spanish (ADR 0034); bare "tenis" also means sneakers, so it stays ambiguous
}

# Extra spellings people use in business names; (term, sport on the sheet)
EXTRA = [("pickle ball", "Pickleball"), ("racquet club", "Tennis"), ("racket club", "Tennis"),
         ("ping pong", "Table Tennis"), ("paddleball", "4-wall Paddleball")]
# Words in the other languages of covered regions (French: QC/NB/ON; Icelandic: IS; Danish: GL; Spanish: MX and the US; Portuguese: BR), written
# the way normalize_name leaves them: accents folded (o for ö), and letters strip_accents cannot fold (ð, þ, æ, ø) turned into a
# space, so "borðtennis" is "bor tennis". All distinctive. Most matter because a compound or phrase would otherwise read as plain
# tennis ("tennis de table", "borðtennis" -> Tennis) or miss ("Tennishöllin" has no standalone "tennis").
LOCAL_TERMS = [
    # French
    ("tennis de table", "Table Tennis"),
    # Icelandic
    ("bor tennis", "Table Tennis"), ("bor tennisdeild", "Table Tennis"), ("bor tennisfelag", "Table Tennis"),
    ("veggtennis", "Squash"), ("skvass", "Squash"), ("skvassfelag", "Squash"),
    ("tennisvollur", "Tennis"), ("tennisvellir", "Tennis"), ("tennishollin", "Tennis"), ("tennishollinni", "Tennis"),
    ("tennisfelag", "Tennis"), ("tennisdeild", "Tennis"), ("tennisklubbur", "Tennis"),
    ("badmintonfelag", "Badminton"), ("badmintondeild", "Badminton"),
    ("padelhollin", "Padel"),
    # Danish / Norwegian / Swedish (Greenland)
    ("bordtennis", "Table Tennis"), ("bordtennisklub", "Table Tennis"),
    ("tennisklub", "Tennis"), ("tennisbane", "Tennis"), ("tennisbaner", "Tennis"), ("tennishal", "Tennis"),
    ("badmintonklub", "Badminton"), ("badmintonhal", "Badminton"), ("squashklub", "Squash"), ("padelklub", "Padel"),
    # Spanish
    ("club de padel", "Padel"), ("canchas de padel", "Padel"), ("club de squash", "Squash"),
    # Portuguese (Brazil, ADR 0071): "tenis de mesa" and "frescobol" are in the Spanish/alias terms already
    ("tenis de praia", "Beach Tennis"), ("arena de beach tennis", "Beach Tennis"), ("arena beach tennis", "Beach Tennis"),
    ("quadra de beach tennis", "Beach Tennis"), ("quadras de beach tennis", "Beach Tennis"),
    ("quadra de tenis", "Tennis"), ("quadras de tenis", "Tennis"), ("clube de tenis", "Tennis"), ("escola de tenis", "Tennis"),
    ("raquetebol", "Racquetball"), ("quadra de raquetebol", "Racquetball"),
    ("pingue pongue", "Table Tennis"), ("quadra de padel", "Padel"), ("clube de padel", "Padel"),
]
DISTINCTIVE |= {t for t, _ in LOCAL_TERMS}

# Generic pelota words do not say which variant a place offers: every Basque Pelota variant on the sheet gets the term (ambiguous, weak evidence only)
PELOTA_TERMS = ["basque pelota", "pelota", "pelota vasca", "pelote basque", "fronton"]


def main() -> None:
    with (SEEDS / "all_racquet.csv").open(encoding="utf-8", newline="") as f:
        sheet = [r["sport"].strip() for r in csv.DictReader(f)]
    terms: dict[str, str] = {}
    for sport in sheet:
        base = re.sub(r"\s*\(.*?\)", "", sport)
        for piece in re.split(r"[/,]", base):
            t = re.sub(r"[^a-z0-9 ]+", " ", piece.lower()).strip()
            t = re.sub(r"\s+", " ", t)
            if len(t) >= 4:
                terms.setdefault(t, sport)
    with (SEEDS / "sport_aliases.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            t = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", r["alias"].lower())).strip()
            if len(t) >= 4 and r["sport"] in sheet:
                terms.setdefault(t, r["sport"])
    for t, s in EXTRA + LOCAL_TERMS:
        if s in sheet:
            terms.setdefault(t, s)

    pairs = set(terms.items())
    for t in PELOTA_TERMS:
        pairs |= {(t, s) for s in sheet if s.startswith("Basque Pelota:")}
    out = SEEDS / "sport_search_terms.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["term", "sport", "reliability"])
        for t, s in sorted(pairs):
            w.writerow([t, s, "distinctive" if t in DISTINCTIVE else "ambiguous"])
    d = sum(1 for t, _ in pairs if t in DISTINCTIVE)
    print(f"Wrote {len(pairs)} search terms ({d} distinctive, {len(pairs) - d} ambiguous) -> {out}")


if __name__ == "__main__":
    main()
