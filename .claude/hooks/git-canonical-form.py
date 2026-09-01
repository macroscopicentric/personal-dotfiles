#!/usr/bin/env /usr/bin/python3
"""PreToolUse(Bash) hook: reject `git -C <dir>`, which dodges settings.json.

Permission rules are prefix matches against a canonical command, so `git -C
<dir> commit` does not match `Bash(git commit *)` — and worse, it slips past
`Bash(git push *)` in permissions.ask, so the push gate silently does not apply.
`cd <dir>` as its own call, then a bare git command, keeps every rule in force.

Chained commands are the same class of problem but not a git one — see
compound-command.py.

Uses the system python3 by absolute path: hooks do not inherit the session's
PATH, so a mise or pyenv shim is not safe to rely on here.
"""

import json
import re
import sys

# Quoted spans are data, not command syntax. Without stripping them, a commit
# message or echo that merely mentions `git -C` gets denied — which matters
# because documenting this rule is exactly when that happens.
QUOTED_SPAN = re.compile(r"'[^']*'|\"[^\"]*\"")

REASON = (
    "`git -C <dir>` does not match the prefix rules in settings.json, and it "
    "bypasses the Bash(git push *) gate. Run `cd <dir>` as its own Bash call, "
    "then the bare git command."
)


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        # Malformed payload is not this hook's problem; stay out of the way
        # rather than blocking every Bash call.
        sys.exit(0)

    command = QUOTED_SPAN.sub(" ", (payload.get("tool_input") or {}).get("command") or "")

    # Matched anywhere in the command rather than only after a shell operator, so
    # a `-C` inside a loop body still trips it: `for d in a b; do git -C $d log`.
    if not re.search(r"\bgit\s+-C\b", command):
        sys.exit(0)

    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": REASON,
            }
        },
        sys.stdout,
    )


if __name__ == "__main__":
    main()
