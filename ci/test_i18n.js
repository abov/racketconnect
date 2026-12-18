// Offline test for app/i18n.js and the converted About card (ADR 0072): `node ci/test_i18n.js`.
// The English catalog must equal the literal English text left in app/index.html (byte for byte), so converting
// a surface cannot change what English visitors read. Also covers t(): fallback, {name} substitution.
const fs = require("fs"), path = require("path"), assert = require("assert");
const app = path.join(__dirname, "..", "app");
const en = JSON.parse(fs.readFileSync(path.join(app, "i18n", "en.json"), "utf8"));
const html = fs.readFileSync(path.join(app, "index.html"), "utf8");
const dlg = html.slice(html.indexOf('<dialog id="about"'), html.indexOf("</dialog>", html.indexOf('<dialog id="about"')));
let n = 0;
for (const m of dlg.matchAll(/<(\w+)[^>]*\sdata-i18n="([^"]+)"[^>]*>([^<]*)<\/\1>/g)) {
  assert.ok(m[2] in en, "key missing from en.json: " + m[2]);
  assert.strictEqual(en[m[2]], m[3], "English text differs for " + m[2]);
  n++;
}
const attr = html.match(/data-i18n-attr="([^"]+)"[^>]*>/);
const bt = html.match(/<button class="infobtn" id="openAbout"[^>]*>/)[0];
for (const kv of attr[1].split(";")) {
  const [a, k] = kv.split(":");
  assert.strictEqual(bt.match(new RegExp(" " + a + '="([^"]*)"'))[1], en[k], "attribute " + a + " differs");
  n++;
}
assert.ok(n >= 40, "converted elements: " + n);
const I = require(path.join(app, "i18n.js"));
I._set({ "a.b": "Hello {name}, {n} left", only_en: "English only" }, { "a.b": "Olá {name}, faltam {n}" }, "pt-BR");
assert.strictEqual(I.t("a.b", { name: "Ana", n: 3 }), "Olá Ana, faltam 3");
assert.strictEqual(I.t("only_en"), "English only");        // missing in the language: English
assert.strictEqual(I.t("nope.key"), "nope.key");            // missing everywhere: the key, visible
assert.strictEqual(I.t("a.b", { name: "Ana" }), "Olá Ana, faltam {n}");
assert.strictEqual(I.pick("pt-BR"), "");                    // nothing available yet: stays English
console.log("test_i18n ok: " + n + " elements match en.json");
