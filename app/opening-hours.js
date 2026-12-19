// "Open now (per posted hours)": evaluates the weekly table that ingestion/export_app_data.py builds from OpenStreetMap opening_hours
// (ingestion/opening_hours.py parses only a simple subset). `hours` = top-level list of [IANA zone, [Mo..Su] of [startMin, endMin]];
// a venue's `hs` indexes it. "Now" is the clock in the venue's own time zone, never the browser's. Public holidays and seasons are not applied.
// Browser: window.OpeningHours; Node: require("../app/opening-hours.js").
(function (root) {
  const fmts = new Map(), DAY = {Mon: 0, Tue: 1, Wed: 2, Thu: 3, Fri: 4, Sat: 5, Sun: 6}, NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  function local(zone, now) {   // {day 0 = Monday, min of day} in the zone, or null when the browser does not know it
    try {
      let f = fmts.get(zone);
      if (!f) fmts.set(zone, f = new Intl.DateTimeFormat("en-US", {timeZone: zone, weekday: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23"}));
      const p = {}; for (const x of f.formatToParts(now)) p[x.type] = x.value;
      return {day: DAY[p.weekday], min: (+p.hour % 24) * 60 + +p.minute};
    } catch (e) { return null; }
  }
  const clock = m => { m %= 1440; if (m === 0) return "midnight"; const h = Math.floor(m / 60), mm = m % 60; return (h % 12 || 12) + (mm ? ":" + String(mm).padStart(2, "0") : "") + (h < 12 ? " am" : " pm"); };
  const when = (dayOffset, day, m) => (dayOffset ? NAMES[(day + dayOffset) % 7] + " " : "") + clock(m);
  // {open, text}: text = "until 10 pm" / "opens 8 am" / "open 24 hours"; null when the schedule or zone cannot be read (then say nothing about open or closed)
  function status(entry, now) {
    if (!entry || !entry[1] || entry[1].length !== 7) return null;
    const l = local(entry[0], now || new Date()); if (!l) return null;
    const week = entry[1], today = week[l.day].find(r => l.min >= r[0] && l.min < r[1]);
    if (today) {
      let end = today[1], off = 0;
      while (end === 1440 && off < 7) { const nx = week[(l.day + off + 1) % 7].find(r => r[0] === 0); if (!nx) break; end = nx[1]; off++; }   // runs through midnight
      if (end === 1440 && off >= 7) return {open: true, text: "open 24 hours"};
      return {open: true, text: "until " + when(off, l.day, end)};
    }
    for (let off = 0; off < 8; off++) {
      const next = week[(l.day + off) % 7].find(r => off > 0 || r[0] > l.min);
      if (next) return {open: false, text: "opens " + (off === 0 ? "" : when(off, l.day, next[0]).replace(/ \d.*$/, "") + " ") + clock(next[0])};
    }
    return {open: false, text: ""};
  }
  // Days-only venues (ADR 0053): `dw` = weekday bitmask (Monday = bit 0), no times. The venue's zone is inferred from its region and pin exactly as
  // ingestion/opening_hours.py zone_for does (keep the two in step); "" = unknown region, then the weekday is not read at all.
  const ONE_ZONE = {CO: "America/Denver", MT: "America/Denver", WY: "America/Denver",
    AR: "America/Chicago", IA: "America/Chicago", LA: "America/Chicago", MN: "America/Chicago", MO: "America/Chicago",
    OK: "America/Chicago", MA: "America/New_York", NY: "America/New_York", NC: "America/New_York", IS: "Atlantic/Reykjavik",
    AL: "America/Chicago", MS: "America/Chicago", IL: "America/Chicago", WI: "America/Chicago",
    GA: "America/New_York", CT: "America/New_York", DE: "America/New_York", MD: "America/New_York", ME: "America/New_York",
    NH: "America/New_York", NJ: "America/New_York", OH: "America/New_York", PA: "America/New_York", RI: "America/New_York",
    SC: "America/New_York", VT: "America/New_York", VA: "America/New_York", WV: "America/New_York",
    AB: "America/Edmonton", SK: "America/Regina", MB: "America/Winnipeg", NB: "America/Moncton", NS: "America/Halifax",
    PE: "America/Halifax", NL: "America/St_Johns", YT: "America/Whitehorse", NT: "America/Edmonton"};
  function zoneFor(r, lat, lon) {
    if (Object.prototype.hasOwnProperty.call(ONE_ZONE, r)) return ONE_ZONE[r];
    if (r === "CA" || r === "WA") return "America/Los_Angeles";
    if (r === "NV") return lon > -114.1 && lat > 40.6 ? "America/Boise" : "America/Los_Angeles";
    if (r === "OR") return lat < 44.35 && lon > -117.5 ? "America/Boise" : "America/Los_Angeles";
    if (r === "ID") return lat > 45.45 ? "America/Los_Angeles" : "America/Boise";
    if (r === "IN") return lon < -87.1 ? "America/Chicago" : "America/New_York";   // Chicago and Evansville counties keep Central time; approximate line
    if (r === "KY") return lon < -86.5 ? "America/Chicago" : "America/New_York";
    if (r === "TN") return lon < -85.5 ? "America/Chicago" : "America/New_York";
    if (r === "MI") return lon < -87.5 ? "America/Chicago" : "America/New_York";   // western Upper Peninsula is Central
    if (r === "NU") return lon < -102.0 ? "America/Edmonton" : "America/Iqaluit";
    if (r === "FL") return lon < -85.0 ? "America/Chicago" : "America/New_York";   // the Panhandle west of about 85 W keeps Central time
    if (r === "UT" || r === "NM") return "America/Denver";
    if (r === "AZ") return "America/Phoenix";
    if (r === "HI") return "Pacific/Honolulu";
    if (r === "TX") return lon < -105.0 ? "America/Denver" : "America/Chicago";
    if (r === "BC") return lon > -116.3 ? "America/Edmonton" : "America/Vancouver";
    if (r === "QC") return lat > 50.0 && lon > -63.7 ? "America/Blanc-Sablon" : (lat < 48.0 && lon > -62.5 ? "America/Moncton" : "America/Toronto");
    if (r === "ON") return lon < -90.0 ? "America/Winnipeg" : "America/Toronto";   // Kenora, Dryden and Fort Frances are Central; the rest of Ontario is Eastern
    if (r === "MX") {
      if (lat > 28.0 && lon <= -114.85) return "America/Tijuana";
      if (lon > -114.85 && lon < -108.4 && ((lat >= 28.0 && lat < 32.6) || (lat > 26.3 && lon > -111.3))) return "America/Hermosillo";
      if (lat < 28.0 && lon < -109.0) return "America/Mazatlan";
      return "America/Mexico_City";
    }
    if (r === "AK") return lon < -169.0 || lon > 170.0 ? "America/Adak" : "America/Anchorage";   // the Aleutians keep Hawaii-Aleutian time
    if (r === "KS") {
      const edge = lat >= 39.13 && lat < 39.57 ? -101.39 : lat >= 38.70 && lat < 39.13 ? -101.48 : lat >= 37.73 && lat < 38.70 ? -101.54 : -999;
      return lon < edge ? "America/Denver" : "America/Chicago";
    }
    if (r === "NE") return lon < (lat >= 42.09 ? -101.0 : lat >= 41.74 ? -100.85 : -101.25) ? "America/Denver" : "America/Chicago";
    if (r === "SD") return lon < (lat >= 45.0 ? -100.5 : lat >= 44.17 ? -100.36 : lat >= 43.8 ? -101.06 : -101.23) ? "America/Denver" : "America/Chicago";
    if (r === "ND") return (lat < 46.45 && lon < -100.6) || (lat < 47.6 && lon < -101.85) ? "America/Denver" : "America/Chicago";
    if (r === "BR") {   // keep in step with ingestion/opening_hours.py zone_for (approximate lines, no daylight saving)
      if (lon > -34.0) return "America/Noronha";
      if (lon < -66.6 && lat < -3.0) return "America/Rio_Branco";
      if (lon < (lat > -7.3 ? -57.0 : lat > -17.5 ? -53.5 : lat > -24.1 ? -50.9 : -57.7)) return lat > -13.0 && lon < -57.0 ? "America/Manaus" : "America/Cuiaba";
      return "America/Sao_Paulo";
    }
    if (r === "IU" || ["AN", "AP", "AU", "AS", "BI", "CH", "CI", "DL", "DN", "GO", "GJ", "HP", "HR", "JH", "JK", "KA", "KL", "LD", "LK", "MH", "ML", "MP", "MY", "MZ", "NA", "OD", "PB", "PY", "RJ", "SI", "TG", "TA", "TR", "UK", "UP", "WB"].includes(r)) return "Asia/Kolkata";   // India: one zone, UTC+5:30 (ADR 0071); its states use the same zone   // India: one zone, UTC+5:30, no daylight saving (ADR 0071)
    if (r === "GL") {
      if (lat > 75.0 && lon < -55.0) return "America/Thule";
      if (lon > -30.0) return lat >= 73.0 ? "America/Danmarkshavn" : "America/Scoresbysund";
      return "America/Nuuk";
    }
    return "";
  }
  // {open, day}: is the weekday `now` in the venue's own zone one of `dw`? open = true / false, null when the zone cannot be read (then nothing is said). Never "open now": no times.
  function dayStatus(dw, zone, now) {
    if (dw === undefined || dw === null || !zone) return null;
    const l = local(zone, now || new Date()); if (!l) return null;
    return {open: (dw >> l.day & 1) === 1, day: l.day};
  }
  root.OpeningHours = {status, local, zoneFor, dayStatus};
  if (typeof module !== "undefined") module.exports = root.OpeningHours;
})(typeof window !== "undefined" ? window : globalThis);
