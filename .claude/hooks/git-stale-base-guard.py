#!/usr/bin/env /usr/bin/python3
"""PreToolUse(Bash) hook: reject branching off a primary branch that is behind.

CLAUDE.md says to pull the default branch before creating a feature branch off
it, and never to skip that step. A branch cut from a stale base rebases later
under conflict rather than now under none.

git-staleness.sh runs earlier in the same PreToolUse chain and fetches origin on
a 10-minute throttle, so origin/<base> is already current when this runs. This
hook never fetches: a network round trip on every git command is the cost that
throttle exists to avoid.

Only primary bases are checked. Branching off another feature branch is a
deliberate act with a reason, and comparing it to the default branch would
report "behind" on every well-formed stacked branch.

An explicit `origin/...` start point needs no check — it is the remote ref.

Uses the system python3 by absolute path: hooks do not inherit the session's
PATH, so a mise or pyenv shim is not safe to rely on here. Same for git. That
interpreter is 3.9, so no `X | None` annotations — they raise at import, and a
hook that fails to import silently has no opinion at all.
"""

import json
import re
import subprocess
import sys

GIT = "/usr/bin/git"
PRIMARY = {"main", "dev", "master"}

# Quoted spans are data, not command syntax.
QUOTED_SPAN = re.compile(r"'[^']*'|\"[^\"]*\"")

# `git checkout -b NAME [START]` / `git switch -c NAME [START]`, plus the force
# variants (-B, -C) and the long forms.
CREATE = re.compile(
    r"\bgit\s+(?:-\S+\s+)*(?:checkout|switch)\s+"
    r"(?:(?:-\S+|--\S+)\s+)*"
    r"(?:-[bBcC]|--create|--force-create)\s+"
    r"(?P<name>\S+)"
    r"(?:\s+(?P<start>[^\s-]\S*))?"
)
CD_BEFORE_CREATE = re.compile(r"\bcd\s+\S+.*?\bgit\s+(?:-\S+\s+)*(?:checkout|switch)\b", re.DOTALL)

CD_REASON = (
    "This command changes directory before creating a branch, so the base it "
    "would branch from cannot be determined from the session cwd. Run `cd <dir>` "
    "as its own Bash call, then the bare git command."
)


def git(args, cwd):
    try:
        done = subprocess.run(
            [GIT, *args], cwd=cwd, capture_output=True, text=True, timeout=5
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def deny(reason: str) -> None:
    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        },
        sys.stdout,
    )
    sys.exit(0)


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        # Malformed payload is not this hook's problem; stay out of the way
        # rather than blocking every Bash call.
        sys.exit(0)

    command = QUOTED_SPAN.sub(" ", (payload.get("tool_input") or {}).get("command") or "")
    match = CREATE.search(command)
    if not match:
        sys.exit(0)

    if CD_BEFORE_CREATE.search(command):
        deny(CD_REASON)

    cwd = payload.get("cwd") or "."
    start = match.group("start")

    # An explicit remote start point is the remote ref; nothing to be behind.
    if start and start.startswith("origin/"):
        sys.exit(0)

    base_ref = start or "HEAD"
    base = git(["rev-parse", "--abbrev-ref", base_ref], cwd)
    if base not in PRIMARY:
        sys.exit(0)

    behind = git(["rev-list", "--count", f"{base_ref}..origin/{base}"], cwd)
    if behind is None or not behind.isdigit() or int(behind) == 0:
        # No remote-tracking ref, or already current. A guard that cannot read
        # the gap has no opinion.
        sys.exit(0)

    deny(
        f"Local `{base}` is {behind} commit(s) behind `origin/{base}`, and this "
        f"would cut `{match.group('name')}` from the stale base. Run `git pull "
        f"origin {base}` first, or branch from `origin/{base}` directly."
    )


if __name__ == "__main__":
    main()
