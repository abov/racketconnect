# 0062. Chatbot: unanswered questions get a follow-up, answers go into the data

Date: 2026-12-17. Status: proposed (owner chose `mailto:` 2026-12-17; issue workflow built 2026-12-17; project inbox still open). Extends ADR 0033 (chatbot scope) and the ask-box feedback loop (`docs/goat_analysis.md`, `make ask-feedback`).

## Context
Today an unanswered question in the ask box offers "Send this question to us": the scrubbed text goes to GoatCounter, `mart_ask_feedback` collects it, and the visitor is told we can't reply. The owner wants the bot to say "I don't have that info yet, leave your email and I'll get back to you", track each one as work, and decide whether the answer is kept for the next person who asks. Constraints: the site is static (no server), the repo and its issues are public, and the ask box scrubs emails out on purpose.

## Decision
- **When it counts as unanswered:** only a real miss (no matching data, or out of what we hold), never an off-topic refusal. The bot never fills the gap from model knowledge: venue, event, price and hours facts come from our data only (ADR 0033). General sport advice stays allowed, marked general.
- **Reply:** "I don't have that info yet. Leave your email and we'll get back to you with the answer." Email is optional; without it the question is still sent (today's button).
- **Email stays private:** it never goes into GoatCounter, a GitHub issue, the repo or the warehouse. Owner 2026-12-17: a `mailto:` link to the project inbox, prefilled with the scrubbed question, so the visitor sends it from their own mail app and the site stores nothing. The reply is sent from that inbox; the email is used only for that reply and deleted once answered or after 90 days. The link says this in one line. Visitors without a mail app can still send the question without an email (today's button).
- **Tracking:** each sent question opens a GitHub issue (label `ask-unanswered`) with the scrubbed question, sport and place only, no email; repeats of the same question add a +1 comment instead of a new issue. Built 2026-12-17: `ask-issues.yml` runs daily, reads the last week of sent questions from GoatCounter and calls `ingestion/ask_issues.py` (at most 10 new issues a run; no visitor-side token). The twice-monthly refresh (`docs/monthly_refresh.md`) works the open ones.
- **Keep the answer, not the person:** the answer is researched from public sources (ADR 0005, 0007) and stored as data with `evidence` + `verified_on`: a fact about a venue goes into its existing seed (`manual_venues`, `venue_hours`, ...); a general question goes into a new `ask_answers.csv` (question pattern, answer, sport, place, evidence, verified_on). Both the rule-based ask box and the AI chat read it, so the next visitor gets the answer at once. Stale answers follow the same freshness checks as other verified rows.
- **LLM role:** layer 1 (the live ask box) has no model. In layer 2 the model only decides *that* it is a miss and phrases the reply (behaviour, set in the system prompt); it does not answer from its own knowledge. Drafting a researched answer may use a model as a helper, but a human or an automated gate checks the evidence before the row lands.

## Open points for the owner
- A project inbox address (none exists; the owner's personal email must not be used, see CLAUDE.md).

## Consequences
Coverage gaps become a work queue and the data grows from real questions. Collecting emails is new personal data for a project that holds none today: it needs a short privacy note on the site and the deletion rule above. Someone has to answer within a reasonable time, or the promise becomes a broken one; if the queue can't be kept, fall back to today's "we can't reply" text.
