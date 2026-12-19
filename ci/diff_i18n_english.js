// Differential check for ADR 0072: the English UI must not change when strings move into the catalog.
// Serves an OLD checkout of app/ (git ref, default: the commit before HEAD~0's first i18n change = argv[2]) and the working tree
// side by side, drives both in headless Chromium with the same real data (app/data after `python ingestion/split_app_data.py`),
// reads the visible text of the panel, list, popups, notes and dialogs, and reports every difference.
//   node ci/diff_i18n_english.js <old-ref> [--venues N] [--stride K]      e.g. node ci/diff_i18n_english.js f8e30be~1
// Needs: playwright (preinstalled in cloud sessions), app/data/{pins,map,details}.json. Not in CI (needs the data and a browser).
const { execSync, spawn } = require("child_process");
const fs = require("fs"), os = require("os"), path = require("path");
const { chromium } = require("playwright");
const root = path.join(__dirname, "..");
const ref = process.argv[2];
if (!ref) { console.error("usage: node ci/diff_i18n_english.js <old-ref> [--venues N] [--stride K]"); process.exit(2); }
const vi = process.argv.indexOf("--venues");
const NV = vi > 0 ? +process.argv[vi + 1] : 30;
const si = process.argv.indexOf("--stride");
const STRIDE = si > 0 ? +process.argv[si + 1] : 1;   // popups of rows 0, STRIDE, 2*STRIDE ... (more variety per run)
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "i18n-diff-"));
execSync(`git archive ${ref} app | tar -x -C ${tmp}`, { cwd: root });
const oldApp = path.join(tmp, "app");
fs.cpSync(path.join(root, "app", "data"), path.join(oldApp, "data"), { recursive: true });
const newApp = path.join(root, "app");

const QUERIES = ["Raleigh", "27601", "99999", "zzzzqx", "tennis", "Charlotte pickleball", "Rio de Janeiro", "Toronto", "Reykjavik"];
const HASHES = ["#all", "#sport=Pickleball", "#sport=Tennis", "#sport=Padel"];

function serve(dir, port) { return spawn("python3", ["-m", "http.server", String(port)], { cwd: dir, stdio: "ignore" }); }
// Intentional additions that are not a translation of an old string: the language switcher line (ADR 0072).
const ADDED = [/English · (Español · )?Português ?/g];   // the language switcher (Español added with ADR 0072 item 5)
const norm = s => ADDED.reduce((t, re) => t.replace(re, ""), (s || "").replace(/\s+/g, " ")).trim();

