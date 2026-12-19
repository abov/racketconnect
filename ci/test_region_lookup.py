"""Offline test of ingestion/region_lookup.py (ADR 0075): a country id and a state key never get mixed up. Run: python ci/test_region_lookup.py"""
import argparse
import contextlib
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ingestion"))
import region_lookup as rl  # noqa: E402

R = rl.load()


def key(text):
    return rl.resolve(text, R)


def ambiguous(text):
    try:
        rl.resolve(text, R)
    except rl.RegionError as e:
        return "ambiguous" in str(e)
    return False


# the clash that started this: IN is Indiana as a stored key and India as a country id
assert ambiguous("IN") and ambiguous("in"), "bare IN must be refused"
assert key("india") == "IU" and key("IU") == "IU", "India: name or its stored key"
assert key("US-IN") == "IN" and key("us-in") == "IN" and key("indiana") == "IN", "Indiana: prefixed id or name"
assert R["IU"]["kind"] == "country" and R["IN"]["kind"] == "subdivision"
# unique bare codes still work, ids and names of other regions resolve
assert key("CA") == "CA" and key("US-CA") == "CA" and key("california") == "CA"
assert key("CA-BC") == "BC" and key("BC") == "BC" and key("british columbia") == "BC" and key("British-Columbia") == "BC"
assert key("MX") == "MX" and key("mexico") == "MX" and key("BR") == "BR"
assert key("IN-TN") == "TA" and key("tamil nadu") == "TA", "Tamil Nadu: ISO 3166-2 id or name"
# unknown text
for bad in ("zzz", "", "IN-ZZ"):
    try:
        key(bad)
    except rl.RegionError:
        continue
    raise AssertionError(f"{bad!r} should match no region")
# argparse: ambiguity becomes a usage error, a good value becomes the stored key
ap = argparse.ArgumentParser()
ap.add_argument("--region", type=rl.region_arg)
assert ap.parse_args(["--region", "india"]).region == "IU"
try:
    with contextlib.redirect_stderr(io.StringIO()):
        ap.parse_args(["--region", "IN"])
except SystemExit:
    pass
else:
    raise AssertionError("--region IN must exit with a usage error")
# every region answers to its own id, its name and (when unique) its stored key; a country is never reached by a subdivision's id
for k, r in R.items():
    assert ambiguous(r["id"]) or key(r["id"]) == k, (k, "id")
    assert key(r["name"]) == k, (k, "name")
    hits = rl.candidates(k, R)
    assert (len(hits) == 1 and hits[0]["key"] == k) or ambiguous(k), (k, "key")
    if r["kind"] == "subdivision":
        assert key(r["id"]) == k, (k, "a subdivision id has a country prefix and is unique")
print("region_lookup ok")
