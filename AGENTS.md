# graylog-sdm

Development standards for all agents and humans working in this repo.

## Purpose

This repo is the authoritative source for the Graylog Security Data Model (SDM): field schema, GIM (Graylog Information Model) classes/categories/subcategories/event types, and reserved values. Downstream repos (e.g. graylog-project-illuminate) consume it; they never edit it.

## Layout

```
AGENTS.md                      # canonical dev standards (this file)
CLAUDE.md                      # imports AGENTS.md and .github/copilot-instructions.md
.github/
  copilot-instructions.md      # repo-wide review standards
  instructions/*.instructions.md  # path-scoped review standards
src/sdm/{infomodels,schema,config}/   # SDM source data
graylog-sdm.flprj              # MadCap Flare project (docs team)
Project/                       # Flare project files (docs team)
Content/                       # Flare topics and resources (docs team)
  SDM/                         # committed MadCap build output; never hand-edit
tools/build_sdm/               # build-sdm package; configs/ incl. MadCap plugin config
tests/
docs/
  decisions/NNNN-*.md          # ADRs (authoritative)
  contributing.md              # how to change the SDM; commands, lint rules, CI
  plans/                       # active plans and archive
  proposals/                   # changes awaiting a decision
  templates/category.toml.template
build/sdm_artifacts/<Plugin>/  # other plugin output, gitignored
```

## Source of truth rules

- Edit SDM definitions only under `src/sdm/`. Never "fix" SDM content in a downstream repo.
- Never hand-edit `Content/SDM/`. Regenerate it with `build-sdm build` whenever the source changes, and commit the result with the source change. It holds only build output; `check-generated` fails on anything else there.
- The Flare project (`graylog-sdm.flprj`, `Project/`, and `Content/` outside `Content/SDM/`) belongs to the docs team and is edited in Flare. See ADR 0007.

## Conventions

- Meta fields (`title`, `description`, etc.) use US-ASCII printable characters only and are written for a technical audience.
- Class, category, subcategory and event type names are lowercase `a-z` words separated by underscores.
- Subcategory and event type names are unique across the whole GIM, except `default`.
- The `default` subcategory is always number `99`.
- See `.github/instructions/sdm-data.instructions.md` for the full field classification rules.

## Change policy

- Classify every change as **additive**, **deprecation**, or **breaking**.
- Breaking changes (rename, removal, type change) require an `sdm_version` bump.
- Never reuse a removed field name or GIM code for a different meaning.

## Commands

For file shapes, examples and how to fix each kind of CI failure, see `docs/contributing.md`.

- Set up: `uv sync`
- Build: `uv run build-sdm build`. Writes `Content/SDM/` (committed) and `build/sdm_artifacts/<Plugin>/` (gitignored).
- Check generated output is fresh: `uv run build-sdm check-generated`. If it fails, run the fix commands it prints from the repo root: a rebuild, plus `git rm` for each stale file, which the build never deletes.
- Tests: `uv run pytest`. If a change alters plugin output on purpose, refresh the snapshots with `uv run pytest tests/test_golden_outputs.py --update-golden` and commit `tests/golden/` with the change.
- Lint and types: `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`
- Validate SDM data: `uv run build-sdm validate --base-ref origin/main`. Violations already on `origin/main` are warnings; new ones fail, and so does any rule whose violation count goes up. Without `--base-ref`, every violation is an error, so plain `validate` exits 1 on the current data.
- Format TOML: `uv run taplo fmt`; check with `uv run taplo fmt --check`.

Before claiming work is done, run the commands above that are available and confirm they pass.

## CI

`.github/workflows/ci.yml` runs on every PR into `main` or a version branch (`7.1`, `10.3`: digits, a dot, digits), on every push to those branches, and on demand. CI never commits; fix failures locally and push. Retargeting a PR doesn't start a run; push a commit, or close and reopen the PR. Each job, and how to reproduce it locally:

| Job | Runs | Locally |
|---|---|---|
| `data-lint` | TOML formatting, then `validate` against the PR's base branch (on a push, the commit before the push) | `uv run taplo fmt --check` and `uv run build-sdm validate --base-ref origin/main` (or `origin/<version>` for a PR into a version branch) |
| `generated-fresh` | `check-generated`; on failure, the fix goes in the job summary | `uv run build-sdm check-generated` |
| `python-qa` | ruff, ruff format, mypy, pytest | `uv run ruff check`, `uv run ruff format --check`, `uv run mypy`, `uv run pytest` |

`main` and the version branches require `data-lint` and `python-qa` to pass on a branch that is up to date with the PR's base branch; `generated-fresh` is not required yet (follow-up F3). Don't merge with `generated-fresh` failing either. When another PR merges first, GitHub blocks yours as out of date. Either use "Update with rebase" on the PR, which rebases and pushes for you, or locally run `git fetch origin`, `git rebase origin/<base>` (`origin/main`, `origin/7.1`, ...) and `git push --force-with-lease`. Either way CI runs again.

Keep the job names stable: required status checks select jobs by name. If a required job is renamed, GitHub keeps waiting for the old name and every PR stays blocked, so a rename must update the required checks in the same change.

## Plans and decisions

- Durable decisions live in `docs/decisions/` (ADRs) and are authoritative.
- Each active plan has its own directory, `docs/plans/<name>/`. A plan is work intent, not fact; when a plan and the code disagree, the code wins.
- `docs/plans/archive/` is history only. Don't use it as current guidance unless asked about history.
- For plan conventions, see `docs/plans/README.md`.
