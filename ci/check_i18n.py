"""UI string catalog check (ADR 0072).

FAIL: an English key used in app/ code (data-i18n="...", data-i18n-attr="attr:key", t("key")) but missing from
app/i18n/en.json; an en.json key used nowhere; I18n AVAILABLE in app/i18n.js not equal to the catalog files.
WARN (exit 0, pt-BR gaps included): a key missing from another language's catalog, or a key only in that catalog.
Run: python ci/check_i18n.py
"""
import json
import subprocess
import re
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ingestion"))
import build_sport_i18n  # noqa: E402
SKIP = {"i18n.js"}  # the helper's own doc comments mention data-i18n; its own t("lang.*") calls are read below


def en_scope_keys():
    """scope.<id>.<field> and kind.<group> keys come from app/scope.js (labels, short names, notes, kind chips); ci/test_i18n.js checks their English text."""
    out = subprocess.check_output(["node", "-e", 'const S=require(process.argv[1]);const o=[];for(const [a,t] of Object.entries(S.TREE)){if(a==="watch")continue;const add=(id,n)=>{for(const f of ["label","short","note"])if(n[f])o.push("scope."+id+"."+f)};add(a,t);for(const [b,n] of Object.entries(t.opts||{}))add(a+"."+b,n)}for(const k of Object.keys(S.JOIN_KINDS))o.push("kind."+k);console.log(JSON.stringify(o))', str(APP / "scope.js")])
    return json.loads(out)


def used_keys():
    keys = {}
    for f in sorted(list(APP.glob("*.html")) + list(APP.glob("*.js"))):
        if f.name in SKIP:
            continue
        s = f.read_text(encoding="utf-8")
        found = re.findall(r'data-i18n="([^"]+)"', s)
        for spec in re.findall(r'data-i18n-attr="([^"]+)"', s):
            found += [p.split(":", 1)[1] for p in spec.split(";") if ":" in p]
        found += re.findall(r'\b(?:I18n\.t|tr|tsent|trParts)\(\s*["\']([\w.\-]+)["\']', s)
        for k in found:
            keys.setdefault(k, f.name)
    for k in en_scope_keys():
        keys.setdefault(k, "scope.js")
    for k in re.findall(r'\bt\(\s*"(lang\.[\w.\-]+)"', (APP / "i18n.js").read_text(encoding="utf-8")):
        keys.setdefault(k, "i18n.js")
    return keys


def sport_errors():
    """Sport names and blurbs (ADR 0072 item 3): app/i18n/sports/<lang>.json equals the seed, every sport exists in the sheet seed,
    every sport with an English blurb has a translation, none is blank or over 200 characters."""
    import csv
    root = APP.parent
    errs = []
    sheet = {r["sport"].strip(): r["blurb"].strip() for r in csv.DictReader((root / "transform/seeds/all_racquet.csv").open(encoding="utf-8"))}
    if subprocess.call([sys.executable, str(root / "ingestion/build_sport_i18n.py"), "--check"]):
        errs.append("app/i18n/sports/*.json is stale against sport_translations.csv")
    for lang, d in build_sport_i18n.build().items():
        for sport, e in d.items():
            if sport not in sheet:
                errs.append(f"sport_translations {lang}: {sport} is not in all_racquet.csv")
            if not e["n"] or not e["d"] or len(e["d"]) > 200:
                errs.append(f"sport_translations {lang}: {sport} has a blank name/blurb or a blurb over 200 characters")
        for sport, blurb in sheet.items():
            if blurb and sport not in d:
                errs.append(f"sport_translations {lang}: no translation for {sport} (English shows)")
    return errs


def main():
    errors, warns = [], []
    en = json.loads((APP / "i18n" / "en.json").read_text(encoding="utf-8"))
    used = used_keys()
    for k, f in sorted(used.items()):
        if k not in en:
            errors.append(f"key used in {f} but missing from en.json: {k}")
    for k in sorted(en):
        if k not in used:
            errors.append(f"en.json key used nowhere: {k}")
    langs = sorted(p.stem for p in (APP / "i18n").glob("*.json") if p.stem != "en")
    m = re.search(r"var AVAILABLE = \[([^\]]*)\]", (APP / "i18n.js").read_text(encoding="utf-8"))
    avail = sorted(re.findall(r'"([^"]+)"', m.group(1))) if m else None
    if avail != langs:
        errors.append(f"AVAILABLE in app/i18n.js {avail} differs from catalog files {langs}")
    for lang in langs:
        c = json.loads((APP / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))
        miss = sorted(set(en) - set(c))
        extra = sorted(set(c) - set(en))
        if miss:
            warns.append(f"{lang}: {len(miss)} keys missing (English shown): {', '.join(miss[:5])}{' ...' if len(miss) > 5 else ''}")
        for k in sorted(set(en) & set(c)):
            if sorted(re.findall(r"\{\w+\}", en[k])) != sorted(re.findall(r"\{\w+\}", c[k])):
                errors.append(f"{lang}: placeholders differ from English in {k}")
        if extra:
            warns.append(f"{lang}: {len(extra)} keys not in en.json: {', '.join(extra[:5])}")
    errors += sport_errors()
    for w in warns:
        print("WARN", w)
    for e in errors:
        print("FAIL", e)
    print(f"check_i18n: {len(en)} English keys, {len(langs)} other languages, {len(errors)} errors, {len(warns)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
