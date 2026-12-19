"""Build app/i18n/sports/<lang>.json from transform/seeds/sport_translations.csv (ADR 0072 item 3).

{ "<English sport name>": {"n": display name, "d": blurb} }. The sheet (all_racquet.csv) stays the English source;
a sport with no row here shows its English name and blurb. Run after editing the seed; `--check` fails when the files are stale.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "transform" / "seeds" / "sport_translations.csv"
OUT = ROOT / "app" / "i18n" / "sports"


def build() -> dict:
    out: dict = {}
    with SEED.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["lang"].strip(), {})[r["sport"].strip()] = {"n": r["name"].strip(), "d": r["blurb"].strip()}
    return out


def render(d: dict) -> str:
    return json.dumps(d, ensure_ascii=False, indent=0, sort_keys=True) + "\n"


def main() -> int:
    docs = build()
    bad = 0
    for lang, d in docs.items():
        path, text = OUT / f"{lang}.json", render(d)
        if "--check" in sys.argv:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                print(f"STALE: {path.relative_to(ROOT)}: run python ingestion/build_sport_i18n.py")
                bad = 1
        else:
            OUT.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)} ({len(d)} sports)")
    return bad


if __name__ == "__main__":
    sys.exit(main())
