# Review: pattern-order

## Current state

- Status: complete
- Next action: none; accepted in round 2 (merge with main)
- Base commit: `ebdc582554c3fae0cbef514b7213c67e5a3ca7a7`; snapshot: `/tmp/bsc-review/pattern-order-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `pattern-order-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-pattern-order`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T23:25Z`

## Handoff, round 1

- Tree: `0ce0d89651ee64de237055b656224d6f3d1adaaa`
- Tier: Small
- Intended behavior and acceptance criteria:
  - Geoff could not see the order of "What the crashes at these corners
    share". The patterns are ordered by how many listed corners share each,
    then by crashes, then by label (`actions/facts.py`, unchanged), but each
    line led with its crash count, so a pattern with more crashes below one
    with fewer looked out of place.
  - The intro now says the order: "They are in order of how many corners
    share each, then of how many crashes."
  - Each line leads with its corners: "**Label**: at N of the listed
    corners; C of the T bike crashes (S%)." The facts hold no total of
    listed corners, so the line says "of the listed corners" rather than
    "of the 5".
  - The section is shared by the full report, the residents' version and
    the briefing's fill part (`_patterns`), so all three change.
- Verification:
  - `make check` | staged tree | 1882 passed, coverage 93.59% | slow tests deselected | bsc-implementer
  - New `test_the_shared_patterns_say_their_order_and_lead_with_the_corners`
    (made-up figures): the intro's order sentence and the new line wording.
  - Changed expectation in the existing CRP-01 check (patterns counted in
    corners, not places): it pinned the old phrase "bike crashes at the
    listed corners ("; it now looks for " of the listed corners; " and still
    for no "listed places". Same intent, new wording.
  - Real-data trimmed build (3 cities, outside the repo): the briefings
    still print on 2 pages; I read the new section.
- Settled decisions (do not re-report): the order itself is kept (by corners
  first), Geoff's choice; only how it is said changes.
- Known limitations and out of scope: ties on corners and crashes are still
  broken by label, which the intro does not mention.

## Review, round 1

## Verdict, pattern-order-1, round 1

- No blocking findings. The wording matches the existing ranking by corner count and then crash count. Verified the shared section in the full report, residents’ report and optional briefing content with synthetic facts. All 15 targeted tests passed, including the case where the second pattern has more crashes but fewer corners.
- Verdict: accepted

## Handoff, round 2

- Tree: `5b2eaa877ff2396701cf6aa9bb76586006128db3`; snapshot: `/tmp/bsc-review/pattern-order-r2/`
- Why a round 2: the merge script stopped on a conflict with main after
  #364 (trips-once) merged. Both PRs added a new test function at the same
  place in `tests/test_actions.py`. I merged `origin/main` into the branch
  and kept both functions whole, this PR's first. No other file conflicted
  and no source line changed in the resolution.
- `staged.diff` is now the PR's change against the new main (what would
  merge); `merge-resolution.diff` is the merge's own staged diff.
- Checks: `make check` on the merged tree, 1883 passed (both new tests and
  the CRP-01 check included).

## Review, round 2

## Verdict, pattern-order-1, round 2

- No blocking findings. Both diffs checked cleanly against the merged snapshot. The resolution preserved the pattern-order and trips-once test functions and the revised CRP-01 assertion. All 23 targeted tests passed, including both formerly conflicting tests.
- Verdict: accepted
