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
  var AVAILABLE = [];
  var cat = {}, en = {}, lang = "en";
  function t(key, vars) {
    var s = Object.prototype.hasOwnProperty.call(cat, key) ? cat[key] : Object.prototype.hasOwnProperty.call(en, key) ? en[key] : key;
    return vars ? s.replace(/\{(\w+)\}/g, function (m, k) { return Object.prototype.hasOwnProperty.call(vars, k) ? String(vars[k]) : m; }) : s;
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
  function nf(x, opts) { try { return new Intl.NumberFormat(lang, opts).format(x); } catch (e) { return String(x); } }
  function df(d, opts) { try { return new Intl.DateTimeFormat(lang, opts).format(d); } catch (e) { return String(d); } }
  var api = { t: t, apply: apply, n: nf, d: df, lang: function () { return lang; }, available: AVAILABLE, pick: pick, ready: Promise.resolve() };
  if (typeof window !== "undefined") window.I18n = api;
  if (typeof module !== "undefined") module.exports = Object.assign(api, { _set: function (e, c, l) { en = e; cat = c; lang = l || "en"; } });
  if (typeof document === "undefined") return;
  /* Strings built in JS call t() before any fetch can finish, so English is read synchronously once (same-origin, small, cached;
     a failure leaves en empty and t() shows the key, which CI would have caught). Static markup keeps its English in the HTML. */
  try { var x = new XMLHttpRequest(); x.open("GET", "i18n/en.json", false); x.send(); if (x.status === 200 || (x.status === 0 && x.responseText)) en = JSON.parse(x.responseText); } catch (e) {}
  var want = chosen();
  if (!want) return;                       /* English: the HTML already says it */
  api.ready = Promise.all([Promise.resolve(en), load(want)]).then(function (r) {
    if (!r[1]) return;
    en = r[0] || {}; cat = r[1]; lang = want;
    document.documentElement.lang = want;
    var go = function () { apply(document); };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", go); else go();
  });
})();
