"""Offline test of the map's `scope` value (app/scope.js, ADR 0051): every start-page pick maps onto existing link keys; the "On the rise" list matches the sports seed (ADR 0058).
    python ci/test_scope.py"""
import csv, json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
js = r"""
const S = require(process.argv[1] + "/app/scope.js"), assert = require("assert");
const KEYS = new Set(["mode", "solo", "offer", "lead", "open"]), OFFER = new Set([..."OCLGDTES"]);
// every scope, top level and options, maps onto keys the map already reads, with valid offer letters
const ids = [];
for (const [a, top] of Object.entries(S.TREE)) { if (a === "watch") continue; ids.push(a); for (const b of Object.keys(top.opts || {})) ids.push(a + "." + b); }
assert.ok(ids.length >= 15, "scope count " + ids.length);
for (const id of ids) {
  const n = S.find(id); assert.ok(n && n.label, id);
  for (const [k, v] of Object.entries(S.params(id))) { assert.ok(KEYS.has(k), id + " key " + k); if (k === "offer") assert.ok([...v].every(c => OFFER.has(c)), id + " offer " + v); }
  if (id !== "play") assert.ok(Array.isArray(n.filters) || n.parent || id === "set" || id === "practice", id + " filters");
}
// specific picks (ADR 0051 table)
assert.deepStrictEqual(S.params("practice.wall"), {solo: "1"});
assert.deepStrictEqual(S.params("practice.private"), {offer: "L"});
assert.deepStrictEqual(S.params("spectate"), {mode: "watch"}); assert.deepStrictEqual(S.params("watch"), {mode: "watch"});
assert.deepStrictEqual(S.params("set.size"), {open: "court"}); assert.strictEqual(S.params("set.players").open, "players"); assert.deepStrictEqual(S.filtersFor("set.players"), ["sport"]);
assert.deepStrictEqual(S.params("play"), {});
assert.strictEqual(S.params("nope"), null); assert.strictEqual(S.params("practice.nope"), null); assert.strictEqual(S.params("__proto__"), null); assert.strictEqual(S.params(""), null);
// the last choice only: a narrower pick never carries its parent's keys
assert.strictEqual(S.params("practice.wall").offer, undefined);
// filters: only what fits the pick (walls ignore sport; the wall pick has no date)
assert.ok(!S.filtersFor("practice.wall").includes("sport")); assert.ok(S.filtersFor("new.circuit").includes("kind"));
assert.ok(S.filtersFor("set.book").includes("surface")); assert.ok(S.filtersFor("spectate").includes("date")); assert.deepStrictEqual(S.filtersFor("play"), []);
for (const id of ids) for (const f of S.filtersFor(id)) assert.ok(["sport", "where", "date", "kind", "setting", "surface", "lit", "free"].includes(f), id + " filter " + f);
// expand: scope fills missing keys, explicit keys win, unknown scope is ignored, other keys stay
let q = S.expand(new URLSearchParams("scope=practice.group&sport=Tennis"));
assert.strictEqual(q.get("offer"), "CG"); assert.strictEqual(q.get("sport"), "Tennis");
q = S.expand(new URLSearchParams("scope=practice.group&offer=L")); assert.strictEqual(q.get("offer"), "L");
q = S.expand(new URLSearchParams("scope=bogus&mi=10")); assert.strictEqual(q.toString(), "scope=bogus&mi=10");
q = S.expand(new URLSearchParams("sport=Padel")); assert.strictEqual(q.toString(), "sport=Padel");
// the four start-page goals (ADR 0058) and the kind chips: existing keys and letters only
assert.deepStrictEqual(S.GOALS, {court: "set.book", people: "set.players", watch: "spectate", join: "join"});
for (const id of Object.values(S.GOALS)) assert.ok(S.find(id), id);
assert.deepStrictEqual(S.params("join"), {lead: "games", offer: "ODCLGETS"}); assert.deepStrictEqual(S.params("set.book"), {});
assert.deepStrictEqual(S.filtersFor("join"), ["kind", "sport", "where", "date"]);
assert.strictEqual(Object.values(S.JOIN_KINDS).map(k => k.offer).join(""), "ODCLGETS");
q = S.expand(new URLSearchParams("scope=join&offer=S")); assert.strictEqual(q.get("offer"), "S"); assert.strictEqual(q.get("lead"), "games");
// zero within the distance limit (ADR 0058 note 2026-12-16, widen): find people and join in widen, never one far venue; watch and experiences drop mi; courts open the closest place
assert.strictEqual(S.zeroRule("set.players"), "widen"); assert.strictEqual(S.zeroRule("join"), "widen"); assert.strictEqual(S.zeroRule("new.circuit"), "widen");
assert.strictEqual(S.zeroRule("spectate"), "all"); assert.strictEqual(S.zeroRule("experiences"), "all");
assert.strictEqual(S.zeroRule("set.book"), "venue"); assert.strictEqual(S.zeroRule("practice.wall"), "venue"); assert.strictEqual(S.zeroRule("practice"), "venue");
const at = t => m => t[m] || 0; let asked = [];
assert.deepStrictEqual(S.widen(25, at({50: 4, 0: 90})), {mi: 50, n: 4});   // step by step: 50 before no limit
assert.deepStrictEqual(S.widen(25, at({0: 90})), {mi: 0, n: 90});
assert.strictEqual(S.widen(25, at({})), null);
assert.deepStrictEqual(S.widen(5, m => { asked.push(m); return m === 25 ? 2 : 0; }), {mi: 25, n: 2}); assert.deepStrictEqual(asked, [10, 25]);   // only the map's own distances, in order, stopping at the first hit
assert.deepStrictEqual(S.widen(50, at({0: 1})), {mi: 0, n: 1});
// fallback links keep the visitor's filters: only the distance changes; a venue link drops the place keys and nothing else
const base = "lead=games&offer=OD&sport=Pickleball&date=weekend.any.me&mi=25&near=1&on=indoor";
assert.strictEqual(S.zeroParams(new URLSearchParams(base), {mi: 50}).toString(), "lead=games&offer=OD&sport=Pickleball&date=weekend.any.me&near=1&on=indoor&mi=50");
assert.strictEqual(S.zeroParams(new URLSearchParams(base), {mi: 0}).toString(), "lead=games&offer=OD&sport=Pickleball&date=weekend.any.me&near=1&on=indoor");
assert.strictEqual(S.zeroParams(new URLSearchParams("lead=games&offer=ODE&open=players&sport=Tennis&mi=25&q=Fresno"), {}).toString(), "lead=games&offer=ODE&open=players&sport=Tennis&q=Fresno");
assert.strictEqual(S.zeroParams(new URLSearchParams("offer=CG&sport=Padel&mi=25&q=Fresno&on=indoor,lit"), {venue: "abc"}).toString(), "offer=CG&sport=Padel&on=indoor%2Clit&venue=abc");
for (const m of S.MI_STEPS) assert.ok([5, 10, 25, 50].includes(m));   // index.html readHash accepts exactly these
// "On the rise" = the seed's Growing sports, exactly (no hand-kept list)
const growing = JSON.parse(process.argv[2]);
assert.deepStrictEqual(S.RISING.slice().sort(), growing, "scope.js RISING must be the Growing sports of all_racquet.csv: " + JSON.stringify(growing));
console.log("ok " + ids.length + " scopes, " + growing.length + " growing sports");
"""
with open(ROOT / "transform/seeds/all_racquet.csv", encoding="utf-8", newline="") as f:
    growing = sorted(row["sport"] for row in csv.DictReader(f) if row["popularity_class"].strip() == "Growing")
r = subprocess.run(["node", "-e", js, str(ROOT), json.dumps(growing)], capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip())
sys.exit(r.returncode)
