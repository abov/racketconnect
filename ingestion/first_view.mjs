// Writes app/data/first_view.json: the map's clusters at tile zooms 0-4 for an unfiltered first load, drawn before the 32k-point
// source is clustered (PR #1647, docs/scale.md part 3). Run by ingestion/split_app_data.py after it writes pins.json; not committed.
//   node ingestion/first_view.mjs [--data app/data]
// Exact by construction: it runs MapLibre's own clustering (GeoJSONVT + ClusterTileIndex from maplibre-gl-worker-dev.mjs, the version
// app/index.html loads, sha384-pinned) on the same features as index.html earlyGeojson, with the options the "v" source passes
// (clusterRadius 38, clusterMaxZoom 13, tileSize 512: radius 608 and buffer 2048 on an 8192 extent, tolerance 6, maxzoom 18).
// Output {"v": MapLibre version, "len": venues, "z": {"0".."4": GeoJSON FeatureCollection}}: every cluster and lone pin of the world
// at that zoom, with the properties the layers read (clusters: cluster, cluster_id, point_count, point_count_abbreviated; pins: k q up g h).
// Bumping MapLibre in index.html: update VERSION and SHA384 below (ci/test_split_data.js fails until then).
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import {createRequire} from "node:module";
import {fileURLToPath, pathToFileURL} from "node:url";

const VERSION = "6.22.0";
const SHA384 = "O69Ce0WCbY1QQufbXIVgbbeMTNkKPn3O4p9/NorTFtTgTXuRW4rZxC6me0lX1xEa";
const ZOOMS = [0, 1, 2, 3, 4];
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const dataDir = path.resolve(arg("--data", path.join(ROOT, "app", "data")));
const out = path.join(dataDir, "first_view.json");

const html = fs.readFileSync(path.join(ROOT, "app", "index.html"), "utf8");
if (!html.includes("maplibre-gl@" + VERSION + "/")) throw new Error("app/index.html no longer loads maplibre-gl@" + VERSION + ": update VERSION and SHA384 in ingestion/first_view.mjs");
// index.html's pin rules, read from the page itself so there is one copy: familyOf (sport family) and wallAccess (h 1 / 2)
const grab = re => { const m = html.match(re); if (!m) throw new Error("ingestion/first_view.mjs: " + re + " not found in app/index.html"); return m[0]; };
const rules = new Function("const I18n = {t: k => k};\n" + grab(/^const FAMILY = [\s\S]*?\n(?=const familyOf)/m) + grab(/^const familyOf = .*$/m) + "\n" + grab(/^const WALL_ACCESS_LABEL = .*$/m) + "\n" +
                           grab(/^function wallAccess\(w\) .*$/m) + "\nreturn {familyOf, wallAccess};")();
// earlyGeojson + pinFeature (index.html); ci/test_split_data.js checks every lone pin against pins.json
const VenueData = createRequire(import.meta.url)(path.join(ROOT, "app", "venue-data.js"));
const pinFeature = (k, q, x, y, up, ul, g, wallAc) => ({type: "Feature", id: k, properties: {k, q, up: up ? (ul ? 2 : 1) : 0, g, h: wallAc === undefined ? 0 : rules.wallAccess({ac: wallAc}) === "restricted" ? 2 : 1}, geometry: {type: "Point", coordinates: [x, y]}});
const e = VenueData.decodePins(JSON.parse(fs.readFileSync(path.join(dataDir, "pins.json"), "utf8")));
const data = {type: "FeatureCollection", features: e.list.map(v => pinFeature(v.k, v.q, v.x, v.y, v.up, v.ul, v.ha !== undefined ? "wall" : v.s >= 0 ? rules.familyOf(e.sn[v.s]) : "other", v.ha))};

async function worker() {   // MapLibre's worker bundle, cached in .cache/ and checked against SHA384
  const cache = path.join(ROOT, ".cache", "maplibre-gl-worker-dev-" + VERSION + ".mjs");
  let text = fs.existsSync(cache) ? fs.readFileSync(cache) : null;
  const ok = b => crypto.createHash("sha384").update(b).digest("base64") === SHA384;
  if (!text || !ok(text)) {
    const r = await fetch("https://unpkg.com/maplibre-gl@" + VERSION + "/dist/maplibre-gl-worker-dev.mjs", {headers: {"User-Agent": "racketconnect/0.1 (+https://github.com/abov/racketconnect)"}});
    if (!r.ok) throw new Error("maplibre-gl worker: HTTP " + r.status);
    text = Buffer.from(await r.arrayBuffer());
    if (!ok(text)) throw new Error("maplibre-gl worker: sha384 does not match");
    fs.mkdirSync(path.dirname(cache), {recursive: true}); fs.writeFileSync(cache, text);
  }
  const src = text.toString("utf8").replace(/^export \{ Worker as default \};$/m, "export { GeoJSONVT };");
  if (!src.includes("export { GeoJSONVT };")) throw new Error("maplibre-gl worker: export line not found");
  const mod = path.join(ROOT, ".cache", "maplibre-gl-worker-" + VERSION + "-geojsonvt.mjs");
  fs.writeFileSync(mod, src);
  globalThis.self ??= globalThis;   // the bundle checks isWorker(self) at load; not a worker here, so it only defines its classes
  return import(pathToFileURL(mod).href);
}

try {
  const {GeoJSONVT} = await worker();
  // geojson_source.ts workerOptions with index.html's addSource("v", {cluster: true, clusterRadius: 38, clusterMaxZoom: 13}); createGeoJSONIndex adds the rest
  const index = new GeoJSONVT(data, {buffer: 2048, tolerance: 6, extent: 8192, maxZoom: 18, lineMetrics: false, generateId: false, promoteId: undefined, cluster: true,
    clusterOptions: {maxZoom: 13, minPoints: 2, extent: 8192, radius: 608, log: false, generateId: false},
    updateable: true, coordinates: "lngLat", wrap: true});
  const z = {};
  for (const zoom of ZOOMS) z[zoom] = {type: "FeatureCollection", features: index.tileIndex.getClusters([-180, -90, 180, 90], zoom)};
  fs.writeFileSync(out, JSON.stringify({v: VERSION, len: e.list.length, z}));
  console.log("first_view.json " + fs.statSync(out).size.toLocaleString("en-US") + " bytes (" + ZOOMS.map(k => "z" + k + " " + z[k].features.length).join(", ") + " features)");
} catch (err) {   // no file = the map's usual path (no precomputed clusters); a stale file would draw old counts, so remove it
  fs.rmSync(out, {force: true});
  console.log("::warning::first_view.json not written (" + err.message + "); the map falls back to clustering the pins itself");
  process.exitCode = 2;
}
