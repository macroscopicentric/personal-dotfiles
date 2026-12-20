#!/usr/bin/env /usr/bin/python3
"""PostToolUse(Bash) hook: record that a repo's test suite passed at this commit.

Paired with pr-tests-guard.py, which refuses to open a PR unless the marker
matches HEAD. Squash-merge means only the branch's final state ships, so the
question that matters is whether the tests pass on what is about to become the
commit — not whether they passed somewhere along the way.

Runs on two events. PostToolUse fires after a tool call succeeds and writes the
marker; PostToolUseFailure fires after one fails and, with --clear, deletes it.
Registering both means the outcome is right regardless of which event a non-zero
exit produces, and a failing rerun positively clears a stale pass.

The marker lives in the repo's git common dir, so every worktree of a repo
shares one, and a submodule keeps its own — an sp-ux test run must not vouch for
an sp-fe PR.

Uses the system python3 by absolute path: hooks do not inherit the session's
PATH, so a mise or pyenv shim is not safe to rely on here. That interpreter is
3.9, so no `X | None` annotations — they raise at import, and a hook that fails
to import silently has no opinion at all.
"""

import json
import os
import re
import subprocess
import sys
import time

GIT = "/usr/bin/git"
MARKER = ".claude-tests-passed"

# Quoted spans are data, not command syntax, except a quoted mise task path:
# `mise run '//...:check'` quotes it only to keep the shell off the `...`.
QUOTED_SPAN = re.compile(r"'[^']*'|\"[^\"]*\"")
MISE_TASK_PATH = re.compile(r"//\S*:[\w-]+")


def unquote(match):
    inner = match.group(0)[1:-1]
    return inner if MISE_TASK_PATH.fullmatch(inner) else " "

# Control operators start a new command; each part is matched on its own.
SEGMENT_SPLIT = re.compile(r"&&|\|\||[;|\n]")
# Where a command's own name sits: after env assignments and a `mise x --`.
# Matching only there keeps `git add scripts/bitbucket-pr-test.sh` from counting.
COMMAND_START = r"\s*(?:\w+=\S*\s+)*(?:mise\s+(?:x|exec)\s+--\s+)?(?:\S*/)?"

# What counts as running a repo's suite. Matched on shape rather than per repo,
# so `mvn test` vouches for whichever service it ran in.
TEST_COMMANDS = [
    re.compile(COMMAND_START + body)
    for body in (
        r"mvn\b(?:\s+\S+)*\s+(?:test|verify)\b",
        r"(?:npx\s+)?ng\s+test\b",
        r"npm\s+(?:run\s+)?test\b",
        r"npm\s+run\s+(?:test|smoke):\S+",
        r"test-worktree\.sh\b",
        r"bitbucket-pr-test\.sh\b",
        # Bare, `python -m pytest`, or `uv run ... pytest`: qom-meta's Python scripts.
        r"pytest\b",
        r"python[\d.]*\s+-m\s+pytest\b",
        r"uv\s+run\b.*\bpytest\b",
        # A repo's own `check` task, or every repo's via a monorepo task path.
        r"mise\s+run\s+(?://\S*:)?check(?=\s|$)",
    )
]


def git(args, cwd):
    try:
        done = subprocess.run(
            [GIT, *args], cwd=cwd, capture_output=True, text=True, timeout=5
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def main() -> None:
    clear = "--clear" in sys.argv[1:]
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)

    command = QUOTED_SPAN.sub(unquote, (payload.get("tool_input") or {}).get("command") or "")
    segments = SEGMENT_SPLIT.split(command)
    if not any(pattern.match(segment) for pattern in TEST_COMMANDS for segment in segments):
        sys.exit(0)

    cwd = payload.get("cwd") or "."
    common = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], cwd)
    head = git(["rev-parse", "HEAD"], cwd)
    if not common or not head:
        sys.exit(0)

    path = os.path.join(common, MARKER)
    if clear:
        try:
            os.remove(path)
        except OSError:
            pass
        sys.exit(0)

    try:
        with open(path, "w") as handle:
            json.dump({"sha": head, "command": command.strip(), "at": int(time.time())}, handle)
    except OSError:
        # A marker that cannot be written just means the guard will ask for a
        # test run. Never turn that into a failed tool call.
        pass


if __name__ == "__main__":
    main()
