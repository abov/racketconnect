// Offline test for app/i18n.js and every converted surface (About, map key, honesty labels, filter labels) (ADR 0072): `node ci/test_i18n.js`.
// The English catalog must equal the literal English text left in app/index.html (byte for byte), so converting
// a surface cannot change what English visitors read. Also covers t(): fallback, {name} substitution.
const fs = require("fs"), path = require("path"), assert = require("assert");
const app = path.join(__dirname, "..", "app");
const en = JSON.parse(fs.readFileSync(path.join(app, "i18n", "en.json"), "utf8"));
const html = fs.readFileSync(path.join(app, "index.html"), "utf8");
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
];
for (const [k, v, old] of T) { assert.strictEqual(I0.t(k, v || undefined), old, k); n++; }
assert.strictEqual(I0.t("soon.line.club") + " " + I0.t("soon.checked", {when: "2026-12-01"}), "Not open yet, per the club (checked 2026-12-01)");
// 5. start.html (whole page) and tr("key", "English default") call sites in both pages: defaults and static text equal en.json.
for (const f of ["index.html", "start.html"]) {
  const h = fs.readFileSync(path.join(app, f), "utf8");
  if (f === "start.html") {
    for (const m of h.matchAll(/<(\w+)[^>]*\sdata-i18n="([^"]+)"[^>]*>([^<]*)<\/\1>/g)) {
      assert.ok(m[2] in en, f + ": key missing from en.json: " + m[2]);
      assert.strictEqual(en[m[2]], m[3], f + ": English text differs for " + m[2]);
      n++;
    }
    for (const m of h.matchAll(/<\w+[^>]*>/g)) {
      const am = m[0].match(/data-i18n-attr="([^"]+)"/);
      if (!am) continue;
      for (const kv of am[1].split(";")) {
        const [a, k] = kv.split(":");
        const lit = m[0].match(new RegExp("\\s" + a + '="([^"]*)"'));
        assert.ok(lit, f + ": attribute " + a + " missing: " + m[0].slice(0, 80));
        assert.strictEqual(lit[1], en[k], f + ": attribute " + a + " differs for " + k);
        n++;
      }
    }
  }
  for (const m of h.matchAll(/\b(?:tr|tsent|trParts)\("([\w.\-]+)",\s*("(?:[^"\\]|\\.)*")/g)) {
    assert.ok(m[1] in en, f + ": key missing from en.json: " + m[1]);
    assert.strictEqual(en[m[1]], JSON.parse(m[2]), f + ": English default differs for " + m[1]);
    n++;
  }
}
// 6. start.html button sentences (zeroLines, showText): the I18n versions give the same English as the frozen old ones, over a matrix of states
//    (fixture ci/fixtures/start_sentences_old.js). A line is [before, name, after]; with no name it is compared as one string.
{
  const grab = (src, re) => { const m = src.match(re); assert.ok(m, "not found: " + re); return m[0]; };
  const startHtml = fs.readFileSync(path.join(app, "start.html"), "utf8"), oldSrc = fs.readFileSync(path.join(__dirname, "fixtures", "start_sentences_old.js"), "utf8");
  const newSrc = grab(startHtml, /^const NAMEMARK[^\n]*\n/m) + grab(startHtml, /^function tsent\([\s\S]*?\n\}\n/m) + grab(startHtml, /^function zeroLines\(z, sp\) \{[\s\S]*?\n\}\n/m) + grab(startHtml, /^function showText\(c, z\) \{[\s\S]*?\n\}\n/m);
  const SC = {"set.book": {label: "Find a court", short: "courts"}, "set.players": {label: "Find people"}, spectate: {label: "Watch a match", short: "events"}, join: {label: "Join in", short: "things to join"}, "practice.wall": {label: "Solo: find hitting walls", short: "hitting walls"}, experiences: {label: "Experiences"}, "practice.group": {label: "Group lessons", short: "group lessons"}};
  const MODE = {spectate: "watch", experiences: "experiences"}, norm = ls => ls.map(l => l[1] === "" ? [l[0] + l[2]] : l);
  I0._set(en, {}, "en");
  let cases = 0;
  for (const sc of Object.keys(SC)) for (const mi of [0, 25]) for (const ex of [true, false]) for (const sport of ["", "padel "]) for (const nn of [0, 1, 5, 1234]) for (const apps of [0, 1, 3]) for (const kind of ["wide", "all", "venue", "none"]) for (const narrowed of [false, true]) for (const view of [null, {sport: "Padel"}]) for (const wide of [0, 50]) {
    const env = "const tr=(k,d,v)=>I18n.t(k,v,d);const scopeNow=()=>" + JSON.stringify(sc) + ",mode=()=>" + JSON.stringify(MODE[sc] || "play") + ",miNow=()=>" + mi + ",exact=()=>" + ex + ",view=" + JSON.stringify(view) + ",Scope={find:s=>(" + JSON.stringify(SC) + ")[s]},has=()=>true,wall=()=>false,A={s:[]},peopleFor=()=>({apps:" + apps + "});";
    const mk = src => new Function("I18n", env + src + "\nreturn {zeroLines,showText};")(I0);
    const o = mk(oldSrc), w = mk(newSrc), z = {k: kind, n: nn, mi: kind === "wide" ? wide : kind === "venue" ? 12 : 0, v: {n: "Padel Club"}, narrowed}, c = {n: nn}, zz = kind === "none" && nn === 0 && apps === 0 ? null : z;
    const label = [sc, mi, ex, sport, nn, apps, kind, narrowed, !!view, wide].join("|");
    assert.deepStrictEqual(norm(w.zeroLines(z, sport)), norm(o.zeroLines(z, sport)), "zeroLines " + label);
    assert.strictEqual(w.showText(c, zz), o.showText(c, zz), "showText(z) " + label);
    assert.strictEqual(w.showText(c, null), o.showText(c, null), "showText " + label);
    cases += 3;
  }
  console.log("test_i18n: start.html sentences identical to the old English in " + cases + " checks");
}
// 7. scope.js labels, short names, notes and kind chips: en.json equals scope.js, and find() with a translator returns the catalog text.
{
  const S = require(path.join(app, "scope.js")), want = {};
  for (const [a, top] of Object.entries(S.TREE)) { if (a === "watch") continue; const add = (id, nd) => { for (const f of ["label", "short", "note"]) if (nd[f]) want["scope." + id + "." + f] = nd[f]; }; add(a, top); for (const [b, nd] of Object.entries(top.opts || {})) add(a + "." + b, nd); }
  for (const [k, g] of Object.entries(S.JOIN_KINDS)) want["kind." + k] = g.label;
  for (const [k, v] of Object.entries(want)) { assert.strictEqual(en[k], v, "scope.js English differs for " + k); n++; }
  assert.deepStrictEqual(Object.keys(en).filter(k => /^(scope|kind)\./.test(k)).sort(), Object.keys(want).sort(), "en.json scope/kind keys differ from scope.js");
  const pt = JSON.parse(fs.readFileSync(path.join(app, "i18n", "pt-BR.json"), "utf8"));
  S.translate = (k, d) => pt[k] || d;
  assert.strictEqual(S.find("practice.wall").label, pt["scope.practice.wall.label"]);
  assert.strictEqual(S.find("watch").short, pt["scope.spectate.short"]);   // the alias reads the same text
  assert.strictEqual(S.kindLabel("open"), pt["kind.open"]);
  S.translate = (k, d) => d;
  assert.strictEqual(S.find("practice.wall").label, "Solo: find hitting walls");
}
// 8. Country names (start.html cname): English keeps the literals; Intl.DisplayNames("en") agrees with them, so a browser fallback cannot change English.
{
  const h = fs.readFileSync(path.join(app, "start.html"), "utf8");
  const lit = eval("(" + h.match(/const COUNTRIES = (\{.*?\});/)[1] + ")");
  Object.assign(lit, {US: "United States", CA: "Canada"});
  const dn = new Intl.DisplayNames(["en"], {type: "region", fallback: "none"});
  for (const [c, name] of Object.entries(lit)) { assert.strictEqual(dn.of(c), name, "country " + c); n++; }
  assert.ok(new Intl.DisplayNames(["pt-BR"], {type: "region", fallback: "none"}).of("CA"), "pt-BR country name"); n++;
  assert.ok(/const cname = \(c, en\) => \{ if \(I18n\.lang\(\) === "en"\) return en;/.test(h), "cname returns the English literal for en"); n++;
}
// 9. Distance text (miText, used by distLabel and the guide's miLabel) and the guide shop line: same English as the frozen old code; pt-BR gets the decimal comma.
{
  const src = html.match(/function miText\(mi\) \{.*\}(?=   \/\/)/)[0];
  const mk = () => new Function("tr", "I18n", src + "return miText;")((k, d, v) => I0.t(k, v, d), I0);
  const oldLabel = m => m < 10 ? m.toFixed(1) + " mi" : Math.round(m) + " mi", oldDist = mi => mi < 0.1 ? "<0.1 mi" : (mi < 10 ? mi.toFixed(1) : Math.round(mi)) + " mi";
  I0._set(en, {}, "en");
  const mt = mk();
  for (const m of [0, 0.04, 0.0999, 0.1, 0.25, 1, 9.949, 9.95, 9.96, 9.999, 10, 10.4, 10.5, 99.5, 1234.5, 12345]) {
    assert.strictEqual(mt(m), oldDist(m), "distLabel " + m);
    if (m >= 0.1) assert.strictEqual(mt(m), oldLabel(m), "miLabel " + m);
    n++;
  }
  const pt = JSON.parse(fs.readFileSync(path.join(app, "i18n", "pt-BR.json"), "utf8"));
  I0._set(en, pt, "pt-BR");
  assert.strictEqual(mk()(2.5), "2,5 mi"); assert.strictEqual(mk()(1234.5), "1235 mi");
  I0._set(en, {}, "en");
  const g = {c: "Austin", d: "Racket specialist", vo: "2026-11-02"};
  assert.strictEqual(I0.t("g.shop", {c: g.c, d: "3.2 mi from the map centre", kind: en["g.kind.both"], desc: g.d, read: I0.t("g.read", {d: g.vo})}, en["g.shop"]),
    " (" + g.c + ", 3.2 mi from the map centre): " + en["g.kind.both"] + ". " + g.d + ". " + "Read " + g.vo + "."); n++;
  assert.strictEqual(I0.t("sf.howstart", {sport: "Padel"}), "How to start Padel"); n++;
  assert.ok(/text: tr\("sf\.howstart", "How to start \{sport\}"/.test(html), "How-to-start button uses the catalog"); n++;
}
// 10. Tables and sentences converted 2026-12-19 (event/experience/social labels, popup, setting and cost lines): English output equals the old literals.
{
  global.tr = (k, d, v) => I0.t(k, v, d);
  const OLD2 = {
    SRC: {o: "OpenStreetMap", p: "Places directory", b: "OpenStreetMap + places directory", m: "Hand-curated"},
    ACTION: {league: "League", tournament: "Tournament", clinic: "Clinic", private_lesson: "Private lessons", group_class: "Group classes", open_play: "Open play", drop_in: "Drop-in", social_event: "Social event", court_booking: "Court booking", club_page: "Club page", social: "Social media"},
    FORMAT: {in_person_ticketed: "Tickets required", in_person_free: "Free to watch", in_person_unconfirmed: "Check ticket access", watch_party: "Watch party", dome_screening: "Dome screening", broadcast_only: "Broadcast only"},
    LEVEL: {pro: "Pro", college: "College", amateur: "Amateur", junior: "Junior", exhibition: "Exhibition"},
    EXPERIENCE_KIND: {resort: "Resort", camp: "Camp", academy: "Academy", tour: "Tour"},
    SOCIAL_KIND: {social_night: "Social night", open_play: "Open play", mixer: "Mixer", club_night: "Club night", match_play: "Match play", meetup: "Meetup", league: "League"},
    SOCIAL_AGE: {all_ages: "All ages", juniors: "Juniors", "18_plus": "18+", "21_plus": "21+", "40_plus": "40+", "45_plus": "45+", "50_plus": "50+", "55_plus": "55+", "60_plus": "60+", "65_plus": "65+"},
    SOCIAL_AUD: {women: "Women's session", men: "Men's night", mixed: "Mixed"},
    SOCIAL_SRC: {official_site: "Found on the organizer's own site", instagram: "Found on the organizer's Instagram", partiful: "Found on a public Partiful page", meetup: "Found on a public Meetup page", whatsapp: "Found on a public WhatsApp link", email: "Found on an organizer email", owner_report: "Found on a player report"},
    WALL_TYPE: {one_wall: "One-wall", three_wall: "Three-wall", backboard: "Backboard", fronton: "Frontón", other: "Wall"},
    WALL_LINK_TYPE: {one_wall: "one-wall", three_wall: "three-wall", backboard: "backboard", fronton: "fronton", other: "handball-type"},
  };
  for (const [name, old] of Object.entries(OLD2)) {
    const m = html.match(new RegExp("const " + name + " = (\\{[\\s\\S]*?\\});\\n"));
    assert.ok(m, "table not found: " + name);
    assert.deepStrictEqual(eval("(" + m[1] + ")"), old, name); n++;
  }
  // [key, vars, the sentence as the old code built it]
  const S8 = [
    ["ev.venuetba", {c: "Miami"}, "Miami" + " · venue TBA (pin shows the city)"],
    ["xs.range", {a: "Jan 5", b: "Jan 9", y: "2027"}, "Jan 5" + " to " + "Jan 9" + ", " + "2027"],
    ["xs.one", {a: "Jan 5", y: "2027"}, "Jan 5" + ", " + "2027"],
    ["xs.named", {name: "Week 1", dates: "Jan 5, 2027"}, "Week 1" + ": " + "Jan 5, 2027"],
    ["xs.dates", {list: "a; b"}, "Session dates from the camp's own page: " + "a; b" + ". Places and availability are not known: check with the organiser."],
    ["xs.nolisted", null, "No upcoming session dates are listed. " + "For dates and availability, contact this experience's organiser through its page."],
    ["xp.camp", {date: "Jan 5, 2027"}, "Day camp (no lodging unless the page says so); the pin is approximate. Checked " + "Jan 5, 2027"],
    ["xp.resort", {date: "Jan 5, 2027"}, "The pin shows the resort, not the courts. Checked " + "Jan 5, 2027"],
    ["soc.through", {date: "Jan 5"}, "Listed through " + "Jan 5"],
    ["pop.courtsn", {n: 4}, 4 + " courts"], ["pop.court1", null, 1 + " court"],
    ["js.coming_next_for", {name: "Padel"}, "Coming up next" + " · " + "Padel"],
    ["js.on_now_when", {when: "Jan 5"}, "On now · " + "Jan 5"],
    ["toast.back", {name: "Foo"}, "Welcome back. You were looking at " + "Foo" + "."],
    ["toast.back.anon", null, "Welcome back. You were looking at " + "these courts" + "."],
    ["resume.filters", {n: 3}, 3 + " filters"], ["resume.filter1", null, 1 + " filter"],
    ["resume.line", {bits: "A · B"}, "Picked up where you left off: " + "A · B" + "."],
    ["wiz.tiers", {names: "Established + Casual"}, "Established + Casual" + " sports"],
    ["wiz.within", {mi: "10 mi"}, "Within " + "10 mi" + " (no centre yet)"],
    ["rep.players.on", {date: "Mar 2026"}, "(reported by players" + ", " + "Mar 2026" + ")"],
    ["surf.likely", {label: "clay", why: "x"}, "Likely " + "clay" + " (inferred: " + "x" + ")"],
    ["set.indoor.inf", {why: "name says indoor"}, "Likely indoor (inferred: " + "name says indoor" + ")"],
    ["sw.hard", {n: "Padel"}, "outdoor " + "Padel" + " courts are hard courts"], ["sw.on", {n: "Padel", surface: "clay"}, "Padel" + " is played on " + "clay"],
    ["cost.both.src", {page: "site", date: "2026-12-01"}, "Free and paid (some courts or times)" + " (per " + "site" + ", " + "2026-12-01" + ")"],
    ["cost.free.src", {page: "site", date: "2026-12-01"}, "Free" + " (per site, 2026-12-01)"], ["cost.paid.tag", null, "Paid" + " (tagged)"],
    ["cost.both.tag", null, "Free and paid (some courts or times)" + " (tagged)"],
    ["sp.walls", {n: 3}, "(inferred from 3 hitting walls)"],
    ["sp.planned", {n: 4}, "(4 courts planned)"], ["sp.courts", {n: 4}, "(4 courts)"], ["sp.total", {n: 6}, "6 courts listed"],
    ["sp.optional", {list: "Squash"}, "(optional on these courts: Squash)"],
    ["sp.variants", {k: "Basque Pelota", list: "Xare, Jai Alai"}, "Basque Pelota" + " may suit these variants, court size unconfirmed (inferred): " + "Xare, Jai Alai"],
    ["src.line.guess", {src: "Places directory"}, "Source: " + "Places directory" + ". Name is a guess from the park or school the courts sit inside."],
    ["sug.nothing", {a: "Padel", t: "Pickleball"}, "Nothing for Padel in view. Try Pickleball?"], ["sug.like", {a: "Padel", t: "Pickleball"}, "Like Padel? Try Pickleball."],
    ["sug.fine", {n: 3, t: "Pickleball"}, "Our own suggestion from a hand-made list, not measured. " + "3 places" + " for Pickleball in view."],
    ["sug.fine1", {t: "Pickleball"}, "Our own suggestion from a hand-made list, not measured. " + "1 place" + " for Pickleball in view."],
    ["none.place", {sport: "Padel", link: "{link}"}, "No place for Padel is listed in the covered regions yet. Know one? {link}."],
    ["wallnote.a", {sport: "Padel", pub: " (only walls marked public; the others are left out)", n: "12"}, "Orange pins are hitting walls where Padel can be played" + " (only walls marked public; the others are left out)" + ": " + "12" + " places" + " so far, inferred from the wall type, not confirmed play."],
    ["solo.public", {n: 5}, "Public only (" + 5 + ")"],
    ["load.err", {err: "boom"}, "Could not load the venue data (" + "boom" + "). If you opened this file directly, serve the folder with a web server."],
  ].filter(Boolean);
  for (const [k, v, old] of S8) { assert.strictEqual(I0.t(k, v || undefined), old, k); n++; }
  // the `{link}` templates split around the link in every language word order
  assert.strictEqual(I0.t("ev.missing").split("{link}").length, 2);
  assert.strictEqual(I0.t("xp.note").split("{link}").length, 2);
}
const I = require(path.join(app, "i18n.js"));
I._set({ "a.b": "Hello {name}, {n} left", only_en: "English only" }, { "a.b": "Olá {name}, faltam {n}" }, "pt-BR");
assert.strictEqual(I.t("a.b", { name: "Ana", n: 3 }), "Olá Ana, faltam 3");
assert.strictEqual(I.t("only_en"), "English only");        // missing in the language: English
assert.strictEqual(I.t("nope.key"), "nope.key");            // missing everywhere: the key, visible
assert.strictEqual(I.t("a.b", { name: "Ana" }), "Olá Ana, faltam {n}");
assert.strictEqual(I.pick("pt-BR"), "pt-BR");
assert.strictEqual(I.pick("pt"), "pt-BR");
assert.strictEqual(I.pick("pt-PT"), "pt-BR");               // no pt-PT catalog: the Portuguese we have (ADR 0072)
assert.strictEqual(I.pick("es-MX"), "es");                 // any Spanish gets the one Spanish catalog (Mexico first)
assert.strictEqual(I.pick("es"), "es");
assert.strictEqual(I.pick("fr"), "");                       // not available: stays English
assert.strictEqual(I.t("zz.k", null, "Default {a}"), "Default {a}");
assert.strictEqual(I.t("zz.k", { a: 1 }, "Default {a}"), "Default 1");
// 4. Sport names and blurbs (ADR 0072 item 3): translated when the catalog has them, the English text otherwise.
{
  const sp = JSON.parse(fs.readFileSync(path.join(app, "i18n", "sports", "pt-BR.json"), "utf8"));
  I._set({}, {}, "pt-BR", sp);
  assert.strictEqual(I.sportName("Table Tennis"), "Tênis de mesa");
  assert.strictEqual(I.sportBlurb("Table Tennis", "English blurb"), sp["Table Tennis"].d);
  assert.strictEqual(I.sportName("Battlebird"), "Battlebird");            // no row: English name
  assert.strictEqual(I.sportBlurb("Battlebird", "English blurb"), "English blurb");   // no row: English blurb
  assert.strictEqual(I.sportName("constructor"), "constructor");          // not an inherited property
  I._set({}, {}, "en");                                                    // English: no catalog loaded, nothing changes
  assert.strictEqual(I.sportName("Table Tennis"), "Table Tennis");
  assert.strictEqual(I.sportBlurb("Table Tennis", "English blurb"), "English blurb");
  n++;
}
assert.ok(n >= 200, "converted sites: " + n);
console.log("test_i18n ok: " + n + " elements match en.json");
