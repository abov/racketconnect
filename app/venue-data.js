// Turns data/pins.json (what the first pins draw from), data/map.json (list, search, filters) and data/details.json (ids, addresses,
// website links, notes) back into the venue objects of data/venues.json. ingestion/split_app_data.py writes the three files;
// ci/test_split_data.js checks the round trip.
// Browser: window.VenueData; Node: require("../app/venue-data.js").
(function (root) {
  const SCALE = 100000;   // same as split_app_data.py
  const RESERVED = new Set(["len", "q", "dy", "dx", "w", "pp", "p"]);

  function fill(out, cols, skip) {   // dense columns are lists, the rest {index: value}; a missing key stays missing
    for (const [k, col] of Object.entries(cols)) {
      if (skip.has(k)) continue;
      if (Array.isArray(col)) for (let n = 0; n < out.length; n++) out[n][k] = col[n];
      else for (const n in col) out[+n][k] = col[n];
    }
  }

  // pins.json -> one light object per venue, in venue order: {k, q, y, x, s: main sport index (-1 none), up, ul, ha: wall access
  // ("" = not known; undefined = not a wall venue)}, plus the sport names (sn). Enough for the map's first pins, nothing more.
  function decodePins(pins) {
    const n = pins.len, list = new Array(n);
    let y = 0, x = 0;
    for (let k = 0; k < n; k++) {
      y += pins.dy[k]; x += pins.dx[k];
      list[k] = {k, q: pins.q[k], y: y / SCALE, x: x / SCALE, s: pins.s[k]};
    }
    for (const k of pins.up) list[k].up = 1;
    for (const k of pins.ul) list[k].ul = 1;
    for (const k in pins.ha) list[+k].ha = pins.ha[k];
    return {sn: pins.sn, list};
  }

  // map.json (+ pins.json for q and the coordinates; files from before pins.json carry them in map.json) -> {doc, venues}:
  // doc has every top-level list of venues.json, with `venues` rebuilt; `w` is 1 until details arrive
  function decodeCore(core, pins) {
    const c = core.vc, n = c.len, venues = new Array(n), src = c.dy ? c : pins;
    if (!src) throw new Error("map.json needs pins.json");
    if (src.len !== undefined && src.len !== n) throw new Error("pins.json does not match map.json (" + src.len + " vs " + n + " venues)");
    let y = 0, x = 0;
    for (let k = 0; k < n; k++) {
      y += src.dy[k]; x += src.dx[k];
      venues[k] = {q: src.q[k], y: y / SCALE, x: x / SCALE};
    }
    fill(venues, c, RESERVED);
    for (let k = 0; k < n; k++) venues[k].p = c.pp ? c.pp[c.p[k]] : c.p[k];   // p = index into the distinct shapes (shared, read-only); older files: the value itself
    for (const k of c.w) venues[k].w = 1;
    const doc = {};
    for (const [k, v] of Object.entries(core)) if (k !== "vc") doc[k] = v;
    doc.venues = venues;
    return doc;
  }

  // details.json merged into the same objects (in place, so every holder of a venue sees it)
  function mergeDetails(venues, det) {
    if (det.len !== venues.length) throw new Error("details.json does not match map.json (" + det.len + " vs " + venues.length + " venues)");
    fill(venues, det, new Set(["len"]));
  }

  root.VenueData = {decodePins, decodeCore, mergeDetails};
  if (typeof module !== "undefined") module.exports = root.VenueData;
})(typeof window !== "undefined" ? window : globalThis);
