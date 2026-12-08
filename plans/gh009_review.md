# Review: gh009

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `2c47fb2`; snapshot: `/tmp/bsc-review/gh009-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `gh009-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-gh009`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T23:36:51Z`

## Handoff, round 1

- Tier: Light
- Intended behavior and acceptance criteria: Answers GH-009 from the gh-tools review (#185): after a merge, scripts/merge_when_green.py prints a local cleanup command, git update-ref -d refs/heads/<branch> <head>, for the user to paste. Git allows ; $ backticks quotes & | ( ) < in branch names, so an unquoted name could run commands when pasted. The ref is now passed through shlex.quote.
- Changed areas and affected producers and consumers: scripts/merge_when_green.py (import shlex; the cleanup message), tests/test_merge_when_green.py (one new test; imports sorted).
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged | pass (1231) | | bsc-implementer-3
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Quoted command splits back to the exact ref | new test, fails without the fix | n/a | |

- Settled decisions (do not re-report): Only the printed text changes; the script runs no local cleanup itself, and the remote delete already passes the branch as a list argument (no shell). The test name was checked with git check-ref-format --branch (git rejects spaces, so the name has none).
- Known limitations and out of scope: None.

## Review verdict, gh009-1 round 1

**Accepted.**

With Git and GitHub calls stubbed, the printed cleanup command parsed back to
the exact full ref and expected commit for ordinary branch names and
Git-valid names containing shell punctuation. The remote deletion retained its
expected-commit lease argument, and the already-gone, moved and fork paths
behaved as documented. The implementer reported `make check` passing 1231 tests.
