// ADR 0067 prototype. Usage: node server.mjs app 8766 DIR  (DIR holds pmtiles-test.html, pins.pmtiles, pins_cnt.pmtiles)
// Pages-like local server: gzip for text, byte ranges, max-age=600. Extra routes map the prototype files from the scratchpad.
import http from 'http'; import fs from 'fs'; import path from 'path'; import zlib from 'zlib';
const [root, port, extra] = [process.argv[2], +process.argv[3], process.argv[4]];
const types = {'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.json':'application/json','.css':'text/css','.png':'image/png','.svg':'image/svg+xml','.woff2':'font/woff2','.pmtiles':'application/octet-stream'};
http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split('?')[0]); const base = path.basename(u);
  let f = path.join(root, u === '/' ? 'index.html' : u);
  if (['pmtiles-test.html','pins.pmtiles','pins_cnt.pmtiles'].includes(base)) f = path.join(extra, base);
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) { res.writeHead(404); return res.end(); }
  const ext = path.extname(f), type = types[ext] || 'application/octet-stream', size = fs.statSync(f).size;
  const h = {'Content-Type': type, 'Cache-Control': 'max-age=600', 'Accept-Ranges': 'bytes', 'Access-Control-Allow-Origin': '*'};
  const m = /bytes=(\d+)-(\d*)/.exec(req.headers.range || '');
  if (m) { const s = +m[1], e = m[2] ? Math.min(+m[2], size - 1) : size - 1;
    res.writeHead(206, {...h, 'Content-Range': `bytes ${s}-${e}/${size}`, 'Content-Length': e - s + 1}); return fs.createReadStream(f, {start: s, end: e}).pipe(res); }
  if (/text|json|javascript|svg/.test(type) && /gzip/.test(req.headers['accept-encoding'] || '')) {
    res.writeHead(200, {...h, 'Content-Encoding': 'gzip'}); return fs.createReadStream(f).pipe(zlib.createGzip()).pipe(res); }
  res.writeHead(200, {...h, 'Content-Length': size}); fs.createReadStream(f).pipe(res);
}).listen(port, '127.0.0.1');
