/* Tiny UI string catalog (ADR 0072). Plain script, no build step: window.I18n.
   t(key, vars): catalog string for the chosen language, English for any missing key, {name} filled from vars.
   Language: ?lang=xx, else the saved choice (localStorage "cc.lang", this browser only, no cookie), else navigator.language;
   English when nothing matches. No redirect. Catalogs: i18n/<lang>.json. Add a language to AVAILABLE when its file lands
   (ci/check_i18n.py keeps the two in step). Elements opt in with data-i18n="key" (text) or data-i18n-attr="attr:key;attr:key".
   The English text stays in the HTML, so English never waits for a fetch; other languages replace it once their catalog loads.
   Data (venue rules, event titles, place names) is never translated. Distances: still miles in index.html (distLabel near
   "<0.1 mi", guide miLabel); use I18n.n() when metric lands for non-US regions. */
(function () {
  "use strict";
  var AVAILABLE = ["pt-BR", "es"];
  var LANGS = [["en", "English", "EN"], ["es", "Español", "ES"], ["pt-BR", "Português", "PT"]];   /* switcher order: [tag, own name, short code] */
  var cat = {}, en = {}, lang = "en", sportCat = {};
  /* t(key, vars, dflt): dflt is the English text written at the call site, used when no catalog has the key, so English
     needs no fetch; ci/test_i18n.js proves every dflt equals en.json. {name} placeholders are filled from vars. */
  function t(key, vars, dflt) {
    var has = Object.prototype.hasOwnProperty, s = has.call(cat, key) ? cat[key] : has.call(en, key) ? en[key] : dflt !== undefined ? dflt : key;
    return vars ? s.replace(/\{(\w+)\}/g, function (m, k) { return has.call(vars, k) ? String(vars[k]) : m; }) : s;
  }
  function pick(tag) {
    if (!tag) return "";
    var low = String(tag).toLowerCase(), i, base = low.split("-")[0];
    for (i = 0; i < AVAILABLE.length; i++) if (AVAILABLE[i].toLowerCase() === low) return AVAILABLE[i];
    for (i = 0; i < AVAILABLE.length; i++) if (AVAILABLE[i].toLowerCase().split("-")[0] === base) return AVAILABLE[i];
    return "";
  }
  function chosen() {
    var q = "", saved = "";
    try { q = new URLSearchParams(location.search).get("lang") || ""; } catch (e) {}
    try { saved = localStorage.getItem("cc.lang") || ""; } catch (e) {}
    if (q) { try { localStorage.setItem("cc.lang", q.toLowerCase() === "en" ? "en" : q); } catch (e) {} }
    var want = q || saved || (navigator.languages && navigator.languages[0]) || navigator.language || "";
    return pick(want);
  }
  function apply(root) {
    var r = root || document, i, el, n, parts, j, kv;
    n = r.querySelectorAll("[data-i18n]");
    for (i = 0; i < n.length; i++) { el = n[i]; el.textContent = t(el.getAttribute("data-i18n")); }
    n = r.querySelectorAll("[data-i18n-attr]");
    for (i = 0; i < n.length; i++) {
      el = n[i]; parts = el.getAttribute("data-i18n-attr").split(";");
      for (j = 0; j < parts.length; j++) { kv = parts[j].split(":"); if (kv.length === 2) el.setAttribute(kv[0], t(kv[1])); }
    }
  }
  function load(l) {
    return fetch("i18n/" + l + ".json").then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  /* Sport display name and blurb (ADR 0072 item 3): i18n/sports/<lang>.json, keyed by the English sport name of the sheet.
     A sport (or a field) without a translation returns the English text it was given, so English never changes. Data keys
     (filters, URLs, matching) always stay the English name; only what is shown goes through here. */
  function sportName(name) { var e = Object.prototype.hasOwnProperty.call(sportCat, name) ? sportCat[name] : null; return e && e.n ? e.n : name; }
  function sportBlurb(name, dflt) { var e = Object.prototype.hasOwnProperty.call(sportCat, name) ? sportCat[name] : null; return e && e.d ? e.d : dflt; }
  function loadSports(l) {
    return fetch("i18n/sports/" + l + ".json").then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; });
  }
  /* Visible switcher + machine-translation note (ADR 0072). Plain links with ?lang=; chosen() saves the choice in localStorage. */
  function mount(el) {
    if (!el || typeof document === "undefined") return;
    var base = location.pathname + location.search.replace(/([?&])lang=[^&]*&?/, "$1").replace(/[?&]$/, ""), join = base.indexOf("?") < 0 ? "?" : "&";
    var h = LANGS.map(function (L) {   /* full name, plus a short code that phones show in the floating search pill (CSS .ln/.lc) */
      var inner = '<span class="ln">' + L[1] + '</span><span class="lc" aria-hidden="true">' + L[2] + "</span>";
      return '<span lang="' + L[0] + '">' + (lang === L[0] ? "<b>" + inner + "</b>" : '<a href="' + base + join + "lang=" + L[0] + '" hreflang="' + L[0] + '">' + inner + "</a>") + "</span>";
    }).join(" · ");
    var note = lang === "en" ? "" : t("lang.mt", null, "Machine translated, may contain errors.") + ' <a href="https://github.com/abov/racketconnect/issues/new?title=Translation%20(' + lang + ')" target="_blank" rel="noopener noreferrer">' + t("lang.report", null, "Report a problem") + "</a>";
    if (note) h += '<br class="lmt"><span class="lmt">' + note + "</span>";
    el.innerHTML = h;
    /* phones: the map's search pill has no room for the note, so index.html shows it in the sheet (#langNote) instead */
    var n = document.getElementById("langNote");
    if (n) { n.innerHTML = note; n.hidden = !note; }
  }
  function nf(x, opts) { try { return new Intl.NumberFormat(lang, opts).format(x); } catch (e) { return String(x); } }
  function df(d, opts) { try { return new Intl.DateTimeFormat(lang, opts).format(d); } catch (e) { return String(d); } }
  var api = { t: t, mount: mount, apply: apply, n: nf, d: df, sportName: sportName, sportBlurb: sportBlurb, lang: function () { return lang; }, available: AVAILABLE, pick: pick, ready: Promise.resolve() };
  if (typeof window !== "undefined") window.I18n = api;
  if (typeof module !== "undefined") module.exports = Object.assign(api, { _set: function (e, c, l, sp) { en = e; cat = c; lang = l || "en"; sportCat = sp || {}; } });
  if (typeof document === "undefined") return;
  var want = chosen();
  if (!want) {   /* English: the HTML already says it; keys built in JS (I18n.t(key) with no default) read en.json, so load it and let callers await ready */
    var mt = function () { mount(document.getElementById("langRow")); };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mt); else mt();
    api.ready = load("en").then(function (r) { en = r || {}; });
    return;
  }
  api.ready = Promise.all([load("en"), load(want), loadSports(want)]).then(function (r) {
    if (!r[1]) return;
    en = r[0] || {}; cat = r[1]; lang = want; sportCat = r[2] || {};
    document.documentElement.lang = want;
    var go = function () { apply(document); var m = document.getElementById("langRow"); if (m) mount(m); };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", go); else go();
  });
})();
