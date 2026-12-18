// Offline test for app/i18n.js and every converted surface (About, map key, honesty labels, filter labels, start page) (ADR 0072): `node ci/test_i18n.js`.
// The English catalog must equal the literal English text left in app/index.html (byte for byte), so converting
// a surface cannot change what English visitors read. Also covers t(): fallback, {name} substitution.
const fs = require("fs"), path = require("path"), assert = require("assert");
const app = path.join(__dirname, "..", "app");
const en = JSON.parse(fs.readFileSync(path.join(app, "i18n", "en.json"), "utf8"));
const html = ["index.html", "start.html"].map(f => fs.readFileSync(path.join(app, f), "utf8")).join("\n");   // every converted page
let n = 0;
// 1. Static markup, whole page: every element with data-i18n carries exactly the English text of its catalog entry.
for (const m of html.matchAll(/<(\w+)[^>]*\sdata-i18n="([^"]+)"[^>]*>([^<]*)<\/\1>/g)) {
  assert.ok(m[2] in en, "key missing from en.json: " + m[2]);
  assert.strictEqual(en[m[2]], m[3], "English text differs for " + m[2]);
  n++;
}
// 2. Every data-i18n-attr pair: the literal attribute in the same tag equals the catalog entry.
for (const m of html.matchAll(/<\w+[^>]*>/g)) {
  const am = m[0].match(/data-i18n-attr="([^"]+)"/);
  if (!am) continue;
  for (const kv of am[1].split(";")) {
    const [a, k] = kv.split(":");
    const lit = m[0].match(new RegExp("\\s" + a + '="([^"]*)"'));
    assert.ok(lit, "attribute " + a + " missing next to data-i18n-attr: " + m[0].slice(0, 80));
    assert.strictEqual(lit[1], en[k], "attribute " + a + " differs for " + k);
    n++;
  }
}
assert.ok(n >= 60, "converted elements: " + n);
// 3. Strings built in JS (honesty labels, filter labels): t() output must equal the old English literal, byte for byte.
const I0 = require(path.join(app, "i18n.js"));
I0._set(en, {}, "en");
global.I18n = I0;
const OLD = {
  QNAME: {c: "Name confirmed", p: "Listed business", i: "Name guessed from nearby park or school", u: "No name known"},
  QTIP: {c: "The name comes from a source that names this place.", p: "Listed in a business places directory.", i: "Inferred: the name is a guess from the park or school the courts sit inside, not confirmed.", u: "Courts are mapped but no name is known."},
  QSHORT: {c: "Name confirmed", p: "Listed business", i: "Name guessed", u: "No name"},
  CONFIRM: {v: "Confirmed in person", o: "Stated by the operator", r: "Reported, not independently confirmed"},
  EXPERIENCE_WHO: {guests: "Hotel guests only", anyone: "Open to non-guests", booking: "Open by booking"},
  WALL_CONF: {reported: "Reported by a player, not independently verified", official: "Confirmed from an official source", tagged: "From OpenStreetMap tags", inferred: "Inferred"},
  WALL_ACCESS_LABEL: {public: "Public", customers: "Customers only", private: "Private, not open to walk-up use", members: "Members only"},
  WALL_LINK_CONF: {tagged: "from OpenStreetMap tags, not checked", inferred: "inferred", reported: "reported, not verified", official: "official source"},
  FLABEL: {indoor: "Indoor", outdoor: "Outdoor", public: "Public", members: "Private / members", opennow: "Open now", atwhen: "Open at a time", sand: "Sand / beach", clay: "Clay", grass: "Grass", hard: "Hard", lit: "Lit (tagged)", litinf: "Lit (inferred, indoor)", unlit: "Unlit (tagged)", litunk: "Lights not stated", free: "Free", paid: "Paid", feeunk: "Cost not stated", web: "Has website", named: "Named only", likelyL: "Likely lessons (inferred)", setunk: "Indoor/outdoor not stated"},
};
for (const [name, old] of Object.entries(OLD)) {
  const m = html.match(new RegExp("const " + name + " = (\\{.*?\\});\\n"));
  assert.ok(m, "map not found in index.html: " + name);
  const got = eval("(" + m[1] + ")");
  assert.deepStrictEqual(Object.keys(got), Object.keys(old), "keys differ: " + name);
  for (const k of Object.keys(old)) { assert.strictEqual(got[k], old[k], name + "." + k); n++; }
}
// 4. Inline I18n.t("key", {vars}) calls: the English output equals the old sentence.
const T = [
  ["badge.noaccess", null, "Public access not confirmed"],
  ["event.litinf", null, "Likely lit (inferred: events are usually lit; check the event page)"],
  ["litinf.short", null, "Likely lit (inferred)"],
  ["soon.line.lead", null, "Not open yet; not confirmed by the club"],
  ["soon.line.club", null, "Not open yet, per the club"],
  ["soon.more.lead", {when: "2026-12-01"}, "Not open yet, and not confirmed by the club's own page: a directory or press listing (checked 2026-12-01) says it is coming. The location is approximate and the court count, address and date may change or never happen."],
  ["soon.more.club", {when: "recently"}, "Not open yet. The club's own page (checked recently) says it is coming; court counts, address and opening date can change, and the pin may be approximate. Check the club before you go."],
  ["start.sport.any", null, "Any sport"], ["start.sport.more", null, "More sports"], ["start.sport.none", null, "No sport by that name yet."],
  ["start.n.place", {n: "1"}, "1 place"], ["start.n.places", {n: "1,204"}, "1,204 places"], ["start.n.noplaces", null, "no places yet"],
  ["start.sport.picked", {name: "Padel"}, "Padel picked."],
  ["start.loc.finding", null, "Finding you…"], ["start.loc.using", null, "Using your location"],
  ["start.loc.blocked", null, "Location is off or blocked. Type a city, ZIP or venue name instead."],
  ["start.place.none", {q: "Xyz"}, "No city, ZIP, venue, state or country called \u201cXyz\u201d is on the map yet. Search by city, ZIP, venue, state or country name. Covered: parts of the US, Canada, Mexico, Brazil and Iceland."],
  ["start.ask.nofind", {q: "Fresno"}, "We couldn't find Fresno. Pick a city or ZIP from the list, or use your location."],
  ["start.view.h", {sport: "Padel"}, "Closest Padel venue"],
  ["start.view.sub", {sport: "Padel"}, "Tell us where you are. We open the nearest venue we list for Padel."],
  ["start.view.open", {sport: "Padel"}, "Open the closest Padel venue"],
  ["start.mi.within", {mi: 25, place: "you"}, "Within 25 mi of you"], ["start.mi.anyfrom", {place: "Fresno, CA"}, "Any distance from Fresno, CA"],
  ["start.apps.h.sport", {sports: "Tennis or Padel"}, "Apps that match Tennis or Padel players"], ["start.apps.h", null, "Apps that match players"],
  ["start.apps.read", {when: "2026-12-01"}, "read 2026-12-01"],
  ["start.closest.none", {sport: "Padel"}, "No venue listed yet for Padel."],
  ["start.closest.list", {sport: "Padel", place: "Fresno"}, "Closest Padel near Fresno:"],
  ["start.mi.n", {n: 3}, "3 mi"], ["start.showmap", null, "Show the map"],
  ["start.head.book", null, "Which sport, and where?"], ["start.head.players", null, "Which sport do you want to find a player for?"],
];
for (const [k, v, old] of T) { assert.strictEqual(I0.t(k, v || undefined), old, k); n++; }
assert.strictEqual(I0.t("soon.line.club") + " " + I0.t("soon.checked", {when: "2026-12-01"}), "Not open yet, per the club (checked 2026-12-01)");
// English must be loaded before the first JS-built string (2026-12-18: popups showed raw keys until i18n.js read en.json itself).
assert.ok(/open\("GET", "i18n\/en\.json", false\)/.test(fs.readFileSync(path.join(app, "i18n.js"), "utf8")), "i18n.js must read en.json synchronously");
const I = require(path.join(app, "i18n.js"));
I._set({ "a.b": "Hello {name}, {n} left", only_en: "English only" }, { "a.b": "Olá {name}, faltam {n}" }, "pt-BR");
assert.strictEqual(I.t("a.b", { name: "Ana", n: 3 }), "Olá Ana, faltam 3");
assert.strictEqual(I.t("only_en"), "English only");        // missing in the language: English
assert.strictEqual(I.t("nope.key"), "nope.key");            // missing everywhere: the key, visible
assert.strictEqual(I.t("a.b", { name: "Ana" }), "Olá Ana, faltam {n}");
assert.strictEqual(I.pick("pt-BR"), "");                    // nothing available yet: stays English
console.log("test_i18n ok: " + n + " elements match en.json");
