# Review: merge-clean

## Current state

- Status: ready for reviewer
- Next action: reviewer, round 1
- Base commit: `fb2312cc0d8c482110714eb41fa93cb537e6fa23` (main); snapshot: `/tmp/bsc-review/merge-clean-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `merge-clean-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-merge-clean`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T00:47Z`

## Handoff, round 1

- Tree: `1f5d2576517a7d1983b7f6a641386fb14ef1a5df`
- Tier: Critical (the merge gate)
- Intended behavior and acceptance criteria: the user approved (2026-12-11) a
  narrow widening of the standing-approval check in `scripts/merge_when_green.py`.
  A reviewed pull request whose `--head` commit is not the accepted tree now passes
  only when all hold:
  1. every file the pull request changes against main (merge-base of main's tip and
     the head) is byte-identical between the reviewed commit and the head;
  2. every commit from the head back along first parents to the reviewed commit (the
     first whose files, review file aside, are the accepted tree) is a two-parent
     merge whose second parent is on main and whose tree equals
     `git merge-tree --write-tree` of its parents (no conflict, no edit);
  3. CI is green on that exact head (unchanged: every merge already requires it).
  Otherwise it refuses as before, the old message followed by the rule's reason.
  A pass is logged: "`<sha>` approved by the merged-main rule: ...".
- Changed areas: `not_approved` (reviewed branch) calls the new `only_main_merged`;
  new constant `MERGES` (20) bounds the walk; module docstring. Tests in
  `tests/test_merge_when_green.py`: unit tests of `only_main_merged` on a fake
  commit graph (`Graph`), and two end-to-end runs of `main` (`MergedMain`).
- Pattern inventory: the GitHub update path (`not_the_update`, web-flow merges after
  the script's own update request) is unchanged and separate; this rule covers merges
  of main pushed before the script starts.
- Verification: `make check` | staged tree above | 1806 passed | slow tests
  deselected | `bsc-implementer-4`.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | two clean merges of main after the reviewed commit pass | `test_the_merged_main_rule_takes_clean_merges_of_main_after_the_reviewed_commit` | caught | |
  | merge tree edited | `test_the_merged_main_rule_refuses_anything_else` | caught | |
  | conflict resolved by hand | same | caught | |
  | second parent not on main | same | caught | |
  | a non-merge commit after the review | same | caught | |
  | no commit matches the accepted tree | same | caught | |
  | a PR file differs from the reviewed commit | same | caught | |
  | walk limit | `test_the_merged_main_rule_stops_after_its_limit` | caught | |
  | end to end: merges and logs; refuses an edited merge | `test_a_head_with_main_merged_in_cleanly_merges_and_says_why`, `test_a_head_with_an_edit_in_its_merge_of_main_stops` | caught | |
  | git failures other than exit 1 | not exercised | | raise CalledProcessError, turned into `LookFailed` by `not_approved`'s handler |

- Settled decisions (do not re-report): the rule applies only to reviewed pull
  requests (a Review: line with an accepted verdict at the head); a pull request with
  no changed files against main passes condition 1 trivially.
- Known limitations and out of scope: AGENTS.md text on the merge script is not
  changed here.

## Verdict, merge-clean-1, round 1

- MC-01 (confirmed, blocking), `scripts/merge_when_green.py:439` and `tests/test_merge_when_green.py:1020`. A differing head with zero or one parent can already be refused from local objects, but the new fallback looks up and fetches main before checking the head's parents. The existing synthetic-repository test now makes a real GitHub request and raises `LookFailed` when offline instead of reporting the accepted-tree difference. The test passes against the base version. Check the local preconditions before requesting main and keep the test independent of GitHub.
- MC-02 (confirmed, blocking), `scripts/merge_when_green.py:444`. The walk validates its twentieth merge and advances to the reviewed commit, then exits through the loop's failure path without comparing that commit to the accepted tree. In a local synthetic Git history with an unchanged reviewed file and clean merges of main, 19 merges pass and exactly 20 fail with “no reviewed commit within 20 merges.” Compare the final candidate at the stated bound.

Verification on the supplied snapshot passed the reverse staged-diff check. Of the 128 targeted tests, 127 passed and one failed as described above. I reproduced the limit failure separately with real Git operations in a synthetic local repository.

- Verdict: changes required

## Handoff, round 2

- Tree: `f43627428b9798bb739d5931cab1c542f3c10895`; snapshot `/tmp/bsc-review/merge-clean-r2/`
- MC-01: main's tip is looked up and fetched only when a merge's second parent must
  be checked (`main_tip()` inside `only_main_merged`), so a head with zero or one
  parent is refused from local objects; new test
  `test_a_head_that_is_no_merge_is_refused_without_asking_github`.
- MC-02: the walk runs `MERGES + 1` times and compares the commit reached after the
  last allowed merge before refusing; `test_the_merged_main_rule_follows_up_to_its_limit_and_no_further`
  checks exactly `MERGES` merges pass and `MERGES + 1` do not.
- Verification: `make lint` passed, `make typecheck` passed,
  `tests/test_merge_when_green.py tests/test_merge.py` 171 passed; full `make check`
  before the commit.

## Verdict, merge-clean-1, round 2

- MC-01 and MC-02 are resolved. The offline rejection test passes. In a synthetic local Git repository, histories with 19 and 20 clean merges passed and one with 21 was refused.
- MC-03 (confirmed with an injected fetch failure, blocking), `scripts/merge_when_green.py:464`. The lazy `main_tip()` call runs inside the handler that treats exit status 1 from `git merge-base --is-ancestor` as an ancestry mismatch. When fetching main returns status 1, the gate says the second parent is “not on main” even though the ancestry command never ran. This turns a failed lookup into a final refusal and skips the review-check retry. Resolve main's tip outside the ancestry command's exception handler so the lookup failure reaches `not_approved`'s `LookFailed` wrapper.

Verification on the supplied snapshot passed 171 targeted tests and the reverse staged-diff check. The local Git limit probe and the injected fetch failure were separate from those tests.

- Verdict: changes required

## Handoff, round 3

- Tree: `31a28bb880c26fb649fc732d226461a3403e214c`; snapshot `/tmp/bsc-review/merge-clean-r3/`
- MC-03: `main_tip()` now runs before, and outside, the `try` around
  `git merge-base --is-ancestor`, so a failed lookup or fetch raises out of
  `only_main_merged` and reaches `not_approved`'s `LookFailed` handler (retried).
  New test `test_a_failed_lookup_of_main_is_not_taken_for_a_commit_off_main`.
- Verification: `make lint`, `make typecheck` passed;
  `tests/test_merge_when_green.py tests/test_merge.py` 172 passed.

## Verdict, merge-clean-1, round 3

- MC-03 is resolved. In a simulated full run, a fetch of main returned status 1 on the first attempt. The gate logged a review-check failure, retried, and sent its single simulated merge request for the pinned head only after the second attempt succeeded.
- No blocking findings remain. Verification on the supplied snapshot passed all 172 targeted tests and the reverse staged-diff check.

- Verdict: accepted
