#!/usr/bin/env /usr/bin/python3
"""PreToolUse(Bash) hook: let runok decide what may run outside the sandbox.

    runok says allow, ask or deny  -> pass that decision on
    no rule, sandbox off           -> ask
    no rule, sandboxed             -> no opinion; the sandbox contains it
    runok fails                    -> ask if the sandbox is off, else no opinion

runok on its own can't tell sandboxed calls from sandbox-off ones. With its default
of `pass`, every unmatched sandbox-off command would fall through to Claude Code's
allow rules, and broad ones like `find *` would then run unsandboxed with no prompt.

Usage: runok-gate.py <path to runok.yml>

Uses the system python3 and runok by absolute path: hooks don't inherit the
session's PATH. That interpreter is 3.9.
"""

import json
import os
import subprocess
import sys

RUNOK = "/Users/rachel/.local/bin/runok"


def ask(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "ask",
        "permissionDecisionReason": reason,
    }}))


def main():
    config = sys.argv[1]
    raw = sys.stdin.read()
    try:
        sandbox_off = bool((json.loads(raw).get("tool_input") or {}).get("dangerouslyDisableSandbox"))
    except ValueError:
        return

    # runok.yml reads this to deny tools that only work outside the sandbox
    env = dict(os.environ, RUNOK_SANDBOXED="0" if sandbox_off else "1")
    try:
        result = subprocess.run([RUNOK, "hook", "--agent", "claude-code", "-c", config],
                                input=raw, capture_output=True, text=True, timeout=10, env=env)
        decided = result.returncode == 0 and "permissionDecision" in result.stdout
    except (OSError, subprocess.TimeoutExpired):
        result, decided = None, False

    if decided:
        sys.stdout.write(result.stdout)
    elif sandbox_off:
        if result is not None and result.returncode == 0:
            ask(f"No rule in {config} allows this outside the sandbox.")
        else:
            ask("runok failed, so this sandbox-off command needs a person to approve it.")


if __name__ == "__main__":
    main()
