# AI question rewriter (ADR 0061)

Off by default. The map and start page work without it. To turn it on (owner only):

1. From this folder: `npx wrangler kv namespace create LIMITS`, paste the id it prints into `wrangler.toml`, then `npx wrangler deploy`, then `npx wrangler secret put ANTHROPIC_API_KEY`. `ALLOW_ORIGIN` is already set in `wrangler.toml`. Never put the key in the repo.
2. Set `window.CC_PARSER_URL = "<worker url>"` before `ask-widget.js` loads (see `app/index.html`).

Caps: 2000 rewrites a day in total, 40 per visitor per day. Over the cap the chat falls back to the rule-based answer.
