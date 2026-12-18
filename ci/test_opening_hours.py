"""Offline test of the posted-hours subset parser and time zones (ingestion/opening_hours.py), plus the browser evaluator via node.
    python ci/test_opening_hours.py"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ingestion"))
from opening_hours import parse, zone_for, parse_days, days_from_osm, days_mask, days_problem

def week(*days):
    return [list(d) for d in days]

DAILY = [[[360, 1320]]] * 7
cases = {
    "Mo-Fr 06:00-22:00; Sa,Su 08:00-20:00; PH off": [[[360, 1320]]] * 5 + [[[480, 1200]]] * 2,
    "24/7": [[[0, 1440]]] * 7,
    "06:00-22:00": DAILY,
    "Mo-Fr 08:00-12:00,14:00-18:00; Su off": [[[480, 720], [840, 1080]]] * 5 + [[], []],
    "Mo-Fr 08:00-12:00, Sa 09:00-12:00": [[[480, 720]]] * 5 + [[[540, 720]], []],
    "Fr 22:00-02:00": [[], [], [], [], [[1320, 1440]], [[0, 120]], []],
    "Mo-Su 18:00-00:00": [[[1080, 1440]]] * 7,
}
for text, want in cases.items():
    assert parse(text) == want, (text, parse(text))
for text in ["dawn-dusk", "sunrise-sunset", "Apr-Oct 08:00-20:00", "Mo-Fr 09:00-17:00; 10:00-12:00", "by appointment", "open", "Mo-Fr 09:00-17:00 \"call\"", "Mo 10:00-10:00", "", None, "PH off", "Mo off"]:
    assert parse(text) is None, text
# Days only (ADR 0053): the venue_days.csv format (strict) and the days of OSM text whose times parse() cannot evaluate (lenient on times only)
MASK = lambda s: days_mask(parse_days(s))
assert MASK("Tu-Su") == 0b1111110 and MASK("Mo-Su") == 127 and MASK("Mo,We,Sa") == 0b0100101 and MASK("Fr-Mo") == 0b1110001 and MASK("Sa, Su") == 0b1100000
for text in ["Mo-Fr 09:00-17:00", "Tu-Su off", "Mon-Fri", "Apr-Oct", "Mo-Fr PH", "daily", "", None, "Mo-Fr;Sa", "Mo-Xx"]:
    assert parse_days(text) is None and days_problem(text), text
assert "venue_hours" in days_problem("Mo-Fr 09:00-17:00") and "season" in days_problem("Apr-Oct")
osm = {
    "sunrise-sunset": 127, "Mo-Fr 07:00-dusk": 0b0011111, "Mo-Su 08:00-sunset": 127, "24/7": 127, "07:00-dusk": 127,
    "Mo-Fr 07:00-21:00; Sa-Su 07:00- 19:00": 127, "Mo-Fr 05:00-07:45,17:30-22:00; Sa-Su 05:00-22:00; SH 05:00-22:00": 127,
    "Mo-Th 05:00-21:00; Fr 05:00-20:00; PH closed; Sa 08:00-19:00; Su 09:00-17:00": 127, "Mo-Sa 09:00-17:00; Sa off": 0b0011111,
    "Mo 06:00-12:00, 16:00-21:00, Tu-Fr 06:00-22:00, Sa-Su 07:00-21:00": 127,
}
for text, want in osm.items():
    got = days_from_osm(text)
    assert got is not None and days_mask(got) == want, (text, got)
for text in ["Apr-Oct Mo-Fr 08:00-20:00", "Mo-Fr 09:00-17:00; 10:00-12:00", 'Mo-Fr 09:00-17:00 "call"', "by appointment", "open", "Mo off", "PH off", "", None,
             "Mo-Fr 09:00-17:00; PH,Mo 10:00-12:00", "Mo[1] 09:00-17:00", "Mo-Fr 09:00-17:99"]:
    assert days_from_osm(text) is None, text
zones = [("CA", 34.0, -118.2, "America/Los_Angeles"), ("AZ", 33.4, -112.0, "America/Phoenix"), ("HI", 21.3, -157.8, "Pacific/Honolulu"),
         ("ID", 43.6, -116.2, "America/Boise"), ("ID", 47.7, -116.8, "America/Los_Angeles"), ("TX", 32.8, -96.8, "America/Chicago"),
         ("TX", 31.8, -106.4, "America/Denver"), ("UT", 40.7, -111.9, "America/Denver"), ("BC", 49.3, -123.1, "America/Vancouver"),
         ("MX", 32.5, -117.0, "America/Tijuana"), ("MX", 29.1, -110.9, "America/Hermosillo"), ("MX", 22.9, -109.9, "America/Mazatlan"), ("OR", 44.0, -116.96, "America/Boise")]
zones += [("BR", -23.55, -46.63, "America/Sao_Paulo"), ("BR", -22.91, -43.21, "America/Sao_Paulo"), ("BR", -15.79, -47.88, "America/Sao_Paulo"),   # Sao Paulo, Rio, Brasilia
          ("BR", -25.55, -54.58, "America/Sao_Paulo"), ("BR", -30.03, -51.23, "America/Sao_Paulo"), ("BR", -16.68, -49.25, "America/Sao_Paulo"),   # Foz do Iguacu, Porto Alegre, Goiania
          ("BR", -2.44, -54.7, "America/Sao_Paulo"), ("BR", -1.46, -48.5, "America/Sao_Paulo"),   # Santarem and Belem (Para is Brasilia time)
          ("BR", -3.12, -60.02, "America/Manaus"), ("BR", -8.76, -63.9, "America/Manaus"), ("BR", 2.82, -60.67, "America/Manaus"),   # Manaus, Porto Velho, Boa Vista
          ("BR", -15.6, -56.1, "America/Cuiaba"), ("BR", -20.47, -54.62, "America/Cuiaba"), ("BR", -22.22, -54.81, "America/Cuiaba"),   # Cuiaba, Campo Grande, Dourados
          ("BR", -20.78, -51.7, "America/Cuiaba"), ("BR", -9.97, -67.81, "America/Rio_Branco"), ("BR", -6.66, -69.87, "America/Rio_Branco"),   # Tres Lagoas, Rio Branco, Eirunepe
          ("BR", -3.85, -32.42, "America/Noronha")]   # Fernando de Noronha
zones += [("CO", 39.74, -104.99, "America/Denver"), ("NY", 40.71, -74.0, "America/New_York"), ("MA", 42.36, -71.06, "America/New_York"),
          ("MN", 44.98, -93.27, "America/Chicago"), ("LA", 29.95, -90.07, "America/Chicago"), ("IS", 64.15, -21.94, "Atlantic/Reykjavik"),
          ("KS", 39.05, -94.6, "America/Chicago"), ("KS", 37.69, -97.34, "America/Chicago"), ("KS", 39.35, -101.71, "America/Denver"),   # Goodland
          ("KS", 37.99, -101.75, "America/Denver"), ("KS", 39.35, -101.05, "America/Chicago"), ("KS", 39.78, -101.8, "America/Chicago"),  # Syracuse; Colby; St. Francis
          ("NE", 41.87, -103.66, "America/Denver"), ("NE", 41.13, -101.72, "America/Denver"), ("NE", 41.12, -100.77, "America/Chicago"),  # Scottsbluff; Ogallala; North Platte
          ("NE", 41.26, -95.94, "America/Chicago"), ("NE", 42.83, -103.0, "America/Denver"), ("NE", 42.87, -100.55, "America/Chicago"),   # Omaha; Chadron; Valentine
          ("SD", 44.08, -103.23, "America/Denver"), ("SD", 44.37, -100.35, "America/Chicago"), ("SD", 44.36, -100.37, "America/Denver"),  # Rapid City; Pierre; Fort Pierre
          ("SD", 43.55, -96.73, "America/Chicago"), ("SD", 45.54, -100.43, "America/Chicago"), ("SD", 43.37, -100.88, "America/Chicago"),  # Sioux Falls; Mobridge; Mission
          ("ND", 46.88, -102.79, "America/Denver"), ("ND", 46.81, -100.78, "America/Chicago"), ("ND", 46.83, -100.89, "America/Chicago"),  # Dickinson; Bismarck; Mandan
          ("ND", 46.18, -103.4, "America/Denver"), ("ND", 48.23, -103.62, "America/Chicago"), ("ND", 46.88, -96.79, "America/Chicago"),   # Bowman; Williston; Fargo
          ("GL", 64.18, -51.72, "America/Nuuk"), ("GL", 76.53, -68.7, "America/Thule"), ("GL", 70.48, -21.97, "America/Scoresbysund")]
for r, y, x, z in zones:
    assert zone_for(r, y, x) == z, (r, y, x, zone_for(r, y, x))
regions = json.loads((ROOT / "ingestion" / "regions.json").read_text(encoding="utf-8"))["regions"]
for r, meta in regions.items():   # every covered region has a zone at its bbox centre, so its venues can get `hs` / day status
    s_, w_, n_, e_ = meta["bbox"]
    assert zone_for(r, (s_ + n_) / 2, (w_ + e_) / 2), f"no time zone for region {r}: add it to zone_for and app/opening-hours.js zoneFor"

js = r"""
const O = require(process.argv[1] + "/app/opening-hours.js"), assert = require("assert");
const wk = (a, b) => [...Array(7)].map(() => [[a, b]]), d = s => new Date(s);
// 2026-07-15 (summer, DST): 20:30Z = 13:30 PDT in LA, 13:30 MST in Phoenix (no DST), 10:30 in Honolulu
const la = ["America/Los_Angeles", wk(660, 1320)], az = ["America/Phoenix", wk(660, 1320)], hi = ["Pacific/Honolulu", wk(660, 1320)];
assert.deepStrictEqual(O.status(la, d("2026-07-15T20:30:00Z")), {open: true, text: "until 10 pm"});
assert.deepStrictEqual(O.status(az, d("2026-07-15T20:30:00Z")), {open: true, text: "until 10 pm"});
assert.strictEqual(O.status(hi, d("2026-07-15T20:30:00Z")).open, false);          // 10:30 am there, opens 11
assert.strictEqual(O.status(la, d("2026-07-16T05:30:00Z")).open, false);          // 22:30 PDT
assert.strictEqual(O.status(la, d("2026-07-16T04:30:00Z")).open, true);           // 21:30 PDT
assert.strictEqual(O.status(la, d("2026-01-15T05:30:00Z")).open, false);          // winter 21:30 PST is open: 05:30Z = 21:30 PST
""".replace('assert.strictEqual(O.status(la, d("2026-01-15T05:30:00Z")).open, false);          // winter 21:30 PST is open: 05:30Z = 21:30 PST', 'assert.strictEqual(O.status(la, d("2026-01-15T05:30:00Z")).open, true);           // winter: 05:30Z = 21:30 PST') + r"""
assert.strictEqual(O.status(["Mars/Base", wk(0, 1440)], new Date()), null);       // unknown zone: no claim
assert.strictEqual(O.status(null, new Date()), null);
const night = ["America/Chicago", [[[0, 120]], [], [], [], [], [], [[1080, 1440]]]];   // Sun 18:00 to Mon 02:00
const s = O.status(night, d("2026-07-20T06:30:00Z"));                              // Sun 01:30 CDT? 06:30Z = Mon 01:30 CDT
assert.strictEqual(s.open, true);
for (const [r, y, x, z] of JSON.parse(process.argv[2])) assert.strictEqual(O.zoneFor(r, y, x), z, `${r} ${y} ${x}`);   // keep in step with zone_for
console.log("opening-hours.js ok");
"""
out = subprocess.run(["node", "-e", js, str(ROOT), json.dumps(zones)], capture_output=True, text=True)
print(out.stdout.strip(), out.stderr.strip())
assert out.returncode == 0
print("opening hours ok")
