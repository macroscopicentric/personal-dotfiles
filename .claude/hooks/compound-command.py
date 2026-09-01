#!/usr/bin/env /usr/bin/python3
"""PreToolUse(Bash) hook: reject `&&` / `||` chains that defeat prefix rules.

Every Bash allow rule in settings.json is a prefix match against a single
command, and Claude Code deliberately will not authorize a compound command from
one — so `npm test && npm run lint` prompts even though `Bash(npm *)` covers
both halves. Chaining silently converts approved commands into an approval
prompt, whatever the tool. Splitting into one call per command costs nothing:
the working directory persists between Bash calls.

Not a git concern: it applies to every prefix rule, which is why this is
separate from git-canonical-form.py and carries no `if` filter.

Exempt: chains that begin by setting up shell state (`source`, `export`, a bare
VAR=value). Shell state does *not* persist between Bash calls, so those genuinely
have to run in one invocation.
"""

import json
import re
import sys

# Quoted spans are data. Without stripping them a commit message or echo that
# merely contains "&&" would be denied.
QUOTED_SPAN = re.compile(r"'[^']*'|\"[^\"]*\"")

# Env setup has to share one shell, so a chain starting with it is legitimate.
STATE_SETUP = re.compile(r"\A\s*(?:source\s|\.\s|export\s|[A-Za-z_][A-Za-z0-9_]*=)")

REASON = (
    "Chained commands are not authorized by prefix rules, so this prompts even when "
    "each command is already allowed on its own. Use one Bash call per command — the "
    "working directory persists between calls. (Chains starting with source/export or "
    "a VAR=value assignment are exempt, since shell state does not persist.)"
)


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)

    raw = (payload.get("tool_input") or {}).get("command") or ""
    if STATE_SETUP.search(raw):
        sys.exit(0)

    stripped = QUOTED_SPAN.sub(" ", raw)
    if "&&" not in stripped and "||" not in stripped:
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
