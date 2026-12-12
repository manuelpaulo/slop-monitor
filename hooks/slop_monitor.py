#!/usr/bin/env python3
"""slop-monitor: a PostToolUse hook that asks for a cleanup when the diff grows.

Gandhi, Agarwal, Kotalwar and Naik, "Evaluating Code Slop in Long-Horizon
Coding Agents" (arXiv:2612.01914), compared cleanup policies over 2,268 runs.
A single cleanup pass at the end barely reduced slop; periodic cleanup helped
but cost a lot; a cleanup triggered by a monitor gave the largest reduction on
all three slop metrics at about 25% less cost than the strongest periodic
schedule. This hook is such a monitor for Claude Code.

After each edit to a source file it measures the working tree against the
commit the session started from. When the lines added since the last cleanup
pass SLOP_MONITOR_LINES (default 150), it tells the agent to stop and clean up
what it wrote, then resets. At most SLOP_MONITOR_MAX (default 3) cleanups per
session. SLOP_MONITOR_DISABLE=1 turns it off. Fails open.
"""
import json
import os
import subprocess
import sys

EDIT_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
STATE_DIR = ".slop-monitor"
SKIP_EXT = {".md", ".rst", ".txt", ".json", ".lock", ".yaml", ".yml", ".toml", ".csv", ".svg"}

CLEANUP = """slop-monitor: you have added {added} lines since the last cleanup. Before you continue, clean up what you wrote in this session, without changing behaviour:
- remove dead code, unused imports and variables, debugging output and commented-out code;
- merge duplicated logic and helpers that do the same thing;
- remove abstractions, options and error handling the task does not need;
- keep the change as small as the task allows.
Run the tests afterwards. Then continue with the task."""


def git(cwd, *args):
    return subprocess.run(["git", "-C", cwd] + list(args), capture_output=True, text=True, timeout=10)


def added_lines(cwd, base):
    total = 0
    out = git(cwd, "diff", "--numstat", base).stdout
    for line in out.splitlines():
        a, _d, path = line.split("\t", 2)
        if a != "-" and os.path.splitext(path)[1].lower() not in SKIP_EXT:
            total += int(a)
    for path in git(cwd, "ls-files", "--others", "--exclude-standard").stdout.splitlines():
        if (os.path.splitext(path)[1].lower() in SKIP_EXT or path.startswith(STATE_DIR)
                or "__pycache__/" in path or path.endswith((".pyc", ".pyo", ".class", ".o"))):
            continue
        try:
            with open(os.path.join(cwd, path), encoding="utf-8", errors="replace") as f:
                total += sum(1 for _ in f)
        except OSError:
            pass
    return total


def _state(cwd, session):
    d = os.path.join(cwd, STATE_DIR)
    os.makedirs(d, exist_ok=True)
    gi = os.path.join(d, ".gitignore")
    if not os.path.exists(gi):
        with open(gi, "w") as f:
            f.write("*\n")
    return os.path.join(d, "".join(c for c in session if c.isalnum() or c in "-_")[:80] + ".json")


def decide(event):
    if os.environ.get("SLOP_MONITOR_DISABLE") == "1" or event.get("tool_name") not in EDIT_TOOLS:
        return None
    cwd = event.get("cwd") or os.getcwd()
    head = git(cwd, "rev-parse", "HEAD")
    if head.returncode != 0:
        return None
    path = _state(cwd, str(event.get("session_id") or "default"))
    try:
        with open(path) as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {"base": head.stdout.strip(), "seen": 0, "cleanups": 0}
    if st.get("base") is None:
        st["base"] = head.stdout.strip()
    added = added_lines(cwd, st["base"])
    limit = int(os.environ.get("SLOP_MONITOR_LINES", "150"))
    out = None
    if added - st["seen"] >= limit and st["cleanups"] < int(os.environ.get("SLOP_MONITOR_MAX", "3")):
        out = {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                      "additionalContext": CLEANUP.format(added=added - st["seen"])}}
        st["cleanups"] += 1
        st["seen"] = added
    st["last"] = added
    with open(path, "w") as f:
        json.dump(st, f)
    return out


def main():
    try:
        raw = sys.stdin.read()
        out = decide(json.loads(raw) if raw.strip() else {})
        if out:
            print(json.dumps(out))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
