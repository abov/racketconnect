// Cloudflare Worker for the optional AI question rewriter (ADR 0061). Not deployed by CI; the owner deploys it (chatbot/worker/README.md).
// POST {"q": "<question>"} -> {"rewrite": "<plain question>"} or {"rewrite": ""}. It only rewrites words; every fact still comes from venues.json in the browser.
// Bindings: ANTHROPIC_API_KEY (secret), LIMITS (KV namespace, optional but needed for the caps), ALLOW_ORIGIN (var, e.g. https://abov.github.io).
const MODEL = "claude-haiku-5-5", DAILY_CAP = 2000, PER_IP_DAY = 40, MAX_Q = 300;
const SYSTEM = `You rewrite one question about racket-sport places into one plain English line, so a simple keyword search can answer it. Output only that line, no quotes.
- Use the form: "<sport> in <city or area>" or "closest <sport> courts near <city or area>". Add "top N" when a number of results is asked for. Keep any wanted filter in plain words (free, lit, indoor, outdoor, public).
- Sport names: tennis, pickleball, padel, pop tennis (also called paddle tennis, platform tennis is different: keep it), squash, racquetball, badminton, table tennis, beach tennis, and so on.
- Everyday area names become real places: "the valley" or "the 818" -> San Fernando Valley, "the OC" -> Orange County, "the city" with a nearby city named -> that city.
- Never invent a venue, address or fact. If the text is not about racket sports or places to play, output exactly: NONE`;

const cors = o => ({"access-control-allow-origin": o, "access-control-allow-methods": "POST, OPTIONS", "access-control-allow-headers": "content-type", "vary": "origin"});
const json = (b, s, o) => new Response(JSON.stringify(b), {status: s, headers: {"content-type": "application/json", ...cors(o)}});

async function bump(kv, key, cap) {   // counts a use; false once the cap is passed (not atomic: a cap, not a meter)
  if (!kv) return false;   // no KV, no caps: refuse rather than run uncapped
  const n = +(await kv.get(key) || 0);
  if (n >= cap) return false;
  await kv.put(key, String(n + 1), {expirationTtl: 90000});
  return true;
}

export default {
  async fetch(req, env) {
    const origin = env.ALLOW_ORIGIN || "https://abov.github.io";
    if (req.method === "OPTIONS") return new Response(null, {status: 204, headers: cors(origin)});
    if (req.method !== "POST" || req.headers.get("origin") !== origin) return json({error: "not allowed"}, 403, origin);
    let q = "";
    try { q = String((await req.json()).q || "").trim().slice(0, MAX_Q); } catch { return json({error: "bad request"}, 400, origin); }
    if (!q) return json({rewrite: ""}, 200, origin);
    const day = new Date().toISOString().slice(0, 10), ip = req.headers.get("cf-connecting-ip") || "x";
    // the visitor's address is used only as a counter key for one day; no question text is stored or logged
    if (!(await bump(env.LIMITS, "all:" + day, DAILY_CAP)) || !(await bump(env.LIMITS, "ip:" + day + ":" + ip, PER_IP_DAY))) return json({rewrite: "", limited: true}, 200, origin);
    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {"x-api-key": env.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "content-type": "application/json"},
      body: JSON.stringify({model: MODEL, max_tokens: 60, system: SYSTEM, messages: [{role: "user", content: q}]}),
    });
    if (!r.ok) return json({rewrite: ""}, 200, origin);
    const out = ((await r.json()).content || []).map(c => c.text || "").join("").trim().split("\n")[0].slice(0, 160);
    return json({rewrite: out === "NONE" ? "" : out}, 200, origin);
  },
};
