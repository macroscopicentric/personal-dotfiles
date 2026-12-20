#!/usr/bin/env bash
# Runs every hook test suite in this directory.
#
# A hook that fails to start is treated as "no opinion" — the command runs and
# nothing says the guard was skipped. That is invisible from inside a session,
# so run this after touching any hook.
#
#   ~/.claude/hooks/tests/run.sh
#
# Pins the same interpreter the hooks do, so a suite cannot pass under a newer
# python than the one that will actually run them.
set -uo pipefail

cd "$(dirname "$0")" || exit 1
fails=0

for suite in test_*.py; do
  [ -e "$suite" ] || continue
  echo "=== $suite"
  /usr/bin/python3 "$suite" || fails=$((fails + 1))
  echo
done

if [ "$fails" -eq 0 ]; then
  echo "all suites passed"
else
  echo "$fails suite(s) failed"
  exit 1
fi
