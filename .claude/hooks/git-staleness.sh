#!/usr/bin/env bash
# SessionStart: report how stale this checkout is, so a session does not start
# reasoning from a lagging ref. Read-only and best-effort — it must never block
# a session start, so every step degrades to silence rather than an error.
set -uo pipefail

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0

# Only print when something is actually stale. Required for attaching to frequent
# events — a line on every git command is noise that gets tuned out.
only_if_stale=0
[ "${1:-}" = "--only-if-stale" ] && only_if_stale=1

# Throttle the fetch. This hook fires on frequent events, and a network round trip
# before every git command is not worth a number that changes every few minutes.
# The marker lives in the common dir so all worktrees of a repo share one clock.
max_age_min=${GIT_STALENESS_FETCH_AGE_MIN:-10}
marker="$(git rev-parse --git-common-dir 2>/dev/null)/.claude-staleness-fetch"
if [ -z "$(find "$marker" -mmin "-${max_age_min}" 2>/dev/null)" ]; then
  # No --all and no --recurse-submodules: a recursive fetch across this monorepo's
  # submodules has hung for minutes on a vanished ref, and a hook that hangs delays
  # whatever triggered it.
  if command -v timeout >/dev/null 2>&1; then
    timeout 20 git fetch --quiet origin >/dev/null 2>&1
  else
    git fetch --quiet origin >/dev/null 2>&1
  fi
  touch "$marker" 2>/dev/null
fi

branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null)

# Compare against the repo's DEFAULT branch, not the branch's own upstream. On a
# feature branch the upstream is that branch's remote copy, which always reports
# "0 behind" and says nothing about the base the branch will merge into — the exact
# blind spot this hook exists to close. Resolve it rather than assuming: qom-meta
# uses main, sp-fe uses dev, sp_infra_pipelines uses master.
base=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null)
[ -n "$base" ] || base=$(git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null)
[ -n "$base" ] || exit 0

behind=$(git rev-list --count "HEAD..$base" 2>/dev/null)
ahead=$(git rev-list --count "$base..HEAD" 2>/dev/null)
dirty=$(git status --porcelain 2>/dev/null | grep -c . | tr -d ' ')

# Unpushed commits, reported only when the branch tracks something other than the
# base — otherwise it would restate `ahead`.
unpushed=""
upstream=$(git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}' 2>/dev/null)
if [ -n "$upstream" ] && [ "$upstream" != "$base" ]; then
  n=$(git rev-list --count "$upstream..HEAD" 2>/dev/null)
  [ "${n:-0}" != "0" ] && unpushed=" | unpushed: $n"
fi

# git worktree list counts the main checkout as a row, so subtract it.
worktrees=$(git worktree list 2>/dev/null | grep -c . | tr -d ' ')
worktrees=$(( worktrees > 0 ? worktrees - 1 : 0 ))

if [ "$only_if_stale" = "1" ] && [ "${behind:-0}" = "0" ] && [ -z "$unpushed" ]; then
  exit 0
fi

printf 'GIT: %s | vs %s: %s behind, %s ahead%s | uncommitted: %s | worktrees: %s\n' \
  "$branch" "$base" "${behind:-?}" "${ahead:-?}" "$unpushed" "${dirty:-0}" "$worktrees"
