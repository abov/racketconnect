// Checks that data/pins.json + data/map.json + data/details.json (ingestion/split_app_data.py) rebuild data/venues.json exactly, through the same
// decoder the map uses (app/venue-data.js), and prints what a phone downloads and parses before the map can show pins.
//   python ingestion/split_app_data.py && node ci/test_split_data.js
// Timing is an estimate, not a field measurement: download at Lighthouse's mobile test speed (1.6 Mbps, 150 ms round trip),
// parse time measured here and multiplied by 4 (Lighthouse's phone CPU slowdown).
const fs = require("fs"), path = require("path"), zlib = require("zlib"), assert = require("assert");
const VenueData = require("../app/venue-data.js");
const dir = path.join(__dirname, "..", "app", "data");
const read = f => fs.readFileSync(path.join(dir, f), "utf8");

const fullText = read("venues.json"), pinsText = read("pins.json"), coreText = read("map.json"), detText = read("details.json");
const full = JSON.parse(fullText);
// pins.json alone: what the first pins draw from (index.html pinProps) must equal what the full venue gives
const early = VenueData.decodePins(JSON.parse(pinsText));
assert.deepStrictEqual(early.sn, full.sports.map(s => s.n), "pins.json sport names");
assert.strictEqual(early.list.length, full.venues.length, "pins.json venue count");
const mainSport = v => v.p.length ? v.p.slice().sort((a, b) => (b[1] || 0) - (a[1] || 0))[0][0] : -1;   // index.html pinFamily's rule
early.list.forEach((e, n) => {
  const v = full.venues[n], at = "pins.json venue " + n + " ";
  assert.strictEqual(e.k, n, at + "k"); assert.strictEqual(e.q, v.q, at + "q"); assert.strictEqual(e.y, v.y, at + "y"); assert.strictEqual(e.x, v.x, at + "x");
  assert.strictEqual(e.s, mainSport(v), at + "main sport");
  assert.strictEqual(!!e.up, !!v.up, at + "up"); assert.strictEqual(!!e.ul, !!v.ul, at + "ul");
  assert.strictEqual(e.ha, v.kd === "w" ? (v.hw.ac || "") : undefined, at + "wall access");
});
const doc = VenueData.decodeCore(JSON.parse(coreText), JSON.parse(pinsText));
for (const k of Object.keys(full)) if (k !== "venues") assert.deepStrictEqual(doc[k], full[k], "map.json lost or changed " + k);
assert.strictEqual(Object.keys(doc).length, Object.keys(full).length, "map.json has extra top-level keys");
// before details: what the pins, list and filters read must already be there
const CORE_KEYS = ["n", "c", "r", "q", "y", "x", "f", "p", "o"];
doc.venues.forEach((v, n) => { for (const k of CORE_KEYS) assert.deepStrictEqual(v[k], full.venues[n][k], "venue " + n + " field " + k); assert.strictEqual(!!v.w, !!full.venues[n].w, "venue " + n + " website flag"); });
VenueData.mergeDetails(doc.venues, JSON.parse(detText));
assert.strictEqual(doc.venues.length, full.venues.length);
doc.venues.forEach((v, n) => assert.deepStrictEqual(v, full.venues[n], "venue " + n + " (" + full.venues[n].i + ") differs after details"));
console.log("pins.json + map.json + details.json rebuild venues.json exactly (" + doc.venues.length + " venues).");

if (process.argv.includes("--measure")) {
  const gz = t => zlib.gzipSync(Buffer.from(t), {level: 6}).length;   // GitHub Pages serves JSON gzipped
  const BPS = 1638.4 * 1000 / 8, RTT = 0.15, CPU = 4;
  const time = (fn, reps = 5) => { fn(); const t = process.hrtime.bigint(); for (let i = 0; i < reps; i++) fn(); return Number(process.hrtime.bigint() - t) / 1e6 / reps; };
  const before = {gz: gz(fullText), ms: time(() => { const d = JSON.parse(fullText); d.venues.forEach(v => v.m = v.p.reduce((a, p) => a | p[2], 0)); })};
  const pinsGz = gz(pinsText);
  const first = {gz: pinsGz, ms: time(() => VenueData.decodePins(JSON.parse(pinsText)))};
  const after = {gz: pinsGz + gz(coreText), ms: time(() => VenueData.decodeCore(JSON.parse(coreText), JSON.parse(pinsText)).venues.forEach(v => v.m = v.p.reduce((a, p) => a | p[2], 0)))};
  const kb = b => Math.round(b / 1000) + " KB", s = x => x.toFixed(1) + " s";
  for (const [name, r] of [["before: venues.json", before], ["pins:   pins.json", first], ["list:   + map.json", after]])
    console.log(name + "  " + kb(r.gz) + " gzip, download ~" + s(RTT + r.gz / BPS) + ", parse ~" + s(r.ms * CPU / 1000) + " (phone estimate)");
  console.log("later:  details.json " + kb(gz(detText)) + " gzip, fetched after the map shows or when a place is opened");
  // Budget (docs/scale.md "Map payload"): every pin, the list, search and the filters run on the whole pins.json + map.json in the browser.
  // Past WARN it is time to plan vector tiles (PMTiles) or per-region files; past FAIL phones wait too long, so CI stops.
  // pins.json has its own budget: it is all an unfiltered map waits for before the first pins.
  const budgets = [["pins.json", first.gz, 0.5e6, 1e6], ["pins.json + map.json", after.gz, 1.5e6, 3e6]];
  let failed = false;
  for (const [name, size, WARN, FAIL] of budgets) {
    const msg = name + " is " + kb(size) + " gzip for " + doc.venues.length + " venues (~" + kb(size / doc.venues.length * 1000) + " per 1k venues; warn " + kb(WARN) + ", fail " + kb(FAIL) + "): see docs/scale.md, Map payload";
    if (size > FAIL) { console.log("::error::" + msg); failed = true; }
    else if (size > WARN) console.log("::warning::" + msg); else console.log("budget: " + msg);
  }
  if (failed) process.exit(1);
}
