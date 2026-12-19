// One `scope` value for the map (ADR 0051, start page of ADR 0058): the visitor's choice on the start page, e.g. "set.book" or "practice.wall". Pure data and logic, no DOM, so node can test it (ci/test_scope.py).
// A scope maps onto the map's existing link keys (mode, solo, offer, lead, open): no new data. Keys written in the link win over the scope's, so a scope is only a starting point.
// `short` is the lower-case name in the start page's "Show ..." button (top-level picks use their label).
// `filters` lists the filters that mean something for that pick (the start page shows only these); `opts` are the narrower picks under an ADR 0051 card (old ids, still valid in links and saved answers).
// The four start-page goals (ADR 0058) are GOALS below: court = set.book, people = set.players, watch = spectate, join = join.
// Browser: window.Scope; Node: require("../app/scope.js").
(function (root) {
  // Link keys per scope. offer letters are the map's OFFER: O open play, C clinics, L private lessons, G group classes, D drop-in, T tournaments, E leagues, S social events.
  const TREE = {
    play: {label: "Play", map: {}},
    spectate: {label: "Watch a match", short: "events", map: {mode: "watch"}, filters: ["sport", "where", "date"], note: "Only events with a date we checked on the organiser's page."},
    join: {label: "Find games", short: "games", map: {lead: "games", offer: "ODCLGETS"}, filters: ["kind", "sport", "where"], note: "Only what venues and organisers list. We link out; there is no sign-up here."},
    practice: {label: "Practice", map: {offer: "CLG"}, filters: ["sport", "where"], note: "Lessons and clinics are only what venues list. Hitting walls are under Solo.",
      opts: {
        private: {label: "Private lessons", short: "private lessons", map: {offer: "L"}, filters: ["sport", "where"], note: "Only venues whose own page lists private lessons (ADR 0044). Coverage is thin."},
        group: {label: "Group lessons, clinics & camps", short: "group lessons and clinics", map: {offer: "CG"}, filters: ["sport", "where", "date"], note: "Only what venues list; dates only where the venue gives them."},
        wall: {label: "Solo: find hitting walls", short: "hitting walls", map: {solo: "1"}, filters: ["where"], note: "Hitting a wall works for any sport, so there is no sport to pick."}}},
    set: {label: "Play a set game", map: {}, filters: ["sport", "where"],
      opts: {
        players: {label: "Find players for my set game", short: "players for set games", map: {lead: "games", offer: "OD", open: "players"}, filters: ["sport"], note: "Tap a sport to see the apps that match players. We list the apps, not the players."},   // owner 2026-12-17: players want one person to play, so apps first and no leagues (E) on the map behind
        games: {label: "Find set games that need players", short: "set games needing players", map: {lead: "games", offer: "ODE"}, filters: ["sport", "where", "date"], note: "Series, leagues and venues with a link to the organiser. We do not list individual games."},
        book: {label: "Book my own court", short: "courts to book", map: {}, filters: ["sport", "size", "where"], note: "Courts, with booking links out. No live availability."},
        size: {label: "Find court sizes for personal games", short: "court sizes", map: {open: "court"}, filters: ["where"], note: "Opens the map's Find by court size: what fits inside the court."}}},
    new: {label: "Find new games & events", map: {lead: "games", offer: "ODETS"}, filters: ["sport", "where", "date"],
      opts: {
        meetup: {label: "Meetup activities", short: "meetups", map: {lead: "games", offer: "S"}, filters: ["sport", "where", "date"], note: "Meetups, social nights and mixers."},
        events: {label: "Events to participate in", short: "events to join", map: {mode: "watch"}, filters: ["sport", "where", "date"], note: "Only events with a date we have verified."},
        circuit: {label: "Open play, leagues, tournaments", short: "open play and leagues", map: {lead: "games", offer: "ODET"}, filters: ["sport", "where", "kind", "date"], note: "Leagues show season dates only where the organiser states them."}}},
    experiences: {label: "Experiences: camps, academies, resorts and tours", short: "camps, academies, resorts and tours", map: {mode: "experiences"}, filters: ["sport", "where"]},
  };
  TREE.watch = TREE.spectate;
  const OPT_OFFERS = {O: "Open play", D: "Drop-in", E: "Leagues", T: "Tournaments"};   // the "kind" letters of ADR 0051 (old saved answers)
  // The "kind" chips (ADR 0058): each stands for offer letters the map already reads; the picked groups' letters are written as offer= and win over the scope's.
  const JOIN_KINDS = {open: {label: "Open play", offer: "OD"}, learn: {label: "Clinics & lessons", offer: "CLG"}, compete: {label: "Leagues & tournaments", offer: "ET"}, social: {label: "Social nights", offer: "S"}};
  const GOALS = {court: "set.book", people: "set.players", watch: "spectate", join: "join"};   // start-page card -> scope
  // "On the rise" on the start page: the sports whose popularity_class is "Growing" in transform/seeds/all_racquet.csv (the sheet's label, not measured growth; never shown with numbers).
  // Generated from the seed, not typed by hand: ci/test_scope.py fails when this list and the seed differ (after make sync-sports, copy the list the test prints).
  const RISING = ["Crossminton", "Platform Tennis", "Teqis", "Teqpong", "Typti"];

  // UI text (ADR 0072): a page that translates sets Scope.translate = (key, english) => text. Keys are "scope.<id>.label|short|note" and "kind.<group>"; ci/test_i18n.js keeps en.json equal to this file.
  const api = {};
  api.translate = (key, english) => english;
  const loc = (id, n) => { const o = Object.assign({}, n); for (const f of ["label", "short", "note"]) if (o[f]) o[f] = api.translate("scope." + id + "." + f, o[f]); return o; };
  const kindLabel = k => api.translate("kind." + k, JOIN_KINDS[k].label);
  function find(id) {   // "practice" | "practice.wall" | "spectate" ... -> {id, label, map, filters, note, opts?, parent?} or null
    const [a, b] = String(id || "").split(".");
    const top = Object.prototype.hasOwnProperty.call(TREE, a) ? TREE[a] : null;
    if (!top) return null;
    if (!b) { const cid = a === "watch" ? "spectate" : a; return Object.assign({id: cid}, loc(cid, top)); }
    const o = top.opts && Object.prototype.hasOwnProperty.call(top.opts, b) ? top.opts[b] : null;
    return o ? Object.assign({id: a + "." + b, parent: a}, loc(a + "." + b, o)) : null;
  }
  function params(id) { const n = find(id); return n ? Object.assign({}, n.map) : null; }   // the link keys for one scope, or null for an unknown scope
  // The hash the map reads, with `scope=` expanded: keys already in the link win. An unknown scope is ignored.
  function expand(p) {
    const q = new URLSearchParams(p.toString()), m = params(p.get("scope"));
    if (m) for (const k of Object.keys(m)) if (!q.has(k)) q.set(k, m[k]);
    return q;
  }
  // Which filters the start page shows for a scope (empty = just the main map's own).
  const filtersFor = id => { const n = find(id); return n && n.filters ? n.filters.slice() : []; };
  // Nothing within the distance limit (ADR 0058 note 2026-12-16, widen). What the start page's button falls back to, per scope:
  // "widen" (lead=games: find people, join in): never one far venue; try the map's next wider distances, then no limit, keeping every other key;
  // "all" (watch, experiences): the map has no "open this event" key, so the same link without `mi`; "venue" (courts, lessons, walls): the closest place that fits.
  const MI_STEPS = [5, 10, 25, 50];   // the `mi` values the map reads
  const zeroRule = id => { const m = params(id) || {}; return m.lead === "games" ? "widen" : m.mode ? "all" : "venue"; };
  // The first wider distance with anything in it: {mi, n}; mi 0 = no limit; null = nothing matches anywhere. countAt(mi) is the caller's count at that distance.
  function widen(mi, countAt) {
    for (const m of MI_STEPS.filter(x => x > mi).concat(0)) { const n = countAt(m); if (n > 0) return {mi: m, n}; }
    return null;
  }
  // The fallback link's keys from the normal link's: `mi` replaced (0 or absent = dropped); with `venue`, the place keys (mi, near, q) go and every filter stays (sport, offer, lead, open, on, date).
  function zeroParams(p, o) {
    const q = new URLSearchParams(p.toString());
    q.delete("mi"); q.delete("venue");
    if (o && o.venue) { q.delete("near"); q.delete("q"); q.set("venue", o.venue); }
    else if (o && o.mi) q.set("mi", o.mi);
    return q;
  }
  Object.assign(api, {MI_STEPS, zeroRule, widen, zeroParams, TREE, OPT_OFFERS, JOIN_KINDS, GOALS, RISING, find, params, expand, filtersFor, kindLabel});
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Scope = api;
})(typeof window !== "undefined" ? window : globalThis);
