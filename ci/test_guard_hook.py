"""Checks the Claude Code guard hook (.claude/hooks/guard.py): what it denies, asks about and lets through.
Run: python ci/test_guard_hook.py   (no dependencies; exits 1 on any mismatch)"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "guard.py"


def run(payload, remote="", text=False, project="."):
    env = {**os.environ, "CC_GUARD_WARN_K": "1", "CC_GUARD_REPEAT_K": "1", "CLAUDE_CODE_REMOTE": remote,
           "CLAUDE_PROJECT_DIR": project}
    p = subprocess.run([sys.executable, "-I", str(HOOK)], input=json.dumps(payload), capture_output=True, text=True, env=env)
    assert p.returncode == 0, p.stderr
    if not p.stdout.strip():
        return "allow"
    out = json.loads(p.stdout)["hookSpecificOutput"]
    if text:
        return out.get("additionalContext", "")
    return out.get("permissionDecision", "context")


def pre(tool, **inp):
    return run({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": inp})


CASES = [
    (pre("Read", file_path="C:/dev/x/.env"), "deny"),
    (pre("Read", file_path="C:\\dev\\x\\.env.local"), "deny"),
    (pre("Edit", file_path=".env", old_string="a", new_string="b"), "deny"),
    (pre("Read", file_path="C:/dev/x/.env.example"), "allow"),
    (pre("Read", file_path="C:/dev/x/app/data/venues.json"), "deny"),
    (pre("Read", file_path="C:/dev/x/app/data/venues.json", limit=5), "allow"),
    (pre("Read", file_path="transform/target/run_results.json"), "deny"),
    (pre("Read", file_path="racketconnect.duckdb"), "deny"),
    (pre("Read", file_path="C:/dev/x/app/index.html"), "deny"),
    (pre("Read", file_path="C:/dev/x/app/index.html", offset=10, limit=40), "allow"),
    (pre("Read", file_path="docs/screenshots/map.png"), "ask"),
    (pre("Read", file_path="docs/status.md"), "allow"),
    (pre("Grep", pattern="x", path="app/data/venues.json"), "deny"),
    (pre("Grep", pattern="x", path="app/data/venues.json", head_limit=5), "allow"),
    (pre("Grep", pattern="x", path="docs"), "allow"),
    (pre("Bash", command="cat .env"), "deny"),
    (pre("Bash", command="grep KEY ../../.env | head"), "deny"),
    (pre("Bash", command="cat .env.example"), "allow"),
    (pre("Bash", command=".venv/Scripts/dbt build --project-dir transform"), "allow"),
    (pre("Bash", command="grep -n \"\\.env\" ingestion/x.py"), "allow"),
    (pre("Bash", command="cat app/data/venues.json"), "deny"),
    (pre("Bash", command="head -c 500 app/data/venues.json"), "allow"),
    (pre("PowerShell", command="Get-Content .env"), "deny"),
    (pre("PowerShell", command="gc .\\.ENV"), "deny"),
    (pre("PowerShell", command="Get-Content -Path:.env,notes.txt"), "deny"),
    (pre("PowerShell", command="Get-Content .env.example"), "allow"),
    (pre("PowerShell", command="Get-ChildItem .venv; $env:PATH"), "allow"),
    (pre("PowerShell", command="Get-Content app/data/venues.json"), "deny"),
    (pre("Monitor", command="tail -f .env"), "deny"),
    (pre("mcp__terminal__run_in_terminal", command="type .env"), "deny"),
    (pre("mcp__Claude_Browser__computer", action="screenshot"), "ask"),
    (pre("mcp__Claude_Browser__computer", action="left_click"), "allow"),
    (pre("mcp__Claude_Browser__browser_batch", actions=[{"name": "computer", "input": {"action": "screenshot"}}]), "ask"),
    (pre("mcp__Claude_Browser__browser_batch", actions=[{"name": "navigate", "input": {"url": "x"}}]), "allow"),
]

with tempfile.TemporaryDirectory() as d:
    big = Path(d) / "t.jsonl"
    turn = lambda n, side=False: json.dumps({"type": "assistant", "isSidechain": side, "message": {"usage": {"input_tokens": 5, "cache_read_input_tokens": n}}}) + "\n"
    big.write_text(turn(2000))   # the hook reads the real token count of the last main-thread turn (test limit: 1k tokens)
    # A bulky file whose last main-thread turn is small stays quiet (file size alone no longer triggers); a subagent's turn is ignored.
    small = Path(d) / "s.jsonl"
    small.write_text("x" * 300_000 + "\n" + turn(400) + turn(9000, True))
    CASES.append((run({"hook_event_name": "UserPromptSubmit", "transcript_path": str(small), "session_id": "guardtest-small" + str(os.getpid())}), "allow"))
    # No turn recorded: falls back to an estimate from the file size.
    raw = Path(d) / "r.jsonl"
    raw.write_bytes(b"x" * 20_000)
    CASES.append((run({"hook_event_name": "UserPromptSubmit", "transcript_path": str(raw), "session_id": "guardtest-raw" + str(os.getpid())}), "context"))
    (Path(tempfile.gettempdir()) / f"cc_guard_guardtest-raw{os.getpid()}.txt").unlink(missing_ok=True)
    sid = "guardtest" + str(os.getpid())
    first = run({"hook_event_name": "UserPromptSubmit", "transcript_path": str(big), "session_id": sid})
    again = run({"hook_event_name": "UserPromptSubmit", "transcript_path": str(big), "session_id": sid})
    (Path(tempfile.gettempdir()) / f"cc_guard_{sid}.txt").unlink(missing_ok=True)
    CASES += [(first, "context"), (again, "allow")]
    # Cloud sessions get the auto hand-off (start a successor session); local ones the plain warning.
    cloud = run({"hook_event_name": "UserPromptSubmit", "transcript_path": str(big), "session_id": sid + "c"}, "true", True)
    local = run({"hook_event_name": "UserPromptSubmit", "transcript_path": str(big), "session_id": sid + "l"}, "", True)
    for suffix in ("c", "l"):
        (Path(tempfile.gettempdir()) / f"cc_guard_{sid}{suffix}.txt").unlink(missing_ok=True)
    CASES += [("create_session" in cloud, True), ("create_session" in local, False)]
    # Mid-turn: PostToolUse warns too, and shares the once-per-step state with UserPromptSubmit.
    mid = run({"hook_event_name": "PostToolUse", "tool_name": "Bash", "transcript_path": str(big), "session_id": sid + "m"})
    after = run({"hook_event_name": "UserPromptSubmit", "transcript_path": str(big), "session_id": sid + "m"})
    (Path(tempfile.gettempdir()) / f"cc_guard_{sid}m.txt").unlink(missing_ok=True)
    CASES += [(mid, "context"), (after, "allow")]
    # Local sessions get the hand-off-file instructions; SessionStart loads a fresh handoff.md once.
    CASES.append(("handoff.md" in local, True))
    hd = Path(d) / ".claude"
    hd.mkdir()
    (hd / "handoff.md").write_text("next: finish X")
    start = {"hook_event_name": "SessionStart", "source": "clear"}
    loaded = run(start, project=d, text=True)
    CASES += [("finish X" in loaded, True), ((hd / "handoff.used.md").exists(), True), (run(start, project=d), "allow")]
    (hd / "handoff.md").write_text("old")
    os.utime(hd / "handoff.md", (0, 0))
    CASES.append((run(start, project=d), "allow"))
    CASES.append((run({"hook_event_name": "UserPromptSubmit", "transcript_path": "missing.jsonl"}), "allow"))
CASES.append((run({"hook_event_name": "PreToolUse"}), "allow"))

bad = [(i, got, want) for i, (got, want) in enumerate(CASES) if got != want]
for i, got, want in bad:
    print(f"case {i}: got {got}, want {want}")
print("guard hook: all", len(CASES), "cases pass" if not bad else "cases ran, FAILED")
sys.exit(1 if bad else 0)
