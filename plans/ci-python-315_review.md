# Review: ci-python-315

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `d76947f`; snapshot: `/tmp/bsc-review/ci-python-315-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `ci-python-315-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-ci-coverage`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T19:30:30Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: Replaces the accepted ci-coverage change, at the user's request: the project runs on Python 3.15 alone. CI's quality and test jobs use 3.15 (one test job, test (3.15), with --cov always); requires-python >=3.15, ruff target py315, mypy python_version 3.15; .python-version pins 3.15 for local uv; uv.lock regenerated for the new floor (no package version changes, only older-Python wheels and markers dropped); AGENTS.md names the new required checks. ruff's py315 target reformats two except clauses into the unparenthesized form (PEP 758).
- Changed areas and affected producers and consumers: .github/workflows/ci.yml, pyproject.toml, .python-version, uv.lock, AGENTS.md, two src files reformatted.
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged | pass (1163) | | bsc-implementer-3; the CI test command (pytest -n 4 -m '' --cov) on 3.15: result appended below.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Job names and matrix match AGENTS.md and the header comment | reading | n/a | |
  | Lock changes only drop entries | git diff uv.lock | n/a | no version lines changed |

- Settled decisions (do not re-report): Dropping 3.12 and 3.14 is the user's decision. main's branch protection will be changed by the implementer to require quality and test (3.15) with the user's approval; until then this PR's checks do not satisfy the old required names.
- Known limitations and out of scope: Branch protection is a GitHub setting, outside the diff.

- CI test command on Python 3.15, staged tree: `uv run --locked pytest -q -n 4 -m '' --cov`: 1166 passed, total coverage 93.80% (floor 92%), 397 s.

## Verdict, round 1 — accepted

Reviewer `bsc-reviewer-2`, loop `ci-python-315-1`. No blocking findings in the staged change.

Parsed the workflow and project configuration. Both CI jobs use Python 3.15, with a single test matrix entry and the full suite under coverage. The local pin, Python floor, Ruff target, mypy version and 92% coverage floor agree with the intended configuration. Reconstructed the previous lockfile from the staged diff and verified both Git blob hashes and all 86 package versions. `uv lock --check --offline` passed on CPython 3.15.2, which also compiled both changed Python files.

The implementer reports 1,166 tests passing at 93.80% coverage on Python 3.15. Updating the required GitHub check names remains outside this review.
