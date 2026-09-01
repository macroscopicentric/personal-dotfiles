@/Users/rachel/.claude/base.md

## Doc locations in personal projects

Design docs live at the repo top level (`ARCHITECTURE.md`, `DESIGN.md`); implementation plans live in `docs/plans/YYYY-MM-DD-<topic>.md`. Never create `docs/superpowers/**` — skill-default paths (superpowers writing-plans/brainstorming) lose to this preference.

## Python stack (personal projects)

Reference implementation of these practices: `~/coding/job_hunt_2023/datadog/structured-log-alerting`.

- **Environment:** pyenv for interpreters, Poetry for deps/packaging/scripts (not uv, not pip-tools). Flat package layout (`packages = [{include = "pkg_name"}]`), not src-layout. CLI entrypoints via `[tool.poetry.scripts]`.
- **Typing is required, not optional.** All code fully type-hinted (params, returns, attributes); mypy runs as part of the standard check loop. Don't write untyped Python and offer to "add types later."
- **Testing:** pytest. Recorded HTTP fixtures via vcrpy when APIs are involved.
- **Formatting/linting:** black + mypy (not ruff, unless she asks).

## Ruby stack (personal projects)

- **Environment:** rbenv for interpreters (`.ruby-version` per project), Bundler for deps.
- **Testing:** RSpec (specs are the preferred test style generally, accepted as Ruby-only).
- **Linting:** RuboCop, wired as a pre-commit hook (`scripts/install-hooks.sh` pattern).

## Personal info in public files

Never put Rachel's email address (or other personal contact info) in files that can appear publicly — package metadata, docs, code comments — unless the format absolutely requires it. Author fields get her name only.

## Fix it right, not around

base.md's "Friction is signal, not noise" applies with extra force here. Rachel does local personal development rarely, so deferred maintenance compounds and trips her up next time. When a broken toolchain, stale install, or dual package manager surfaces mid-task, expect to pause and fix it properly rather than skirting it.
