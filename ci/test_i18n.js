// Offline test for app/i18n.js and the converted About card (ADR 0072): `node ci/test_i18n.js`.
// The English catalog must equal the literal English text left in app/index.html (byte for byte), so converting
// a surface cannot change what English visitors read. Also covers t(): fallback, {name} substitution.
const fs = require("fs"), path = require("path"), assert = require("assert");
const app = path.join(__dirname, "..", "app");
const en = JSON.parse(fs.readFileSync(path.join(app, "i18n", "en.json"), "utf8"));
const files = ["index.html", "start.html"].map(f => [f, fs.readFileSync(path.join(app, f), "utf8")]);
let n = 0;
for (const [f, html] of files) {
  // elements: data-i18n="key" text must equal en.json; data-i18n-attr="attr:key" attributes too
  for (const m of html.matchAll(/<(\w+)([^>]*)\sdata-i18n="([^"]+)"([^>]*)>([^<]*)<\/\1>/g)) {
    assert.ok(m[3] in en, f + ": key missing from en.json: " + m[3]);
    assert.strictEqual(en[m[3]], m[5], f + ": English text differs for " + m[3]);
    n++;
  }
  for (const m of html.matchAll(/<\w+[^>]*data-i18n-attr="([^"]+)"[^>]*>/g)) {
    for (const kv of m[1].split(";")) {
      const [a, k] = kv.split(":");
      const at = m[0].match(new RegExp("\\s" + a + '="([^"]*)"'));
      assert.ok(at, f + ": attribute " + a + " missing on " + m[0].slice(0, 60));
      assert.strictEqual(at[1], en[k], f + ": attribute " + a + " differs for " + k);
      n++;
    }
  }
  // JS call sites: tr("key", "English default"...) default must equal en.json
  for (const m of html.matchAll(/\btr\("([\w.\-]+)",\s*("(?:[^"\\]|\\.)*")/g)) {
    assert.ok(m[1] in en, f + ": key missing from en.json: " + m[1]);
    assert.strictEqual(en[m[1]], JSON.parse(m[2]), f + ": English default differs for " + m[1]);
    n++;
  }
}
assert.ok(n >= 200, "converted elements: " + n);
const I = require(path.join(app, "i18n.js"));
I._set({ "a.b": "Hello {name}, {n} left", only_en: "English only" }, { "a.b": "Olá {name}, faltam {n}" }, "pt-BR");
assert.strictEqual(I.t("a.b", { name: "Ana", n: 3 }), "Olá Ana, faltam 3");
assert.strictEqual(I.t("only_en"), "English only");        // missing in the language: English
assert.strictEqual(I.t("nope.key"), "nope.key");            // missing everywhere: the key, visible
assert.strictEqual(I.t("a.b", { name: "Ana" }), "Olá Ana, faltam {n}");
assert.strictEqual(I.pick("pt-BR"), "pt-BR");
assert.strictEqual(I.pick("pt"), "pt-BR");
assert.strictEqual(I.pick("pt-PT"), "pt-BR");               // no pt-PT catalog: the Portuguese we have
assert.strictEqual(I.pick("fr"), "");                       // not available: stays English
assert.strictEqual(I.t("zz.k", null, "Default {a}"), "Default {a}");
assert.strictEqual(I.t("zz.k", { a: 1 }, "Default {a}"), "Default 1");
console.log("test_i18n ok: " + n + " elements match en.json");
