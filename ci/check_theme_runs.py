"""Warn when this branch's PR would join a run of same-theme PRs (2026-12-15: 92 of 318 non-bot PRs in 14 days were the 2nd+ PR
of a same-prefix run within 24 h, e.g. nine "Routines: also skip <state>" PRs in one day). Warns, never blocks.

    python ci/check_theme_runs.py                 # theme = first commit subject since origin/main
    python ci/check_theme_runs.py --title "Iowa: two pins"

Theme = the title before the first colon (digits read as N, so "ADR 0053 slice 3" = "ADR 0053 slice 1"), else its first two words.
Lists open PRs and PRs merged in the last 24 h with the same theme; push to that open branch, or hold this one and batch.
Needs `gh` (REST only, works in cloud sessions); prints nothing and exits 0 when gh or the network is missing.
"""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone

REPO = "repos/abov/racketconnect"
BOT_TITLES = ("export venues", "bump ")


def theme(title):
    t = title.strip()
    m = re.match(r"([^:]{2,40}):", t)
    p = m.group(1) if m else " ".join(t.split()[:2])
    return re.sub(r"\d+", "N", p.lower()).strip()


def same_theme(title, prs, now, own_branch=None):
    """PRs (REST pull objects) sharing title's theme: open ones, or merged within 24 h of now. Skips bots and this branch."""
    want, out = theme(title), []
    for p in prs:
        if p["user"]["login"].endswith("[bot]") or p["title"].lower().startswith(BOT_TITLES) or p["head"]["ref"] == own_branch:
            continue
        merged = p.get("merged_at")
        recent = merged and now - datetime.fromisoformat(merged.replace("Z", "+00:00")) <= timedelta(hours=24)
        if (p["state"] == "open" or recent) and theme(p["title"]) == want:
            out.append(p)
    return out


def gh(path):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=30)
    return json.loads(r.stdout) if r.returncode == 0 else []


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--title")
    a = ap.parse_args(argv)
    branch = git("rev-parse", "--abbrev-ref", "HEAD")
    title = a.title or (git("log", "--reverse", "--format=%s", "origin/main..HEAD").splitlines() or [""])[0]
    if not title:
        return 0
    try:
        prs = gh(f"{REPO}/pulls?state=open&per_page=100") + gh(f"{REPO}/pulls?state=closed&sort=updated&direction=desc&per_page=100")
    except (OSError, subprocess.SubprocessError, ValueError):
        return 0
    hits = same_theme(title, prs, datetime.now(timezone.utc), branch)
    if hits:
        print(f"theme-runs: '{theme(title)}' already has {len(hits)} open or same-day PR(s); push to the open branch or batch "
              "(docs/working_practices.md 'Batch same-theme work'):", file=sys.stderr)
        for p in hits:
            print(f"  #{p['number']} {'open' if p['state'] == 'open' else 'merged'} {p['head']['ref']}: {p['title'][:70]}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
