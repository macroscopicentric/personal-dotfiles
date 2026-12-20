#!/usr/bin/env /usr/bin/python3
"""Checks that resolvable-values.py denies what it should.

A guard that fails to start exits non-zero and Claude Code treats that as "no
opinion" — the command runs, nothing is logged, and the guard looks like it
approved. That failure is invisible from inside a session, so it has to be caught
here.

Run after touching the guard:

    /usr/bin/python3 ~/.claude/hooks/tests/test_resolvable_values.py

The denied cases are split by shape because the two carry different rewrites: an
alias is inlined, a `cd` is replaced by an absolute path argument.
"""

import json
import os
import subprocess
import unittest

HOOKS = os.path.expanduser("~/.claude/hooks")
HOOK = f"{HOOKS}/resolvable-values.py"


def run_hook(command: str):
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    proc = subprocess.run(
        ["/usr/bin/python3", HOOK], input=payload, capture_output=True, text=True, check=True
    )
    if not proc.stdout.strip():
        return None
    return json.loads(proc.stdout)["hookSpecificOutput"]


class Allowed(unittest.TestCase):
    def assert_allowed(self, command: str) -> None:
        self.assertIsNone(run_hook(command), f"expected no opinion for: {command}")

    def test_single_command(self):
        self.assert_allowed("rg -n 'useM3' /Users/rachel/coding/aligned/sp-fe/src")

    def test_relative_path_without_cd(self):
        # Resolves against the session cwd, which the permission layer knows.
        self.assert_allowed("rg -n useM3 src")

    def test_pipe_and_semicolon_are_left_to_prefix_rules(self):
        self.assert_allowed("rg -n x /tmp | head -5; echo ---; ls /tmp")

    def test_and_chain_is_the_permission_layer_s_job(self):
        # Claude Code splits a chain and matches each subcommand independently.
        self.assert_allowed("npm test && npm run lint")

    def test_or_chain_is_the_permission_layer_s_job(self):
        self.assert_allowed("npm test || echo failed")

    def test_cd_then_non_reading_command(self):
        self.assert_allowed("cd /Users/rachel/coding/aligned && npm test")

    def test_cd_then_unguarded_command(self):
        # `ls` is outside READ_COMMANDS; add it there if it is seen to prompt.
        self.assert_allowed("cd /Users/rachel/coding/aligned && ls docs")

    def test_cd_then_absolute_grep(self):
        self.assert_allowed("cd /Users/rachel/coding/aligned && rg -n x /Users/rachel/coding/aligned/docs")

    def test_cd_then_absolute_find(self):
        self.assert_allowed("cd /Users/rachel/coding/aligned && find /Users/rachel/coding/aligned -name pom.xml")

    def test_pattern_is_not_read_as_a_path(self):
        # `x` is the pattern; the only path operand is absolute.
        self.assert_allowed("cd /Users/rachel/coding/aligned && grep -rn x /Users/rachel/coding/aligned/docs")

    def test_chain_inside_quotes_is_data(self):
        self.assert_allowed('echo "a && b"')

    def test_cd_chain_inside_quotes_is_data(self):
        self.assert_allowed('echo "cd /tmp && grep -rn x ."')

    def test_piped_grep_reads_stdin_not_cwd(self):
        # Seen on 2026-10-14: a git show piped into grep was read as a cwd read.
        self.assert_allowed(
            "cd /Users/rachel/coding/aligned/m3-services && git show HEAD:pom.xml | grep -n version"
        )

    def test_piped_rg_reads_stdin_not_cwd(self):
        self.assert_allowed("cd /Users/rachel/coding/aligned && git log --oneline | rg -n fix")

    def test_export_chain_is_exempt(self):
        self.assert_allowed("export FOO=1; npm run test:dev")

    def test_source_chain_is_exempt(self):
        self.assert_allowed("source ~/.zshrc && npm run test:dev")

    def test_env_prefix_reaches_the_permission_layer(self):
        # An env var cannot be inlined, so denying it offers no rewrite.
        self.assert_allowed("CLIENT_LOCALE=usr npm run test:dev")

    def test_git_dir_prefix_reaches_the_permission_layer(self):
        self.assert_allowed("GIT_DIR=/x/.git GIT_WORK_TREE=/x git fetch origin dev")