async function run(port) {
  const out = {}, errs = [];
  const b = await chromium.launch();
  const ctx = await b.newContext({ locale: "en-US", timezoneId: "America/New_York", viewport: { width: 1280, height: 900 } });
  let page;
  const base = `http://localhost:${port}/index.html?lang=en`;
  const open = async (hash) => {   // a fresh page each time: a hash change alone does not re-read the state, and flyTo reorders the list
    if (page) await page.close();
    page = await ctx.newPage(); page.on("pageerror", e => errs.push(e.message));
    await page.goto(base + hash, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(() => document.querySelector("#count") && document.querySelector("#count").innerText.trim().length > 0 && document.querySelectorAll("#list li").length > 0, null, { timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(1500);
  };
  const T = async (sel) => norm(await page.locator(sel).first().innerText().catch(() => "")); 
  const snap = async (name) => { out[name] = { panel: await T("#panel"), notes: [await T("#searchnote"), await T("#dayNote"), await T("#suggest")].join(" | ") }; };
  const dialogs = async (tag) => {
    for (const [btn, dlg] of [["#openAbout", "#about"], ["#modeCourt", "#court"], ["#keytoggle", "#mapkey"]]) {
      await page.locator(btn).first().click({ force: true, timeout: 2000 }).catch(() => {});
      await page.waitForTimeout(300);
      out[tag + " dialog " + dlg] = await T(dlg);
      await page.keyboard.press("Escape").catch(() => {});
    }
  };
  for (const h of HASHES) {
    await open(h);
    await snap("load " + h);
    out["list " + h] = norm((await page.locator("#list li").allInnerTexts()).slice(0, 60).join(" ¦ "));
    if (h === "#all") await dialogs("load");
    // open venue popups from the list rows
    const rows = page.locator("#list li button, #list li a, #list li [role=button]");
    const total = await rows.count(), n = Math.min(Math.ceil(total / STRIDE), h === "#all" ? NV : 12);
    for (let i = 0; i < n; i++) {
      if (i > 0) { await open(h); }
      await page.locator("#list li button, #list li a, #list li [role=button]").nth(i * STRIDE).click({ force: true, timeout: 2000 }).catch(() => {});
      await page.waitForTimeout(900);
      const pop = norm(await page.locator(".maplibregl-popup").first().innerText().catch(() => ""));
      if (pop) out[`popup ${h} #${i}`] = pop;
    }
  }
  // searches
  for (const q of QUERIES) {
    await open("#all");
    await page.fill("#q", q); await page.keyboard.press("Enter"); await page.waitForTimeout(2500);
    await snap("search " + q);
    out["suggestions " + q] = await T("#qsug");
  }
  await open("#all");
  // modes and day picker
  for (const m of ["#modeWatch", "#modeExperiences", "#modePlay"]) {
    await page.locator(m).click({ force: true, timeout: 2000 }).catch(() => {}); await page.waitForTimeout(1500);
    await snap("mode " + m); out["list mode " + m] = norm((await page.locator("#list li").allInnerTexts()).slice(0, 40).join(" ¦ "));
  }
  for (const d of ["today", "weekend", "date", "range", "any"]) {
    await page.selectOption("#dpMode", d).catch(() => {}); await page.waitForTimeout(1200);
    await snap("day " + d);
  }
  await page.selectOption("#dpMode", "any").catch(() => {});
  // filter chips: turn each on, read the notes, then off
  await page.locator("#filtersBtn").click({ force: true }).catch(() => {}); await page.waitForTimeout(300);
  const chips = page.locator("#filtersBox .chip[data-k]");
  const nc = await chips.count();
  for (let i = 0; i < nc; i++) {
    const k = await chips.nth(i).getAttribute("data-k");
    await chips.nth(i).click({ force: true, timeout: 1500 }).catch(() => {}); await page.waitForTimeout(500);
    await snap("chip " + k);
    await chips.nth(i).click({ force: true, timeout: 1500 }).catch(() => {}); await page.waitForTimeout(300);
  }
  // dialogs: players, guide, sport info
  await open("#all");
  for (const [btn, dlg] of [["#peopleBtn, .peoplelink, #findPeople", "#players"], ["#guideBtn, #openGuide", "#guide"], ["#openCoverage", "#coverage"]]) {
    await page.locator("#openAbout").click({ force: true }).catch(() => {}); await page.waitForTimeout(200);
    await page.locator(btn).first().click({ force: true, timeout: 1500 }).catch(() => {}); await page.waitForTimeout(800);
    out["dialog " + dlg] = await T(dlg);
    await page.keyboard.press("Escape").catch(() => {}); await page.keyboard.press("Escape").catch(() => {});
  }
  out["__errors"] = errs.join(" | ");
  await b.close();
  return out;
}

(async () => {
  const s1 = serve(oldApp, 8771), s2 = serve(newApp, 8772);
  await new Promise(r => setTimeout(r, 1200));
  let a, b;
  try { [a, b] = await Promise.all([run(8771), run(8772)]); } finally { s1.kill(); s2.kill(); }
  const keys = [...new Set([...Object.keys(a), ...Object.keys(b)])];
  let diff = 0, same = 0, empty = 0;
  for (const k of keys) {
    const x = norm(JSON.stringify(a[k])), y = norm(JSON.stringify(b[k]));
    if (x === y) { same++; if (k !== "__errors" && (!a[k] || x === '""')) { empty++; console.log("EMPTY (selector found nothing?)", k); } continue; }
    diff++;
    console.log("DIFF", k);
    const xa = typeof a[k] === "string" ? a[k] : JSON.stringify(a[k]), yb = typeof b[k] === "string" ? b[k] : JSON.stringify(b[k]);
    let i = 0; while (i < xa.length && xa[i] === (yb || "")[i]) i++;
    console.log("  old: …" + (xa || "").slice(Math.max(0, i - 60), i + 120));
    console.log("  new: …" + (yb || "").slice(Math.max(0, i - 60), i + 120));
  }
  console.log(`diff_i18n_english: ${keys.length} readings (${same} same, ${empty} of them empty), ${diff} differ; page errors old="${a.__errors || ""}" new="${b.__errors || ""}"`);
  process.exit(diff ? 1 : 0);
})();
