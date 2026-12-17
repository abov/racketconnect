# 0061. AI question rewriter for the chat (layer 2, narrow)

Date: 2026-12-17. Status: proposed; code is merged but off (no `CC_PARSER_URL`). The owner picks "AI query parser" over a full AI chat (2026-12-17) after "the valley" / "paddle tennis" / "top 3" failed in the rule-based chat. Builds on ADR 0033.

## Decision
- When the rules (`app/ask.js`) find nothing, the widget may send the question to a small Cloudflare Worker (`chatbot/worker/`). A small model (Haiku) rewrites it into one plain line ("closest pop tennis courts near San Fernando Valley, top 3"). The rules then answer that line from `venues.json` in the browser.
- The model supplies no venue facts, so "answers only from our data" and the inferred labels stay true.
- Off-topic, gear and about-the-site questions never leave the browser.

## Privacy and cost
- The question text leaves the browser to our Worker and the AI provider, so the widget says so before each use. Nothing is stored or logged; the visitor's address is only a one-day counter key.
- Caps in the Worker: 2000 rewrites a day, 40 per visitor a day, tokens per call under 100. Over a cap the chat falls back to the rules.
- Needs the owner's go to deploy and to hold the API key (Worker secret, never in the repo).

## Not decided
- Full multi-turn AI chat (layer 2 in `docs/chatbot.md`): still later, only if this shows demand.
