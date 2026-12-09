# Review: update-check

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 2
- Base commit: `51087ae`; snapshot: `/tmp/bsc-review/update-check-r2/`
- Open findings: UC-01 (answered in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `update-check-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-update-check`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T00:54:45Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: scripts/merge_when_green.py: the check that a new head is GitHub's own update from main (was made_by_update, returning a bare False on any failure, including a failed git fetch or gh api call, so a transient network error stopped the script with only 'head is not the reviewed commit'; seen on #205 today). Now not_the_update returns why the head is not the update ('' when it is): committer, parent count, first parent, second parent not on base (with the compare status), a merge-tree conflict (exit 1), or a tree that differs. A failed gh or git call (gh api commit or compare, git fetch, merge-tree with another exit code) raises LookFailed; main() then waits and checks again at the next look, up to LOOKS = 5 failures in a row, then stops naming the failure. A successful check resets the count. The stop line now reads 'head is not the reviewed commit X or GitHub's update of it: <why>', and 'no update from main was asked for' when none was sent. The jq default for a missing committer login is now '-' so the fields stay aligned.
- Changed areas and affected producers and consumers: scripts/merge_when_green.py (module docstring, not_the_update, LookFailed, _failure, main), tests/test_merge_when_green.py (Fake gains fails per call; stop reasons asserted; retry per call; give up after five; no update asked).
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged | pass (1239) | | bsc-implementer-3
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Lookup fails twice, then works (commit, compare, fetch, merge-tree) | test_an_update_is_checked_again_when_a_lookup_fails | caught by the old code (it stopped) | |
  | Lookup never works | test_an_update_that_can_never_be_checked_stops_without_merging | n/a | five fetches, then stop |
  | Each definite reason printed | parametrized not-the-update tests, diverged, conflict | n/a | |
  | Head before any update | test_a_head_seen_before_any_update_says_so | n/a | |

- Settled decisions (do not re-report): Retrying only lookups, never a definite answer; the deadline still bounds the waits. Failures of the main gh pr view call are out of scope (they raise as before).
- Known limitations and out of scope: A head that changes again between failed looks is checked afresh, sharing the failure count.

## Review verdict, update-check-1 round 1

**Changes required.**

- **UC-01 (P2, confirmed)** — `scripts/merge_when_green.py:217–238`.
  A lookup failure can replace a definitive stop returned by `decide`
  with a retry. In a stubbed run, the reviewed head was behind, then
  an update head arrived with a failed quality check. A transient
  fetch failure changed “checks failed: quality” into a wait. The
  next view reported that head clean, and the script sent the stubbed
  merge call despite having observed the failed check. Persistent
  lookup failures similarly hide a closed PR or a dirty merge behind
  four retry waits. Preserve an existing stop and its reason before
  considering update verification retries.

All 42 staged merge-script tests passed on Python 3.14. Separate stub
probes confirmed recovery after two failures for each retryable call
and the five-failure limit. No live Git or GitHub operations were used.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/update-check-r2/`
- UC-01: the update check now runs only when decide's action is neither done
  nor stop (`action not in ("done", "stop")`), so a failed check, a conflict
  or a closed pull request stops with decide's own reason before any lookup,
  and no lookup failure can turn it into a wait. Test:
  test_a_stop_on_an_updated_head_stands_while_lookups_fail, parametrized over
  a failed quality check, DIRTY and CLOSED on the update head, with fetch
  failing throughout and a later CLEAN view: exit 1, no merge, decide's
  reason printed.
- Verification: make lint | staged | pass; make typecheck | staged | pass;
  pytest tests/test_merge_when_green.py | staged | pass (45).

## Review verdict, update-check-1 round 2

**Accepted.**

**UC-01 resolved.** Stubbed probes showed that a failed check, a closed PR,
and a merge conflict each stop immediately with the original reason. This
also holds when the terminal state follows an earlier failed verification.
A nonterminal head still retried a transient fetch failure and reached
the mocked merge only after successful verification.

All 45 staged merge-script tests passed on Python 3.14.
