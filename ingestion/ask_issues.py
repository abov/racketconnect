"""Open a GitHub issue for each new unanswered ask-box question, +1 comment on repeats (ADR 0062).

    python ingestion/ask_issues.py --dry-run      # print what it would do
    python ingestion/ask_issues.py                # needs GH_TOKEN with issues: write (the ask-issues workflow)

Reads ask_feedback.csv from the raw folder (ingestion/extract_goatcounter.py, then extract_ask_feedback.py). Only questions
from the last --days days are looked at. One open-or-closed issue per question (label `ask-unanswered`, matched on a hidden key
of the normalised text); a day already counted on an issue is never counted again, so re-runs over the same window are safe.
The text is visitor-written, scrubbed again here (emails, links, numbers) and shown in a plain-text block so it can't ping
anyone or render as markup. No visitor details exist to post: GoatCounter never gives us one, and emails go by mailto only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))
from extract_ask_feedback import scrub  # noqa: E402
from rawdir import raw_path  # noqa: E402

LABEL = "ask-unanswered"
MAX_NEW = 10   # per run, so a burst of junk hits can't flood the tracker
KEY_RE = re.compile(r"<!-- ask-key: ([0-9a-f]+) -->")
DAY_RE = re.compile(r"<!-- ask-day: (\d{4}-\d{2}-\d{2}) -->")


def key(q: str) -> str:
    words = re.findall(r"[a-z0-9]+", q.lower())
    return hashlib.sha1(" ".join(words).encode()).hexdigest()[:12]


def clean(q: str) -> str:
    """Scrubbed, no backticks (they would break the text block), '@' defused for titles."""
    return scrub(q).replace("`", "'")


def usable(q: str) -> bool:
    return len(re.findall(r"[A-Za-z\u00C0-\u024F]", q)) >= 3


def grouped(rows, since: str) -> dict[str, dict]:
    """ask_feedback rows -> {key: {"q": first text seen, "days": {day: count}}} for days >= since."""
    out: dict[str, dict] = {}
    for r in sorted(rows, key=lambda r: r["day"]):
        q = clean(r["question"])
        if r["day"] < since or not usable(q):
            continue
        g = out.setdefault(key(q), {"q": q, "days": defaultdict(int)})
        g["days"][r["day"]] += int(r["count"])
    return out


def issue_title(q: str) -> str:
    t = q.replace("@", "(at)")
    return "Ask box: " + (t if len(t) <= 80 else t[:79] + "…")


def issue_body(q: str, days: dict[str, int]) -> str:
    first = min(days)
    n = sum(days.values())
    return "\n".join([
        'A visitor asked the ask box something it could not answer and pressed "Send this question to us" (ADR 0062).',
        "", "```text", q, "```", "",
        f"First seen {first}, asked {n} time{'s' if n != 1 else ''} so far. Repeats are added as comments.",
        "",
        "To close: put the answer in the data from public sources (the venue's seed, or a general answer row) with "
        "`evidence` + `verified_on`, so the ask box answers it next time, then close this issue. If someone left an email "
        "by mailto, reply from the project inbox and delete the email (ADR 0062).",
        "",
        "Visitor-written text, scrubbed of emails, links and numbers; no visitor details are kept.",
        "", f"<!-- ask-key: {key(q)} -->", *[f"<!-- ask-day: {d} -->" for d in sorted(days)],
    ])


def comment_body(days: dict[str, int]) -> str:
    lines = [f"Asked again: {d} ({c}x)" for d, c in sorted(days.items())]
    return "\n".join(["+1 from the ask box.", "", *lines, "", *[f"<!-- ask-day: {d} -->" for d in sorted(days)]])


def plan(groups: dict[str, dict], issues: list[dict], comments_for) -> list[dict]:
    """issues: [{number, body}] with label ask-unanswered; comments_for(number) -> [comment bodies]. Returns the actions."""
    by_key = {}
    for i in issues:
        m = KEY_RE.search(i.get("body") or "")
        if m:
            by_key.setdefault(m.group(1), i)
    actions, new = [], 0
    for k, g in sorted(groups.items(), key=lambda kv: min(kv[1]["days"])):
        issue = by_key.get(k)
        if issue is None:
            if new >= MAX_NEW:
                continue
            new += 1
            actions.append({"do": "create", "title": issue_title(g["q"]), "body": issue_body(g["q"], g["days"])})
            continue
        seen = set(DAY_RE.findall(issue.get("body") or ""))
        for c in comments_for(issue["number"]):
            seen.update(DAY_RE.findall(c))
        fresh = {d: c for d, c in g["days"].items() if d not in seen}
        if fresh:
            actions.append({"do": "comment", "number": issue["number"], "body": comment_body(fresh)})
    return actions


def gh(*args: str) -> str:
    return subprocess.run(["gh", "api", *args], check=True, capture_output=True, text=True).stdout


def list_issues(repo: str) -> list[dict]:
    out, page = [], 1
    while True:
        batch = json.loads(gh(f"repos/{repo}/issues?labels={LABEL}&state=all&per_page=100&page={page}"))
        out += [{"number": i["number"], "body": i.get("body") or ""} for i in batch if "pull_request" not in i]
        if len(batch) < 100:
            return out
        page += 1


def list_comments(repo: str, number: int) -> list[str]:
    out, page = [], 1
    while True:
        batch = json.loads(gh(f"repos/{repo}/issues/{number}/comments?per_page=100&page={page}"))
        out += [c.get("body") or "" for c in batch]
        if len(batch) < 100:
            return out
        page += 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "abov/racketconnect"))
    a = ap.parse_args()
    src = Path(raw_path("ask_feedback.csv"))
    if not src.exists():
        sys.exit(f"{src} not found: run extract_goatcounter.py and extract_ask_feedback.py first.")
    with src.open(encoding="utf-8") as f:
        groups = grouped(list(csv.DictReader(f)), (date.today() - timedelta(days=a.days)).isoformat())
    if not groups:
        print("No sent questions in the window; nothing to do.")
        return
    if not a.dry_run:
        try:
            gh(f"repos/{a.repo}/labels", "-f", f"name={LABEL}", "-f", "color=c5def5",
               "-f", "description=Ask-box question we could not answer (ADR 0062)")
        except subprocess.CalledProcessError:
            pass   # already there
    actions = plan(groups, list_issues(a.repo), lambda n: list_comments(a.repo, n))
    for act in actions:
        if a.dry_run:
            print(act["do"], act.get("title") or f"#{act['number']}")
        elif act["do"] == "create":
            gh(f"repos/{a.repo}/issues", "-f", f"title={act['title']}", "-f", f"body={act['body']}", "-f", f"labels[]={LABEL}")
        else:
            gh(f"repos/{a.repo}/issues/{act['number']}/comments", "-f", f"body={act['body']}")
    made = sum(x["do"] == "create" for x in actions)
    print(f"{len(groups)} questions in the window: {made} new issues, {len(actions) - made} +1 comments"
          + (" (dry run)" if a.dry_run else ""))


if __name__ == "__main__":
    main()