class DeniedBareAssignment(unittest.TestCase):
    def assert_denied_assign(self, command: str) -> None:
        out = run_hook(command)
        self.assertIsNotNone(out, f"expected a deny for: {command}")
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("Inline the value", out["permissionDecisionReason"])

    def test_path_alias_then_semicolon(self):
        self.assert_denied_assign("R=/Users/rachel/coding/aligned/sp-ux-service; rg -n x $R/src")

    def test_two_aliases(self):
        self.assert_denied_assign("W=/Users/rachel/coding/aligned; R=$W/sp-ux-service; rg -n x $R/src")

    def test_space_before_the_semicolon(self):
        self.assert_denied_assign("R=/Users/rachel/coding/aligned ; rg -n x $R/src")

    def test_double_quoted_value_with_spaces(self):
        # Seen from a code-review subagent on 2026-10-14.
        self.assert_denied_assign(
            'G="git -C /Users/rachel/coding/aligned/m3-services"; R=origin/x; git -C /a show "$R"'
        )

    def test_single_quoted_value_with_spaces(self):
        self.assert_denied_assign("G='git -C /a'; $G show HEAD")


class DeniedRelativeReadUnderCd(unittest.TestCase):
    def assert_denied_cd(self, command: str, cd_target: str) -> None:
        out = run_hook(command)
        self.assertIsNotNone(out, f"expected a deny for: {command}")
        self.assertEqual(out["permissionDecision"], "deny")
        reason = out["permissionDecisionReason"]
        self.assertIn("absolute path", reason)
        self.assertIn(cd_target, reason, "the rewrite has to name the cd target")

    def test_the_case_this_guard_was_written_for(self):
        self.assert_denied_cd(
            'cd /Users/rachel/coding/aligned/m3-services && grep -rn "LINE_CHARGES_READ_ERROR" . '
            '2>/dev/null | head -20; echo "=== ErrorCodesEnum ==="; '
            "find . -name ErrorCodesEnum.java",
            "/Users/rachel/coding/aligned/m3-services",
        )

    def test_dot_path(self):
        self.assert_denied_cd(
            "cd /Users/rachel/coding/aligned && grep -rn useM3 .", "/Users/rachel/coding/aligned"
        )

    def test_bare_relative_path(self):
        self.assert_denied_cd(
            "cd /Users/rachel/coding/aligned && rg -n useM3 docs", "/Users/rachel/coding/aligned"
        )

    def test_implicit_cwd_when_no_path_is_given(self):
        self.assert_denied_cd(
            "cd /Users/rachel/coding/aligned && rg -n useM3", "/Users/rachel/coding/aligned"
        )

    def test_find_with_relative_path(self):
        self.assert_denied_cd(
            "cd /Users/rachel/coding/aligned && find . -name pom.xml", "/Users/rachel/coding/aligned"
        )

    def test_find_with_no_path(self):
        self.assert_denied_cd(
            "cd /Users/rachel/coding/aligned && find -name pom.xml", "/Users/rachel/coding/aligned"
        )

    def test_piped_grep_with_a_relative_file_still_reads_it(self):
        self.assert_denied_cd(
            "cd /Users/rachel/coding/aligned && echo x | grep -n x docs/README.md",
            "/Users/rachel/coding/aligned",
        )

    def test_cd_later_in_the_chain(self):
        self.assert_denied_cd(
            "echo start; cd /Users/rachel/coding/aligned; grep -rn useM3 src",
            "/Users/rachel/coding/aligned",
        )


if __name__ == "__main__":
    unittest.main(verbosity=1)
