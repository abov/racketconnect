// One date picker for Play and Watch (ADR 0047, slice 1). Pure logic, no DOM, so node can test it (ci/test_date_pick.py).
// A pick = {mode: "any"|"now"|"today"|"weekend"|"date"|"range" ("any" = no day picked), from, to (YYYY-MM-DD, date and range only), time ("HH:MM" or "" = any time), zone ("me"|"court")}.
// Dates are calendar dates; a place's hours are read on that place's own clock (OpenPlay.instantOn), never guessed.
// Browser: window.DatePick; Node: require("../app/date-pick.js").
(function (root) {
  const OP = root.OpenPlay || (typeof require !== "undefined" ? require("./open-play.js") : null);
  const MAX_DAYS = 62;   // a range longer than this is cut, so a typo cannot scan years
  const NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  const ISO = /^\d{4}-\d{2}-\d{2}$/, pad = n => String(n).padStart(2, "0");
  const dayIdx = iso => (new Date(iso + "T00:00:00Z").getUTCDay() + 6) % 7;   // 0 = Monday
  const addDays = (iso, n) => new Date(Date.parse(iso + "T00:00:00Z") + n * 864e5).toISOString().slice(0, 10);
  const minutes = t => { const m = /^(\d{2}):(\d{2})$/.exec(t || ""); return m && +m[1] < 24 && +m[2] < 60 ? +m[1] * 60 + +m[2] : null; };
  function todayIn(zone, now) {   // calendar date and weekday on the clock of `zone`; no usable zone = the machine's own clock
    now = now || new Date();
    const l = zone && OP ? OP.localDate(zone, now) : null; if (l) return l;
    return {iso: now.getFullYear() + "-" + pad(now.getMonth() + 1) + "-" + pad(now.getDate()), day: (now.getDay() + 6) % 7};
  }
  // Ruling 3: the next Saturday and Sunday on the place's own clock; on a Saturday or Sunday, the current weekend from today on.
  function weekendDates(zone, now) {
    const t = todayIn(zone, now);
    if (t.day === 6) return [t.iso];
    const sat = addDays(t.iso, t.day === 5 ? 0 : 5 - t.day);
    return [sat, addDays(sat, 1)];
  }
  function clean(pick, now, userZone) {   // earliest date is today (ruling 4), no limit ahead; to >= from; at most MAX_DAYS
    const p = Object.assign({mode: "today", from: "", to: "", time: "", zone: "me"}, pick || {});
    if (!["any", "now", "today", "weekend", "date", "range"].includes(p.mode)) p.mode = "today";
    if (minutes(p.time) === null) p.time = "";
    if (p.zone !== "court") p.zone = "me";
    if (p.mode === "date" || p.mode === "range") {
      const t = todayIn(userZone, now).iso;
      if (!ISO.test(p.from) || p.from < t) p.from = t;
      if (p.mode === "date") p.to = p.from;
      else { if (!ISO.test(p.to) || p.to < p.from) p.to = p.from; const cap = addDays(p.from, MAX_DAYS - 1); if (p.to > cap) p.to = cap; }
    } else { p.from = ""; p.to = ""; }
    if (p.mode === "now" || p.mode === "any") p.time = "";
    return p;
  }
  // Days only (owner 2026-12-10: no hours in the picker for now): drops the time, reads "now" as today, keeps the dates.
  function dayOnly(pick, now, userZone) {
    const p = Object.assign({}, pick || {mode: "any"});
    if (p.mode === "now") p.mode = "today";
    p.time = ""; p.zone = "me";
    return clean(p, now, userZone);
  }
  function datesFor(pick, zone, now) {   // the calendar dates a place is asked about, on its own calendar
    if (pick.mode === "any") return [];
    if (pick.mode === "now" || pick.mode === "today") return [todayIn(zone, now).iso];
    if (pick.mode === "weekend") return weekendDates(zone, now);
    const out = []; for (let d = pick.from, i = 0; d && d <= pick.to && i < MAX_DAYS; d = addDays(d, 1), i++) out.push(d);
    return out;
  }
  // Link: #date=<spec>.<HHMM|any>.<me|court>, spec = now | today | weekend | YYYY-MM-DD | YYYY-MM-DD~YYYY-MM-DD
  function serialize(pick) {
    const spec = pick.mode === "date" ? pick.from : pick.mode === "range" ? pick.from + "~" + pick.to : pick.mode;
    return [spec, pick.time ? pick.time.replace(":", "") : "any", pick.zone].join(".");
  }
  function parse(str, now, userZone) {
    const m = /^(now|today|weekend|\d{4}-\d{2}-\d{2}(?:~\d{4}-\d{2}-\d{2})?)\.(\d{4}|any)\.(me|court)$/.exec(str || ""); if (!m) return null;
    const [a, b] = m[1].split("~"), mode = ISO.test(a) ? (b ? "range" : "date") : a;
    const time = m[2] === "any" ? "" : m[2].slice(0, 2) + ":" + m[2].slice(2);
    if (minutes(time || "00:00") === null) return null;
    return clean({mode, from: ISO.test(a) ? a : "", to: b || "", time, zone: m[3]}, now, userZone);
  }
  // Old #at=day.HHMM.me|court links: the next such weekday, read the way the old control read it, becomes a one-date pick.
  function fromLegacyAt(str, now, userZone) {
    const m = /^([0-6])\.(\d{4})\.(me|court)$/.exec(str || ""); if (!m) return null;
    const t = todayIn(userZone, now), min = +m[2].slice(0, 2) * 60 + +m[2].slice(2);
    let off = (+m[1] - t.day + 7) % 7;
    if (!off && userZone && OP) { const i = OP.instantOn(t.iso, min, userZone); if (i && i < (now || new Date())) off = 7; }   // that time has passed today: next week, as before
    return clean({mode: "date", from: addDays(t.iso, off), time: m[2].slice(0, 2) + ":" + m[2].slice(2), zone: m[3]}, now, userZone);
  }
  function instantFor(pick, iso, zone, userZone, now) {   // "My time" reads the picked time on the viewer's clock, "Each place's time" on the place's
    if (pick.mode === "now") return now || new Date();
    const min = minutes(pick.time); if (min === null) return null;
    const z = pick.zone === "me" && userZone ? userZone : zone || userZone; return z && OP ? OP.instantOn(iso, min, z) : null;
  }
  // Venue: the dates (on the venue's own calendar) when `entry` ([zone, [Mon..Sun] of [start, end]]) is open at the picked time; with no time, when it has any window that day.
  function openDays(entry, pick, userZone, now) {
    if (!entry || !entry[1] || entry[1].length !== 7) return [];
    const out = [];
    for (const iso of datesFor(pick, entry[0], now)) {
      if (pick.mode !== "now" && !pick.time) { if (entry[1][dayIdx(iso)].length) out.push(iso); continue; }
      const inst = instantFor(pick, iso, entry[0], userZone, now), st = inst && OP ? OP.at(entry, inst) : null;
      if (st && st.open) out.push(iso);
    }
    return out;
  }
  // Days-only venue (ADR 0053): `dw` weekday bitmask (Mon = bit 0), no times. The dates (on the venue's own calendar, `zone`) whose weekday is in `dw`;
  // the picked time is ignored, so one answer for every pick. Closed days are simply absent: a day not in `dw` is "closed that day", not unknown.
  function maskDays(dw, pick, zone, now) {
    if (dw === undefined || dw === null) return [];
    return datesFor(pick, zone, now).filter(iso => dw >> dayIdx(iso) & 1);
  }
  // "Tue-Sun" / "Mon, Wed, Sat" / "every day" from a bitmask (OSM style ranges, wrapping allowed)
  function fmtMask(dw) {
    const on = NAMES.map((_, i) => dw >> i & 1); if (on.every(Boolean)) return "every day";
    const runs = []; let i = 0;
    while (i < 7) { if (!on[i]) { i++; continue; } let j = i; while (j + 1 < 7 && on[j + 1]) j++; runs.push([i, j]); i = j + 1; }
    if (runs.length > 1 && runs[0][0] === 0 && runs[runs.length - 1][1] === 6) { const l = runs.pop(); runs[0][0] = l[0]; runs[0][1] += 7; }   // Sat-Mon wraps
    return runs.map(([a, b]) => b - a >= 2 ? NAMES[a] + "-" + NAMES[b % 7] : NAMES.slice(a, b + 1).map((_, k) => NAMES[(a + k) % 7]).join(", ")).join(", ");
  }
  // Event (dates, no times): "yes" when any picked date falls in its start-end dates, "unk" with no start date, else "no".
  function eventStatus(ev, pick, userZone, now) {
    if (!ev.s) return "unk";
    return datesFor(pick, ev.z || userZone, now).some(d => ev.s <= d && (ev.e || ev.s) >= d) ? "yes" : "no";
  }
  // Camp (owner 2026-12-10): `ss` = session dates as the camp's page states them, [[start, end(, label)]]. "yes" when any session overlaps
  // the picked days, "no" when none does, "unk" when no dates are listed (resorts, "dates not posted"). Experiences carry no zone: the viewer's calendar.
  function experienceStatus(t, pick, userZone, now) {
    const ss = (t && t.ss || []).filter(x => ISO.test(x[0]) && ISO.test(x[1] || x[0]));
    if (!ss.length) return "unk";
    const days = datesFor(pick, userZone, now); if (!days.length) return "unk";
    const a = days[0], b = days[days.length - 1];
    return ss.some(x => x[0] <= b && (x[1] || x[0]) >= a) ? "yes" : "no";
  }
  // Social series: `entry` is its hours table row (s.hs) or null; dw = weekday bitmask (Mon = bit 0). "yes" / "no" / "unk" (time or day not listed).
  function socialStatus(s, entry, pick, userZone, now) {
    const zone = s.z || (entry && entry[0]) || userZone, seen = new Set();
    for (const iso of datesFor(pick, zone, now)) {
      let r = "unk";
      if (entry && entry[1] && entry[1].length === 7) {
        if (pick.mode !== "now" && !pick.time) r = entry[1][dayIdx(iso)].length ? "yes" : "no";
        else { const inst = instantFor(pick, iso, entry[0], userZone, now), st = inst && OP ? OP.at(entry, inst) : null; r = st ? (st.open ? "yes" : "no") : "unk"; }
      } else if (s.dw !== undefined) {
        const on = s.dw >> dayIdx(iso) & 1; r = !on ? "no" : pick.mode !== "now" && !pick.time ? "yes" : "unk";
      }
      if (r === "yes") return "yes";
      seen.add(r);
    }
    return seen.size === 1 && seen.has("no") ? "no" : "unk";
  }
  // Honesty layer (ADR 0047 item 2): when nothing is listed for the pick, the nearest single days that do list something, looked for within `span` days
  // either side of the pick's first day. `count(onePick)` = how many listings that single-day pick matches. Only offered as separate choices, never as results.
  function nearestListed(count, pick, userZone, now, span) {
    const t = todayIn(userZone, now).iso, base = datesFor(pick, userZone, now)[0]; if (!base) return {prev: null, next: null};
    const one = iso => { const n = count(clean({mode: "date", from: iso}, now, userZone)); return n > 0 ? {iso, n} : null; };
    let next = null, prev = null;
    for (let i = 1; i <= (span || 60) && !next; i++) next = one(addDays(base, i));
    for (let i = 1; i <= (span || 60) && !prev; i++) { const iso = addDays(base, -i); if (iso < t) break; prev = one(iso); }
    return {prev, next};
  }
  const MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const fmt = iso => NAMES[dayIdx(iso)] + " " + +iso.slice(8) + " " + MON[+iso.slice(5, 7) - 1];
  const fmtDays = list => list.length > 6 ? fmt(list[0]) + " to " + fmt(list[list.length - 1]) + " (" + list.length + " days)" : list.map(fmt).join(", ");
  function label(pick) {
    const t = pick.time ? " at " + pick.time : "";
    return pick.mode === "any" ? "any day" : pick.mode === "now" ? "now" : pick.mode === "today" ? "today" + t : pick.mode === "weekend" ? "this weekend" + t : pick.mode === "date" ? fmt(pick.from) + t : fmt(pick.from) + " to " + fmt(pick.to) + t;
  }
  root.DatePick = {clean, dayOnly, datesFor, weekendDates, todayIn, serialize, parse, fromLegacyAt, instantFor, openDays, maskDays, fmtMask, eventStatus, experienceStatus, socialStatus, nearestListed, fmt, fmtDays, label, dayIdx, addDays, MAX_DAYS};
  if (typeof module !== "undefined") module.exports = root.DatePick;
})(typeof window !== "undefined" ? window : globalThis);
