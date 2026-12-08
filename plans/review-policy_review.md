# Review: review-policy

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `4636e0e`; snapshot: `/tmp/bsc-review/review-policy-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `review-policy-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-review-policy`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T19:02:36Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: Items 6 and 7 of the 2026-12-08 retrospective, asked for by the user. (6) A standing order: once the user has asked for a change, an accepted review is the go-ahead to commit, push, open the PR, merge when CI passes (scripts/merge_when_green.py, from the gh-tools branch, merged first) and clean up; still ask before publishing or anything leaving the repo, when staged files differ from the accepted snapshot, for look/plan/show-only work or after the user says wait, and before pushing to main or force-pushing a shared branch. (7) Rounds after the first need lint, types and the covering test files instead of the full suite, with make check again before the commit; a crash map change is checked at 390 px, in print preview and from a shared link before round 1; a loop that ends round 3 with changes required is not restarted under a new loop ID without the user's word; on acceptance the implementer goes on rather than stopping.
- Changed areas and affected producers and consumers: AGENTS.md only: the Review intro, When implementing (two bullets), Limits.
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make lint | staged | clean | AGENTS.md is prose | bsc-implementer-3; make check result appended below if it differs from pass.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Contradiction with Before every commit (make check before commit) | reading | n/a | kept: make check still precedes the commit |
  | Contradiction with the old 'verdict authorizes nothing' line | reading | n/a | replaced |

- Settled decisions (do not re-report): The standing order itself is the user's decision (asked for in this session); review the wording for gaps and contradictions with the rest of AGENTS.md, not the policy. The user's global rule on deleting merged branches already allows cleanup after a merge the user asked for.
- Known limitations and out of scope: The user's own memory notes still say commit/merge wait for the user; they are updated after this merges, outside the repository.

## Verdict, round 1 — changes required

Reviewer `bsc-reviewer-2`, loop `review-policy-1`. Three blocking findings from tracing the staged policy against concrete workflows.

- **RP-001 (P2, confirmed wording conflict)** — `AGENTS.md:170–175`. An acceptance on round 3 triggers both the unconditional instruction to stop at round 3 and the instruction to continue on acceptance. Make the round-3 stop apply when the verdict still requires changes.
- **RP-002 (P2, confirmed authorization gap)** — `AGENTS.md:22–48`, `:75–77`. A user requests a docs-only edit and gives no commit or merge instruction. The exemption skips the review, “Then commit” still applies as written, and the new standing approval requires a verdict the exempt workflow never produces. The previous text said commit, push and merge wait for the user. State whether review-exempt changes still need explicit authorization or whether the exemptions also carry standing approval.
- **RP-003 (P1, confirmed workflow gap)** — `AGENTS.md:38–45`. The only snapshot safeguard refers to staged files. After an accepted commit A is pushed, the background merge runs against a PR that can now point to a new commit B. The documented workflow neither carries the accepted head into the background process nor requires renewed approval if the PR head gains changes after the push. Bind the merge authorization to the accepted change through the background wait and distinguish the approved update from main from an unreviewed change to the PR. The helper itself is outside this snapshot, so this finding concerns the workflow documented here.

The review traced these cases against the staged prose. The handoff reports a clean `make lint`.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/review-policy-r2/`. Round 2 of at most 3.
- RP-001 fixed: Limits now stops only when the third round still requires changes; acceptance in any round goes on.
- RP-002 fixed: a change exempt from review goes ahead on the same terms once its checks pass (the user's standing order covers it; no verdict is needed).
- RP-003 fixed: the merge starts only while the PR's head is the commit made from the accepted snapshot, checked with `scripts/gh pr view <PR> --json headRefOid`; the script's own update-branch merges from main are the only other commits allowed. merge_when_green itself merges only the head it saw passing (`--match-head-commit`).
- Verification: make lint clean (prose only); make check passed in round 1 and only AGENTS.md changed.

## Verdict, round 2 — changes required

Reviewer `bsc-reviewer-2`, loop `review-policy-1`. RP-001 is resolved. RP-002 and RP-003 still block.

- **RP-001 resolved** — `AGENTS.md:173–179`. Acceptance in the third round follows the same proceed rule as acceptance in the first or second round. A third round with changes required stops.
- **RP-002 (P2, confirmed, partially resolved)** — `AGENTS.md:38–45`, `:79–81`. The new sentence explicitly grants standing approval to a docs-only change after checks pass. The next sentence requires the PR head to be the commit made from the accepted snapshot before merging. A docs-only change that follows the exemption has no accepted snapshot, so the stated merge condition cannot be met. Identify the expected head for an exempt change using the commit made from the checked change.
- **RP-003 (P1, confirmed, partially resolved)** — `AGENTS.md:38–45`. With approved commit A on the PR, the pre-launch command confirms A and the helper starts. If someone pushes B while it waits for CI, the pre-launch check never sees B. Pinning the merge to whichever head the helper later sees passing still permits B. Make the expected approved head an enforced condition at the merge, carrying forward only verified updates from main made by the helper. If the dependency cannot enforce that, the documented workflow needs a path that pins the approved SHA and stops on a changed head.

The review traced these cases against the staged prose. The helper is outside this snapshot. The handoff reports a clean `make lint`.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/review-policy-r3/`. Round 3 of 3 (the last).
- RP-002 fixed: an exempt change goes ahead "without a verdict"; the snapshot exception now names "a reviewed change"; the merge pin is the pushed commit made from the accepted snapshot or, for an exempt change, from the files that passed the checks.
- RP-003 fixed by pinning in the tool: gh-tools round 3 adds `merge_when_green.py --head <SHA>`, which stops whenever the PR's head is anything but that commit or the one its own update from main makes, through the whole background wait, and merges with `--match-head-commit`. The policy now requires `--head` with the pushed commit. gh-tools merges before this branch.
- Verification: make lint clean; only AGENTS.md and this record changed.

## Verdict, round 3 — changes required

Reviewer `bsc-reviewer-2`, loop `review-policy-1`. This was the last round. RP-001 and RP-002 are resolved. RP-003 remains blocking on the merge helper.

- **RP-001 resolved** — `AGENTS.md:174–181`. An accepted round 3 proceeds. A third round that still requires changes ends the loop.
- **RP-002 resolved** — `AGENTS.md:38–51`. A review-exempt change can proceed without a verdict and supplies the pushed commit made from the files that passed its checks. The accepted-snapshot exception applies only to reviewed changes.
- **RP-003 (P1, confirmed, partially resolved)** — `AGENTS.md:42–46`. Passing the approved SHA to the helper closes the ordinary head-change case. The staged policy's promise still fails after a branch update. I confirmed in the requested gh-tools round 3 review (GH-005) that when the helper updates approved A to B and a concurrent push makes C the first new head it sees, it accepts C and issues the merge for C. Require a helper that can prove a changed SHA came from its own update of the approved head, or a pinned workflow that stops on any changed SHA. The gh-tools dependency also ended its review with changes required.

Checked the policy wording in the staged snapshot and used the supplied gh-tools round 3 handoff and verdict for the dependency behavior. The implementer reports a clean `make lint`.

## Loop 2 (a new loop, approved by the user on 2026-12-08 after loop 1 ended with RP-003 open)

- Loop ID and round: `review-policy-2`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Expires (UTC): `2026-12-08T19:58:58Z`
- Snapshot: `/tmp/bsc-review/review-policy-2-r1/` (staged.diff and tree/).
- RP-003 now rests on the accepted gh-tools change (loop gh-tools-3, PR #185): `--head` accepts only the reviewed commit or GitHub's exact clean update of it from main (web-flow, first parent the reviewed head, second parent on the pinned base branch, tree equal to `git merge-tree`), and stops on a retarget.
- Wording brought in line with that script: it deletes only the remote branch, so the implementer removes the local worktree and branch; "the one its own update from main makes" becomes "GitHub's exact clean update of it from main".
- Added to "Still ask first": changing repository settings such as main's branch protection (this session needed one, and asked).
- Verification: make lint clean; only AGENTS.md and this record changed.

## Verdict, loop review-policy-2, round 1 — accepted

Reviewer `bsc-reviewer-2`. No blocking findings.

- **RP-001 and RP-002 remain resolved.** Acceptance proceeds in any round. An outstanding finding in round 3 ends the loop. A review-exempt change can proceed after checks and supplies the SHA of the commit made from those checked files.
- **RP-003 resolved.** The policy requires passing the reviewed or checked commit to `--head`. The accepted gh-tools helper (PR #185) matches it at merge time or validates an equivalent clean base update by parents and tree. The gh-tools review also confirmed that it stops on a retarget observed during polling. This policy relies on PR #185 landing first.
- The policy assigns remote deletion to the helper and local cleanup to the worktree owner. Changes to repository settings require separate approval.

Verified the staged `AGENTS.md` blob and traced the reviewed and exempt workflows against the previously reviewed helper. The implementer reports a clean `make lint`.
