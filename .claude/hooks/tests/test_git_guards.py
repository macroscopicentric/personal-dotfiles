#!/usr/bin/env /usr/bin/python3
"""Checks that the git PreToolUse guards deny what they should.

A guard that fails to start exits non-zero and Claude Code treats that as "no
opinion" — the command runs, nothing is logged, and the guard looks like it
approved. That failure is invisible from inside a session, so it has to be
caught here. It has already happened once: an `X | None` annotation raised at
import under the 3.9 interpreter the hooks pin, and every case read as "allow".

Run after touching any guard:

    /usr/bin/python3 ~/.claude/hooks/tests/test_git_guards.py

The stale-base cases build a throwaway repo whose main lags a local bare
"origin", so the check runs against a real gap with no network.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

GIT = "/usr/bin/git"
PY = "/usr/bin/python3"
HOOKS = os.path.expanduser("~/.claude/hooks")

# The primary-branch guard is work-only; its cases live in ~/.claude-aligned/hooks/tests.
STALE_BASE = f"{HOOKS}/git-stale-base-guard.py"


def git(args, cwd):
    subprocess.run([GIT, *args], cwd=cwd, check=True, capture_output=True, text=True)


def verdict(guard, cwd, command):
    """Run one guard against one command and report deny or allow."""
    payload = json.dumps({"cwd": cwd, "tool_input": {"command": command}})
    done = subprocess.run([PY, guard], input=payload, capture_output=True, text=True)
    if done.returncode != 0:
        # A crashed guard reads as "allow" in real use. Surface it instead.
        return f"CRASH: {done.stderr.strip().splitlines()[-1] if done.stderr else 'no output'}"
    return "deny" if '"deny"' in done.stdout else "allow"


def build_repo(root):
    """A clone whose main is one commit behind its origin, plus a feature branch."""
    origin, work, other = f"{root}/origin.git", f"{root}/work", f"{root}/other"
    subprocess.run([GIT, "init", "--bare", "-b", "main", origin], check=True, capture_output=True)
    for clone in (work, other):
        subprocess.run([GIT, "clone", origin, clone], check=True, capture_output=True)
        git(["config", "user.email", "test@example.com"], clone)
        git(["config", "user.name", "test"], clone)

    open(f"{work}/a.txt", "w").write("a")
    git(["add", "."], work)
    git(["commit", "-m", "first"], work)
    git(["push", "origin", "main"], work)

    git(["pull", "origin", "main"], other)
    open(f"{other}/b.txt", "w").write("b")
    git(["add", "."], other)
    git(["commit", "-m", "second"], other)
    git(["push", "origin", "main"], other)

    git(["fetch", "origin"], work)
    git(["branch", "feature-x"], work)
    return work


def main() -> int:
    root = tempfile.mkdtemp(prefix="git-guard-tests-")
    try:
        stale = build_repo(root)
        feature = f"{root}/on-feature"
        shutil.copytree(stale, feature)
        git(["checkout", "feature-x"], feature)

        current = f"{root}/current"
        shutil.copytree(stale, current)
        git(["pull", "origin", "main"], current)

        cases = [
            # guard, cwd, command, expected
            (STALE_BASE, stale, "git checkout -b feat", "deny"),
            (STALE_BASE, stale, "git switch -c feat", "deny"),
            (STALE_BASE, stale, "git checkout -b feat origin/main", "allow"),
            (STALE_BASE, stale, "git checkout feature-x", "allow"),
            (STALE_BASE, stale, "cd sub && git checkout -b feat", "deny"),
            (STALE_BASE, feature, "git checkout -b feat2", "allow"),
            (STALE_BASE, current, "git checkout -b feat", "allow"),
        ]

        fails = 0
        group = None
        for guard, cwd, command, expect in cases:
            name = os.path.basename(guard)
            if name != group:
                print(f"-- {name}")
                group = name
            got = verdict(guard, cwd, command)
            mark = "ok  " if got == expect else "FAIL"
            fails += got != expect
            suffix = got if got == expect else f"got {got} want {expect}"
            print(f"{mark}  {command[:46]:<48} {suffix}")

        print()
        print("all passed" if not fails else f"{fails} failed")
        return 1 if fails else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
