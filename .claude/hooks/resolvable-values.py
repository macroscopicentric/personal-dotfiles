#!/usr/bin/env /usr/bin/python3
"""PreToolUse(Bash) hook: reject commands whose target value is not written in them.

The permission layer matches a command by its text. A value the text does not
contain cannot be matched, so the call prompts no matter which allow rules are in
force. Two shapes hide a value that way, and both have the same cure: write the
value where it is used.

A leading alias hides it behind a variable. In `R=/long/path; rg x $R` the `rg`
half matches `Bash(rg *)` and nothing matches `R=/long/path`, so the whole call
prompts. Inlining the value gives a single command the prefix rules cover.

A `cd` hides a path behind cwd state. In `cd /abs/path && grep -rn x .` the `.`
resolves only at runtime, and while any `Read()` deny rule exists the layer has to
prove the read misses it, so it asks instead. Seatbelt already blocks the denied
paths for Bash, so this prompt costs attention and buys nothing. Passing the
absolute path as the argument removes it.

Chains are otherwise left alone. The layer splits a command on shell operators and
matches each subcommand independently, so `npm test && npm run lint` is approved
when `Bash(npm *)` covers both halves. Deny and ask rules still apply when any one
subcommand matches them, so a push gate fires inside a chain.

Only `grep`, `rg` and `find` are guarded. Which commands the layer treats as a file
read is not published, so the set holds what has been seen to prompt. Widen it when
a new one shows up; a missing entry costs one prompt, a wrong entry blocks a command
that was fine.

Exempt: `source`, `.` and `export`. Those set up shell state that does not persist
between Bash calls, so they genuinely have to share one invocation. An env prefix is
left alone too — in `CLIENT_LOCALE=usr npm run test:dev` the variable has to reach
the command's environment, so there is nothing to inline.

`git -C` is the same class of problem but a git one, and it is not handled here.
The deny rules in settings.json cover the dangerous `git -C` forms directly.
"""

import json
import re
import shlex
import sys

# Env setup has to share one shell, so a chain starting with it is legitimate.
STATE_SETUP = re.compile(r"\A\s*(?:source\s|\.\s|export\s)")

# A leading NAME=value used as an alias: the `;` is what marks it as one. The value
# may be quoted and hold spaces, as in `G="git -C /repo"; $G show`.
BARE_ASSIGN = re.compile(r"""\A\s*[A-Za-z_][A-Za-z0-9_]*=(?:"[^"]*"|'[^']*'|\S*)\s*;""")

SPLITTERS = {"&&", "||", ";", "|", "&", "|&", "\n"}
REDIRECTS = {">", ">>", "<", "<<", "2>", "&>", ">&"}

# Commands observed to prompt on a relative path once a Read() deny rule exists.
READ_COMMANDS = {"grep", "rg", "find"}

# grep and rg take the pattern first; find takes paths first, before its predicates.
PATTERN_FIRST = {"grep", "rg"}

ASSIGN_REASON = (
    "A leading VAR=value alias never matches a prefix rule, so this prompts even when "
    "the command after the semicolon is allowed. Inline the value instead of aliasing "
    "it. (An env var the command actually needs is fine as a prefix: `VAR=value cmd`.)"
)


def cd_reason(cd_target: str, read_cmd: str) -> str:
    return (
        f"A relative path under `cd` prompts while a Read() deny rule exists, because the "
        f"permission layer cannot resolve it to prove the read is safe. Drop the `cd` and "
        f"pass `{read_cmd}` an absolute path built from the cd target: {cd_target}. "
        f"(Subagents have to do it this way — their cwd does not persist between calls.)"
    )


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


def tokenize(raw: str):
    """Shell tokens with operators kept and quoted text left intact, or None."""
    lexer = shlex.shlex(raw, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:
        return None


def subcommands(tokens):
    """Yield (operator before it, tokens) for each subcommand."""
    current = []
    before = None
    for token in tokens:
        if token in SPLITTERS:
            if current:
                yield before, current
            current = []
            before = token
        else:
            current.append(token)
    if current:
        yield before, current


def strip_redirects(args):
    """Drop `> file`, `2> file` and the fd digit that can precede them."""
    kept = []
    skip_next = False
    for index, token in enumerate(args):
        if skip_next:
            skip_next = False
            continue
        if token in REDIRECTS:
            skip_next = True
            continue
        following = args[index + 1] if index + 1 < len(args) else None
        if token.isdigit() and following in REDIRECTS:
            continue
        kept.append(token)
    return kept


def path_args(name: str, args, piped: bool = False):
    """The tokens the command will treat as paths.

    A piped grep or rg with no path reads stdin, not cwd, so it has none.
    """
    args = strip_redirects(args)
    if name == "find":
        # Everything up to the first predicate, e.g. `find . -name X` -> ["."].
        paths = []
        for token in args:
            if token.startswith("-"):
                break
            paths.append(token)
        return paths or ["."]
    operands = [token for token in args if not token.startswith("-")]
    if name in PATTERN_FIRST and operands:
        operands = operands[1:]  # The first operand is the pattern, not a path.
    if not operands and piped and name in PATTERN_FIRST:
        return []
    return operands or ["."]  # No path means the command reads cwd.


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)

    raw = (payload.get("tool_input") or {}).get("command") or ""
    if STATE_SETUP.search(raw):
        sys.exit(0)

    if BARE_ASSIGN.search(raw):
        deny(ASSIGN_REASON)
        return

    tokens = tokenize(raw)
    if tokens is None:
        sys.exit(0)

    cd_target = None
    for before, parts in subcommands(tokens):
        name = parts[0]
        if name == "cd":
            cd_target = parts[1] if len(parts) > 1 else "$HOME"
            continue
        if cd_target is None or name not in READ_COMMANDS:
            continue
        piped = before in ("|", "|&")
        if any(not path.startswith("/") for path in path_args(name, parts[1:], piped)):
            deny(cd_reason(cd_target, name))
            return


if __name__ == "__main__":
    main()
