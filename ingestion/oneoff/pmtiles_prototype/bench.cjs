// ADR 0067 prototype. Usage: node bench.cjs http://localhost:8766 [runs]  (server.mjs running; Playwright preinstalled).
// Cases: index = the real app/index.html#all; json / pmtiles / pmtiles+counts = pmtiles-test.html modes.
// Time to first pins drawn + bytes by group, Playwright Chromium, 4x CPU, throttled network, cold cache per run.
const {chromium} = require('playwright');
const NET = {fast: {latency: 40, down: 9e6 / 8, up: 0.75e6 / 8}, slow: {latency: 150, down: 1.6e6 / 8, up: 0.75e6 / 8}};
const [,, base, runs = 3] = process.argv;
const CASES = [['index', '/'], ['json', '/pmtiles-test.html?mode=json'], ['pmtiles', '/pmtiles-test.html?mode=pmtiles'], ['pmtiles+counts', '/pmtiles-test.html?mode=pmtiles&file=pins_cnt.pmtiles']];
(async () => {
  const browser = await chromium.launch({args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
  for (const [net, cfg] of Object.entries(NET)) for (const [name, path] of CASES) {
    const res = [];
    for (let r = 0; r < +runs; r++) {
      const ctx = await browser.newContext({viewport: {width: 412, height: 860}});
      const page = await ctx.newPage();
      if (name === 'index') await page.route('**/index.html', async rt => rt.continue()); // no-op: keep cache semantics
      await page.addInitScript(() => { try { localStorage.setItem('cc.hash', '#all'); } catch (e) {} });
      const cdp = await ctx.newCDPSession(page);
      await cdp.send('Network.enable');
      await cdp.send('Network.emulateNetworkConditions', {offline: false, latency: cfg.latency, downloadThroughput: cfg.down, uploadThroughput: cfg.up});
      await cdp.send('Emulation.setCPUThrottlingRate', {rate: 4});
      const urls = {}; const bytes = {data: 0, pmtiles: 0, basemap: 0, lib: 0, other: 0}; let nreq = {pmtiles: 0};
      cdp.on('Network.requestWillBeSent', e => { urls[e.requestId] = e.request.url; });
      cdp.on('Network.loadingFinished', e => { const u = urls[e.requestId] || ''; const g = /\.pmtiles/.test(u) ? 'pmtiles' : /\/data\//.test(u) ? 'data' : /openfreemap/.test(u) ? 'basemap' : /unpkg/.test(u) ? 'lib' : 'other'; bytes[g] += e.encodedDataLength; if (g === 'pmtiles') nreq.pmtiles++; });
      let pinsT = null;
      if (name === 'index') {
        // index.html: expose the map in flight (map = new maplibregl.Map -> window.__m), then poll for any rendered pin-source feature
        await page.route(/localhost:\d+\/(#.*)?$/, async rt => { const resp = await rt.fetch(); let body = await resp.text(); body = body.replace('map = new maplibregl.Map(', 'map = window.__m = new maplibregl.Map('); rt.fulfill({response: resp, body}); });
        const t0 = Date.now(); await page.goto(base + '/#all');
        await page.waitForFunction(() => { const m = window.__m; if (!m || !m.isStyleLoaded) return false; try { const ls = m.getStyle().layers.filter(l => l.source === 'v' || l.source === 'pre').map(l => l.id); return ls.length && m.queryRenderedFeatures({layers: ls}).length > 0; } catch (e) { return false; } }, null, {timeout: 60000, polling: 50});
        pinsT = (Date.now() - t0) / 1000;
      } else {
        const t0 = Date.now(); await page.goto(base + path);
        await page.waitForFunction(() => window.__t && window.__t.pins, null, {timeout: 60000, polling: 50});
        pinsT = (Date.now() - t0) / 1000;
      }
      res.push({t: pinsT.toFixed(2), kb: Object.fromEntries(Object.entries(bytes).map(([k, v]) => [k, Math.round(v / 1024)])), pmReq: nreq.pmtiles});
      await ctx.close();
    }
    console.log(net, name, JSON.stringify(res));
  }
  await browser.close();
})();
