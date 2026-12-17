# 0063. Support button, later income, and when to make the code private

Date: 2026-12-17. Status: proposed (the owner makes each choice below; her steps for Dec 18 to Dec 24, 2026 are at the end). Builds on `docs/monetization_ideas.md` (brainstorm, 2026-10-29) and `docs/running_costs.md`.

## Context
The owner wants RacketConnect to stay free, asks about (1) a donation button and what it takes in legal, payment and effort terms, (2) moving later to ads or other income, and (3) when to make the codebase private. Today the site is a static page on GitHub Pages from the public repo `abov/racketconnect` (MIT license), CI runs free in that public repo, usage is counted by GoatCounter with no cookies, and the site takes no bookings or payments (CLAUDE.md). She is not a nonprofit. Facts below were checked on 2026-12-17 at the linked pages; prices change, so recheck before signing up.

## Facts checked
- **Ko-fi:** 0% platform fee on one-time tips on the free plan; the payment processor's fee still applies, "typically around 3% + $0.30" ([Ko-fi help](https://help.ko-fi.com/hc/en-us/articles/360002506494-Does-Ko-fi-take-a-fee)).
- **Buy Me a Coffee:** 5% platform fee per transaction, plus Stripe's 2.9% + $0.30, 0.5% on payouts and +1% on payments from outside the US ([BMC help](https://help.buymeacoffee.com/en/articles/8105744-how-to-calculate-charges-on-your-payment)).
- **Not tax-deductible for supporters:** "You can't deduct contributions to specific individuals" ([IRS Pub 526](https://www.irs.gov/publications/p526)). So the button says "Support" or "Tip", never "donate" or "tax-deductible".
- **Taxes for her:** the IRS says whether money received this way is taxable "depends on the facts and circumstances"; gifts from "detached and disinterested generosity" may not be income, other payments may be ([IRS crowdfunding guidance](https://irs.gov/newsroom/irs-reminds-taxpayers-of-important-tax-guidelines-involving-contributions-and-distributions-from-online-crowdfunding)). Tips toward a project she runs are safest treated as income; her tax preparer decides. Not confirmed: whether Ko-fi issues a 1099-K at her volume.
- **Business license:** depends on her own city; not researched here. She checks with her city.
- **GitHub Pages:** "available in public repositories with GitHub Free", and in private repositories only with GitHub Pro, Team or Enterprise ([GitHub docs](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)). Making the repo private on the Free plan takes the site down unless hosting moves or she upgrades.
- **CI cost if private:** standard GitHub-hosted runners are free in public repos; private repos get $12/month of included compute on Free and $18 on Pro (about 2,000 and 3,000 Linux minutes), then $0.006 a minute ([GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)). This repo used about 420 to 730 minutes per 3 days in early December and about 3,000 minutes in the 2 days before Dec 17 (wall time from the runs API, a rough measure of billed minutes). That is roughly 4,000 to 7,000 minutes a month in a normal stretch, well over either allowance. Not confirmed: GitHub Pro's monthly price (check github.com/pricing).
- **Other hosts:** Cloudflare Pages free plan: 500 builds a month, 20,000 files per site, 25 MiB per file ([Cloudflare limits](https://developers.cloudflare.com/pages/platform/limits)); `app/` is 37 files, 14 MB today. Netlify free: 300 credits a month, projects pause when credits run out, and private organization repos are not on Free ([Netlify](https://www.netlify.com/pricing/pro-vs-free.md)). Either host gives a new web address, so a custom domain avoids moving the address twice. Not confirmed: whether Cloudflare's direct uploads from GitHub Actions count toward the 500 builds.
- **AdSense:** applicant 18 or older, must control the site's HTML, content "high-quality, original" ([AdSense eligibility](https://support.google.com/adsense/answer/9724?hl=en)); review "usually takes a few days, but in some cases it can take 2-4 weeks" ([AdSense approvals](https://developers.google.com/adsense/platforms/direct/approvals?hl=en)); the site needs a privacy policy covering cookies and that third parties may place and read cookies for ads ([Google privacy disclosures](https://support.google.com/publisherpolicies/answer/10437794)). Not confirmed: Google's consent-tool rule for visitors from Europe, which matters because the map covers Iceland and Greenland (ADR 0054, 0055).

## Options
1. **Support link only, code stays public (proposed first step).** A plain "Support RacketConnect" link to a Ko-fi page in the About footer and hub. A link, not an embedded widget, so the site sets no cookies and still takes no payments itself; Ko-fi handles payment. Cost: about 3% + $0.30 per tip. Effort: one small PR plus her Ko-fi page.
2. **Go private now, then add support.** Needs GitHub Pro or a new host, and private CI minutes (above) likely cost money every month. Earlier commits stay under MIT wherever already copied; going private only protects future work.
3. **Ads (AdSense) later.** Privacy policy, cookie notice and likely a consent tool for European visitors; cuts against the "no tracking ads" guardrail in `docs/monetization_ideas.md`; earns little at beta traffic.
4. **Listings, sponsors or a supporter tier later.** Labelled "Sponsored", never changes ranking or confirmation (monetization guardrails). Likely earns more than ads at this size; needs its own ADR on labelling.

## Decision (proposed)
- Start with option 1: Ko-fi (0% platform fee beats Buy Me a Coffee's 5%), worded "Support" / "Tip", with one line saying tips are not tax-deductible and keep the map free. The Ko-fi page uses a project contact, never her personal email (ADR 0062 open point: a project inbox).
- Before the link goes live: settle hosting and visibility (step 2), check her city's license rule, and publish a short privacy page (GoatCounter, the outbound support link, no cookies).
- Keep the code public while income is tips only: tips don't need private code, and going private would end free CI and free Pages.
- Revisit going private, and the host, before the first paid listing, sponsor, ad or data sale, since those are what make the seeds and research worth protecting. If that time comes, prefer a custom domain on Cloudflare Pages or GitHub Pro, and first cut CI minutes (fewer scheduled runs) so the private allowance covers them.
- Ads stay last: only if listings and sponsors don't work, and only with a new ADR on privacy and consent.

## Consequences
Tips are a small, honest start that changes nothing about how the map works. Taking money makes RacketConnect a small business for tax purposes, so records start with the first tip. Staying public keeps the $0 hosting and CI in `docs/running_costs.md`; anyone can copy the code and data, as today. The going-private question returns with the first paid feature, and then has a real monthly cost.

## Abby's steps (Fri Dec 18 to Thu Dec 24, 2026)
- **Fri Dec 18:** Read this ADR. Decide whether income stays tips-only for now (proposed) or whether paid listings or ads are planned soon.
- **Sat Dec 19:** Settle hosting before any money: stay public on GitHub Pages (proposed), or pick GitHub Pro or Cloudflare Pages. If going private, look at GitHub Settings > Billing for this month's Actions use first.
- **Sun Dec 20:** Check your own city's business license rule for an online side project, and ask your tax preparer how to report tips.
- **Mon Dec 21:** Pick the platform (Ko-fi proposed) and set up the project contact address it will use. Create the Ko-fi page yourself.
- **Tue Dec 22:** Ask Claude for a PR with the privacy page and the "Support RacketConnect" link (wording above). Nothing goes live until you OK the merge.
- **Wed Dec 23:** Review that PR and the privacy wording; OK the merge when happy. First tips can come in after this.
- **Thu Dec 24:** Decide when to revisit ads, listings and going private (for example after the first three months of beta usage), and tell Claude which options you picked so this ADR moves to accepted.
