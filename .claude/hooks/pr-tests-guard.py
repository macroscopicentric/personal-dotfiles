#!/usr/bin/env /usr/bin/python3
"""PreToolUse(Bash) hook: refuse to open a PR unless this repo's tests just passed.

CLAUDE.md says tests passing is the floor before claiming work is done, and that
PR test plans should be executed rather than listed. The branch squash-merges, so
the only state that ships is HEAD — a pass recorded against an earlier sha says
nothing about what the PR contains.

Reads the marker tests-passed-marker.py writes. A repo with nothing to run is
allowed through: blocking a PR in a repo that has no suite would be a gate no
amount of testing could satisfy.

`bitbucket-pr-create.sh --repo-dir <path>` (or `-r <path>`) opens a PR for a
submodule from the meta checkout, so the target repo comes from that flag when
present, not cwd.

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

GIT = "/usr/bin/git"
MARKER = ".claude-tests-passed"

QUOTED_SPAN = re.compile(r"'[^']*'|\"[^\"]*\"")

# Control operators start a new command; each part is matched on its own.
SEGMENT_SPLIT = re.compile(r"&&|\|\||[;|\n]")
# Where a command's own name sits: after env assignments and a `mise x --`.
# Matching only there keeps `git add scripts/bitbucket-pr-create.sh` from counting.
COMMAND_START = r"\s*(?:\w+=\S*\s+)*(?:mise\s+(?:x|exec)\s+--\s+)?(?:\S*/)?"

CREATE_PR = re.compile(COMMAND_START + r"(?:bitbucket-pr-create\.sh\b|gh\s+pr\s+create\b)")
BB_CREATE = re.compile(COMMAND_START + r"bitbucket-pr-create\.sh\b")
REPO_DIR = re.compile(r"--repo-dir[=\s]+(\S+)")
# The script accepts -r as well, but only honor it for bitbucket-pr-create.sh:
# `gh pr create -r` is --reviewer, so reading it as a path would aim the guard at
# a reviewer name and silently fall back to cwd — the wrong repo, failing closed.
REPO_DIR_SHORT = re.compile(r"(?:^|\s)-r[=\s]+(\S+)")


def git(args, cwd):
    try:
        done = subprocess.run(
            [GIT, *args], cwd=cwd, capture_output=True, text=True, timeout=5
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def has_tests(root):
    """Whether this repo has a suite the marker could ever record."""
    if os.path.exists(os.path.join(root, "pom.xml")):
        return True
    package = os.path.join(root, "package.json")
    if os.path.exists(package):
        try:
            with open(package) as handle:
                scripts = json.load(handle).get("scripts") or {}
        except (OSError, ValueError):
            scripts = {}
        if any(name == "test" or name.startswith(("test:", "smoke:")) for name in scripts):
            return True
    scripts_dir = os.path.join(root, "scripts")
    if os.path.isdir(scripts_dir):
        if any("test" in name and name.endswith(".sh") for name in os.listdir(scripts_dir)):
            return True
    return False


def deny(reason) -> None:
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
        sys.exit(0)

    raw = (payload.get("tool_input") or {}).get("command") or ""
    segments = SEGMENT_SPLIT.split(QUOTED_SPAN.sub(" ", raw))
    if not any(CREATE_PR.match(segment) for segment in segments):
        sys.exit(0)

    cwd = payload.get("cwd") or "."
    flag = REPO_DIR.search(raw)
    if not flag and any(BB_CREATE.match(segment) for segment in segments):
        flag = REPO_DIR_SHORT.search(raw)
    target = os.path.join(cwd, flag.group(1)) if flag else cwd
    if not os.path.isdir(target):
        sys.exit(0)

    top = git(["rev-parse", "--show-toplevel"], target)
    common = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], target)
    head = git(["rev-parse", "HEAD"], target)
    if not top or not common or not head:
        sys.exit(0)

    if not has_tests(top):
        sys.exit(0)

    name = os.path.basename(top)
    try:
        with open(os.path.join(common, MARKER)) as handle:
            marker = json.load(handle)
    except (OSError, ValueError):
        deny(
            f"No passing test run recorded for {name}. Run its suite, then open "
            f"the PR. CLAUDE.md asks for the test plan to be executed rather "
            f"than listed, and the pipeline is not the first place to find out."
        )

    if marker.get("sha") != head:
        deny(
            f"The last passing test run in {name} was at "
            f"{str(marker.get('sha'))[:7]}, but HEAD is {head[:7]}. This PR "
            f"squash-merges HEAD, so rerun the suite against it."
        )


if __name__ == "__main__":
    main()
