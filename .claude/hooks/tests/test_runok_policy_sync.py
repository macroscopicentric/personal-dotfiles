#!/usr/bin/env /usr/bin/python3
"""Checks that runok.yml's `readable` list matches sandbox.filesystem.allowRead.

Reading tools that run outside the sandbox may read only what they could inside
it. The two lists are kept by hand, so this fails when they drift:

  - the paths differ (after expanding `~`)
  - runok doesn't allow `cat` on a readable path
  - runok doesn't deny `cat` on a denyRead path inside a readable one
  - runok allows `cat` on a path outside them

    /usr/bin/python3 ~/.claude/hooks/tests/test_runok_policy_sync.py
"""

import json
import os
import re
import subprocess
import sys

RUNOK = "/Users/rachel/.local/bin/runok"
SETTINGS = os.path.expanduser("~/.claude-aligned/settings.json")
POLICY = os.environ.get("RUNOK_POLICY", os.path.expanduser("~/.claude-aligned/runok.yml"))
OUTSIDE = os.path.expanduser("~/Documents/notes.txt")


def readable_in_policy():
    """The `- /path` entries under `readable:` in runok.yml."""
    paths, inside = [], False
    for line in open(POLICY):
        if re.match(r"\s+readable:\s*$", line):
            inside = True
        elif inside:
            m = re.match(r"\s+- (/\S+)\s*$", line)
            if m:
                paths.append(m.group(1))
            elif not re.match(r"\s+values:\s*$", line):
                break
    return paths


def decision(command):
    done = subprocess.run([RUNOK, "check", "-c", POLICY, "--output-format", "json", "--", command],
                          capture_output=True, text=True)
    try:
        return json.loads(done.stdout.splitlines()[0])["decision"]
    except (ValueError, IndexError, KeyError):
        return f"ERROR {done.stderr.strip()[:120]}"


def main() -> int:
    fs = json.load(open(SETTINGS))["sandbox"]["filesystem"]
    allow_read = sorted(os.path.expanduser(p).rstrip("/") for p in fs["allowRead"])
    deny_read = [os.path.expanduser(p).rstrip("/") for p in fs["denyRead"]]
    readable = sorted(readable_in_policy())

    failures = 0

    def check(ok, label):
        nonlocal failures
        failures += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {label}")

    only_settings = sorted(set(allow_read) - set(readable))
    only_policy = sorted(set(readable) - set(allow_read))
    check(not only_settings, f"in allowRead but not runok readable: {only_settings or 'none'}")
    check(not only_policy, f"in runok readable but not allowRead: {only_policy or 'none'}")

    for path in allow_read:
        target = f"{path}/x" if os.path.isdir(path) else path
        got = decision(f"cat {target}")
        check(got == "allow", f"cat {target} => {got}")

    for path in deny_read:
        if any(path == r or path.startswith(r + "/") for r in allow_read):
            got = decision(f"cat {path}")
            check(got == "deny", f"cat {path} => {got} (denyRead inside a readable path)")

    got = decision(f"cat {OUTSIDE}")
    check(got == "pass", f"cat {OUTSIDE} => {got} (outside every readable path)")

    print(f"{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
