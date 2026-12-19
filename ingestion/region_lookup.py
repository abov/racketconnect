"""Find a region without mixing up a country and a state (ADR 0075, 0076).

Two kinds of region live in ingestion/regions.json:
  country region      a whole country: id = ISO 3166-1 alpha-2 (IN India, BR Brazil, MX Mexico, IS Iceland)
  subdivision region  a state, province, territory or union territory: id = ISO 3166-2 with the country prefix (US-IN Indiana, CA-BC British Columbia, IN-TN Tamil Nadu, BR-MG Minas Gerais)
The stored `region` key (seeds, raw files, venues.json) is a grandfathered two-letter alias and can clash with another region's id:
the key IN is Indiana, the id IN is India (India's stored key is IU). A bare code that two regions answer to is therefore refused, never guessed.

    python ingestion/region_lookup.py find india          # India: country region, id IN, stored key IU
    python ingestion/region_lookup.py find IN              # ambiguous: lists India and Indiana, tells you what to write
    python ingestion/region_lookup.py find "tamil nadu"    # Tamil Nadu: subdivision region, id IN-TN, stored key TA
    python ingestion/region_lookup.py list --kind country  # every country region (--kind subdivision, --country US)

In scripts: `type=region_arg` on an argparse `--region` returns the stored key, or exits with the ambiguity message;
`resolve(text)` does the same for a string and raises RegionError."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

CONFIG = Path(__file__).resolve().parent / "regions.json"
KIND_LABEL = {"country": "country region", "subdivision": "state/province/territory region"}


class RegionError(ValueError):
    """The text names no region, or names two (a country id that is also another region's stored key)."""


def load(path: Path = CONFIG) -> dict[str, dict]:
    """stored key -> entry (regions.json), each entry carrying its `key`."""
    return {k: {**v, "key": k} for k, v in json.loads(path.read_text(encoding="utf-8"))["regions"].items()}


def _norm_name(text: str) -> str:
    return re.sub(r"[\s\-]+", "_", text.strip().lower().replace("'", "")).strip("_")


def describe(r: dict) -> str:
    """One line: 'India: country region, id IN, stored key IU' (defer = not in the default extracts)."""
    return f"{r['name'].replace('_', ' ').title()}: {KIND_LABEL[r['kind']]}, id {r['id']}, stored key {r['key']}" + (" (deferred)" if r.get("defer") else "")


def candidates(text: str, regions: dict[str, dict] | None = None) -> list[dict]:
    """Every region the text names exactly: by id (IN, US-IN, in-tn), by stored key (IU, QC) or by name (india, 'new york').
    A bare two-letter code is matched against both id and stored key, so IN returns India and Indiana."""
    regions = regions if regions is not None else load()
    t = text.strip()
    up = t.upper().replace("_", "-")
    found: dict[str, dict] = {}
    for key, r in regions.items():
        if up == r["id"].upper() or up == key.upper() or _norm_name(t) == r["name"]:
            found[key] = r
    return list(found.values())


def resolve(text: str, regions: dict[str, dict] | None = None) -> str:
    """The stored key of the one region the text names. Raises RegionError when it names none or more than one."""
    regions = regions if regions is not None else load()
    hits = candidates(text, regions)
    if len(hits) == 1:
        return hits[0]["key"]
    if not hits:
        n = _norm_name(text)
        near = [r for r in regions.values() if n and n in r["name"]]
        hint = f" Did you mean {', '.join(_short(r) for r in near[:6])}?" if near else " Try: python ingestion/region_lookup.py find <text>"
        raise RegionError(f"no region matches {text!r}.{hint}")
    raise RegionError(f"{text!r} is ambiguous: {'; '.join(describe(r) for r in hits)}. "
                      "Write the name (india), the id with its country prefix for a state or province (US-IN), or a stored key that is unique (IU).")


def _short(r: dict) -> str:
    return f"{r['name'].replace('_', ' ')} ({r['id']})"


def region_arg(text: str) -> str:
    """argparse `type=`: text -> stored region key, or a clean usage error."""
    try:
        return resolve(text)
    except RegionError as e:
        raise argparse.ArgumentTypeError(str(e)) from None


def _cmd_find(a) -> int:
    regions = load()
    hits = candidates(a.text, regions)
    if not hits:   # no exact match: any region whose name contains the text
        n = _norm_name(a.text)
        hits = [r for r in regions.values() if n and n in r["name"]]
    for r in hits:
        print(describe(r))
    if not hits:
        print(f"no region matches {a.text!r}", file=sys.stderr)
        return 1
    if len(candidates(a.text, regions)) > 1:
        print(f"{a.text!r} is ambiguous as a bare code: write the id (US-IN for the state) or the name.", file=sys.stderr)
    return 0


def _cmd_list(a) -> int:
    for r in load().values():
        if a.kind and r["kind"] != a.kind:
            continue
        if a.country and (r["id"] if r["kind"] == "country" else r["id"].split("-")[0]) != a.country.upper():
            continue
        print(f"{r['id']:<6} {r['kind']:<11} key {r['key']:<3} {r['name']}{' (deferred)' if r.get('defer') else ''}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find", help="regions a code, id or name points at; says when a bare code is ambiguous")
    f.add_argument("text")
    f.set_defaults(fn=_cmd_find)
    ls = sub.add_parser("list", help="every region: id, kind, stored key, name")
    ls.add_argument("--kind", choices=["country", "subdivision"])
    ls.add_argument("--country", help="only regions of this country: its country region and its states/provinces (US, CA, IN, ...)")
    ls.set_defaults(fn=_cmd_list)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
