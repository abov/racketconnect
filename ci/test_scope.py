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
assert.deepStrictEqual(S.params("set.size"), {open: "court"}); assert.strictEqual(S.params("set.players").open, "players");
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
