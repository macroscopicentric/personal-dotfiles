#!/usr/bin/env /usr/bin/python3
"""Checks the tests-passed marker and the PR gate that reads it.

The pair is only useful if the marker tracks HEAD: a pass recorded against an
earlier commit must not vouch for a PR that squash-merges a later one. These
cases drive the real scripts against throwaway repos rather than asserting on
the regexes, so a silent import failure shows up as a wrong verdict here.

    /usr/bin/python3 ~/.claude/hooks/tests/test_tests_gate.py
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
MARKER_HOOK = f"{HOOKS}/tests-passed-marker.py"
PR_GUARD = f"{HOOKS}/pr-tests-guard.py"


def git(args, cwd):
    subprocess.run([GIT, *args], cwd=cwd, check=True, capture_output=True, text=True)


def run_hook(script, cwd, command, args=()):
    payload = json.dumps({"cwd": cwd, "tool_input": {"command": command}})
    done = subprocess.run(
        [PY, script, *args], input=payload, capture_output=True, text=True
    )
    if done.returncode != 0:
        tail = done.stderr.strip().splitlines()[-1] if done.stderr else "no output"
        return f"CRASH: {tail}"
    return "deny" if '"deny"' in done.stdout else "allow"


def make_repo(root, name, with_pom=True):
    path = os.path.join(root, name)
    os.makedirs(path)
    subprocess.run([GIT, "init", "-b", "main", path], check=True, capture_output=True)
    git(["config", "user.email", "test@example.com"], path)
    git(["config", "user.name", "test"], path)
    if with_pom:
        open(os.path.join(path, "pom.xml"), "w").write("<project/>")
    open(os.path.join(path, "a.txt"), "w").write("a")
    git(["add", "."], path)
    git(["commit", "-m", "first"], path)
    return path


def main() -> int:
    root = tempfile.mkdtemp(prefix="tests-gate-")
    results = []

    def check(name, got, expect):
        results.append((name, got, expect))
        mark = "ok  " if got == expect else "FAIL"
        suffix = got if got == expect else f"got {got} want {expect}"
        print(f"{mark}  {name:<44} {suffix}")

    try:
        repo = make_repo(root, "service")

        check("no marker yet", run_hook(PR_GUARD, repo, "scripts/bitbucket-pr-create.sh"), "deny")
        check("non-PR command ignored", run_hook(PR_GUARD, repo, "git status"), "allow")
        # Script names are matched only where a command starts, not as arguments.
        check(
            "PR script as a git add argument",
            run_hook(PR_GUARD, repo, "git add scripts/bitbucket-pr-create.sh && git commit -m x"),
            "allow",
        )
        check(
            "PR script after cd &&",
            run_hook(PR_GUARD, repo, "cd /x && /abs/scripts/bitbucket-pr-create.sh -t y"),
            "deny",
        )
        for command in (
            "git add scripts/bitbucket-pr-test.sh",
            "grep -n pytest scripts/test_m3_cli.py",
            "git commit -m 'run mvn test later'",
            "mise run checkpoint",
            "mise run check-links",
        ):
            run_hook(MARKER_HOOK, repo, command)
            check(
                f"not a test run: {command.split()[0]} {command.split()[1]}",
                run_hook(PR_GUARD, repo, "scripts/bitbucket-pr-create.sh"),
                "deny",
            )

        run_hook(MARKER_HOOK, repo, "mvn -v")
        check(
            "mvn -v is not a test run",
            run_hook(PR_GUARD, repo, "scripts/bitbucket-pr-create.sh"),
            "deny",
        )

        run_hook(MARKER_HOOK, repo, "mvn test")
        check(
            "after mvn test",
            run_hook(PR_GUARD, repo, "scripts/bitbucket-pr-create.sh"),
            "allow",
        )
        check("gh pr create too", run_hook(PR_GUARD, repo, "gh pr create --fill"), "allow")

        open(os.path.join(repo, "b.txt"), "w").write("b")
        git(["add", "."], repo)
        git(["commit", "-m", "second"], repo)
        check(
            "marker stale after new commit",
            run_hook(PR_GUARD, repo, "scripts/bitbucket-pr-create.sh"),
            "deny",
        )

        run_hook(MARKER_HOOK, repo, "mvn verify")
        check(
            "mvn verify re-marks",
            run_hook(PR_GUARD, repo, "scripts/bitbucket-pr-create.sh"),
            "allow",
        )

        run_hook(MARKER_HOOK, repo, "mvn verify", args=("--clear",))
        check(
            "failure clears the marker",
            run_hook(PR_GUARD, repo, "scripts/bitbucket-pr-create.sh"),
            "deny",
        )

        for command in (
            "uv run --no-project --with pytest pytest -q scripts/test_m3_cli.py",
            "python3 -m pytest -q",
            "cd scripts && /abs/scripts/bitbucket-pr-test.sh 2>&1 | tail -1",
            "mise x -- mvn -q test",
            "mise run check",
            "mise run check 2>&1 | tail -8",
            "mise run '//...:check'",
            "mise run //m3-services:check",
        ):
            run_hook(MARKER_HOOK, repo, "mvn verify", args=("--clear",))
            run_hook(MARKER_HOOK, repo, command)
            check(
                f"marks after {command.split()[0]} pytest",
                run_hook(PR_GUARD, repo, "scripts/bitbucket-pr-create.sh"),
                "allow",
            )
        # The --repo-dir cases below expect `service` unmarked again.
        run_hook(MARKER_HOOK, repo, "mvn verify", args=("--clear",))

        bare = make_repo(root, "no-suite", with_pom=False)
        check(
            "repo with no suite passes",
            run_hook(PR_GUARD, bare, "scripts/bitbucket-pr-create.sh"),
            "allow",
        )

        sub = make_repo(root, "submodule")
        run_hook(MARKER_HOOK, sub, "mvn test")
        check(
            "--repo-dir targets that repo",
            run_hook(PR_GUARD, root, f"scripts/bitbucket-pr-create.sh --repo-dir submodule"),
            "allow",
        )
        check(
            "--repo-dir at an unmarked repo",
            run_hook(PR_GUARD, root, f"scripts/bitbucket-pr-create.sh --repo-dir service"),
            "deny",
        )

        fails = sum(1 for _, got, expect in results if got != expect)
        print()
        print("all passed" if not fails else f"{fails} failed")
        return 1 if fails else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
