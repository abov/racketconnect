"""One-off (ADR 0065 step 5): split transform/seeds/manual_venues.csv into transform/seeds/manual_venues/manual_venues_<region>.csv.
Records are copied byte for byte (quote-aware, multi-line fields kept), in their original order within each region."""
import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import manual_venues_io as mv  # noqa: E402

src = mv.SEEDS / "manual_venues.csv"
t = src.read_text(encoding="utf-8")
assert "\r\n" not in t
header_line, body = t.split("\n", 1)
assert next(csv.reader([header_line])) == mv.HEADER
records, buf, q = [], [], False
for ch in body:
    buf.append(ch)
    if ch == '"':
        q = not q
    elif ch == "\n" and not q:
        records.append("".join(buf)); buf = []
if "".join(buf).strip():
    records.append("".join(buf) + "\n")
out: dict[Path, list[str]] = {}
for rec in records:
    row = next(csv.reader(io.StringIO(rec)))
    assert len(row) == len(mv.HEADER), rec[:80]
    out.setdefault(mv.path_for(row[mv.HEADER.index("region")]), []).append(rec)
mv.folder().mkdir(exist_ok=True)
for p, recs in out.items():
    p.write_text(header_line + "\n" + "".join(recs), encoding="utf-8")
src.unlink()
n = sum(len(r) for r in out.values())
assert n == len(records) == len(mv.rows()), (n, len(records))
print(f"{n} rows into {len(out)} region files")
