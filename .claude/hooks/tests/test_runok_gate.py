#!/usr/bin/env /usr/bin/python3
"""Checks that runok-gate.py turns runok's verdicts into the right hook decisions.

Runs against the real policy, so it also catches a runok upgrade that changes the
hook input it expects (a missing field makes runok fail, and the gate then asks).
The policy's own rule tests are separate: runok test -c ~/.claude-aligned/runok.test.yml

    /usr/bin/python3 ~/.claude/hooks/tests/test_runok_gate.py
"""

import json
import os
import subprocess
import sys

PY = "/usr/bin/python3"
GATE = os.path.expanduser("~/.claude/hooks/runok-gate.py")
POLICY = os.path.expanduser("~/.claude-aligned/runok.yml")


def verdict(command, sandbox_off, policy=POLICY):
    payload = json.dumps({
        "hook_event_name": "PreToolUse", "tool_name": "Bash", "session_id": "gate-test",
        "tool_use_id": "t", "cwd": "/Users/rachel/coding/aligned",
        "transcript_path": "/private/tmp/claude-501/gate-test.jsonl", "permission_mode": "default",
        "tool_input": {"command": command, "dangerouslyDisableSandbox": sandbox_off},
    })
    done = subprocess.run([PY, GATE, policy], input=payload, capture_output=True, text=True)
    if done.returncode != 0:
        return f"CRASH: {done.stderr.strip().splitlines()[-1] if done.stderr else 'no output'}"
    if not done.stdout.strip():
        return "none"
    return json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"]


def main() -> int:
    # (expected, sandbox_off, command); "none" = no opinion, the sandbox contains it
    cases = [
        # sandbox off: runok decides, and no rule means a prompt
        ("allow", True, "kubectl --context prod -n sp get pods"),
        ("allow", True, "cd /Users/rachel/coding/aligned/m3-services && mvn test -q 2>&1 | tail -5"),
        ("allow", True, "docker ps | grep sp-ux"),
        ("ask", True, "cat /Users/rachel/Documents/notes.txt"),
        ("ask", True, "npm install left-pad"),
        ("ask", True, "gh api -X DELETE repos/o/r"),
        ("deny", True, "git push origin main"),
        # sandboxed: tools that fail inside it are denied with a pointer to the fix
        ("deny", False, "kubectl get pods"),
        ("deny", False, "docker ps | sort"),
        # QOM-2799: Mockito's agent loads sandboxed everywhere but paypal and h5
        ("allow", False, "cd m3-services && mvn test -q"),
        ("deny", False, "mvn -f paypal-services/pom.xml test"),
        ("deny", False, "git commit -m 'fix: x QOM-1'"),
        ("deny", False, "npm run test:dev -- tests/x.spec.js"),
        ("deny", False, "scripts/bitbucket-pr-create.sh -d ''"),
        ("deny", False, "git push origin main"),
        # sandboxed and not one of those tools: runok's answer if a rule matches, else none
        ("allow", False, "git status"),
        ("allow", False, "cat README.md"),
        ("none", False, "rm -rf build"),
        ("none", False, "touch notes.txt"),
        ("allow", False, "curl -s http://localhost:8183/actuator/health"),
    ]
    broken = [
        # runok can't load its policy: ask when the sandbox is off, else no opinion
        ("ask", True, "kubectl get pods"),
        ("none", False, "kubectl get pods"),
    ]

    failures = 0
    for expected, off, command in cases:
        got = verdict(command, off)
        failures += got != expected
        print(f"{'ok  ' if got == expected else 'FAIL'} off={off!s:5} want={expected:5} got={got:5} {command}")
    for expected, off, command in broken:
        got = verdict(command, off, policy="/nonexistent/runok.yml")
        failures += got != expected
        print(f"{'ok  ' if got == expected else 'FAIL'} broken off={off!s:5} want={expected:5} got={got:5} {command}")

    print(f"{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
