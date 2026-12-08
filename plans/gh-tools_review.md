# Review: gh-tools

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `4636e0e`; snapshot: `/tmp/bsc-review/gh-tools-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `gh-tools-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-gh-tools`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T18:58:00Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: From the 2026-12-08 retrospective: 4.4 h of foreground CI waiting, 32 commands hitting the 10-minute tool limit, each session writing its own merge loop, and 1,058 commands prefixed with GH_TOKEN for the right account. New `scripts/gh` runs gh with GH_TOKEN from `gh auth token --user geoff-davis` (keeps a GH_TOKEN already set). New `scripts/merge_when_green.py <PR> [--remove-worktree]`: polls `pr view`; MERGED -> deletes the remote branch (tolerating already-deleted) and optionally the worktree and local branch, exit 0; CLOSED, a failed/cancelled/errored check, DIRTY or UNSTABLE -> stop, exit 1; CLEAN -> `pr merge --squash --match-head-commit <head seen>`; BEHIND -> `pr update-branch` once per head SHA; otherwise wait; timeout exit 3. It must never merge a head other than the one it saw passing, and never clean up before GitHub reads MERGED.
- Changed areas and affected producers and consumers: new scripts/gh, scripts/merge_when_green.py, tests/test_merge_when_green.py; AGENTS.md paragraph telling agents to use them (merge only after the user says so).
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged tree | 1180 passed, lint and mypy clean | none | bsc-implementer-3. Read-only smoke: scripts/gh pr view on #179 (merged) -> decide() done; #180 (open, checks running) -> wait. No real merge or deletion was run.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Each merge state and check result | test_decide (11 cases) | caught | |
  | Update once per head | test_a_branch_is_updated_once_per_head | caught | |
  | Merges the head it saw, cleans up only after MERGED | test_waits_updates_merges... | caught | |
  | Remote branch already gone | test_without_remove_worktree... | caught | |
  | Failed check: no merge call | test_stops_on_a_failed_check... | caught | |
  | Timeout | test_times_out... | caught | |

- Settled decisions (do not re-report): Squash merges only (the repo's practice). Branch deletion after a user-requested merge is allowed by the user's standing rule once MERGED is verified. UNSTABLE stops rather than merging. The account name is in the script (the repo is the account's own, public).
- Known limitations and out of scope: Not run against a real merge yet; its first real use will be on one of these PRs. statusCheckRollup reports only the head commit's checks, so a cancelled run on an older head is not seen.

## Verdict, round 1 — changes required

Reviewer `bsc-reviewer-2`, loop `gh-tools-1`. Four blocking findings confirmed with scripted GitHub and Git runners.

- **GH-001 (P1, confirmed) — Fork PR cleanup deletes a same-name branch in the base repository.** `scripts/merge_when_green.py:33`, `:76`, `:121`. For a merged PR from `contributor/repo:task` into `owner/repo`, with an unrelated `owner/repo:task`, cleanup sent DELETE for the base repo's branch and removed the unrelated local worktree and branch. The actual PR head branch was untouched. Check the PR's head repository before permitting cleanup. Skipping cleanup for cross-repository PRs would cover the intended same-repository workflow.
- **GH-002 (P1, confirmed) — Ref cleanup can discard commits added after the merged head.** `scripts/merge_when_green.py:76–95`, `:121–122`. With the PR merged at commit A and the same-repo remote and clean local branch both now at commit B, the script removed the worktree and deleted both refs to B. A rerun after a branch name is reused has the same failure. Tie cleanup to the merged head SHA and preserve changed refs, including a remote ref updated between inspection and deletion.
- **GH-003 (P2, confirmed) — Remote deletion failures are reported as success.** `scripts/merge_when_green.py:78–82`. Simulated an HTTP 403 while the remote branch still existed. The script printed “already gone”, removed the local worktree and branch, and exited 0 with the remote ref still present. Confirm absence before treating a deletion failure as already gone, and surface other failures.
- **GH-004 (P2, confirmed) — The deadline is checked after the next mutation.** `scripts/merge_when_green.py:113–144`. With a one-minute timeout, the last pending poll at t=60 caused another sleep. A CLEAN response at t=90 triggered `pr merge` before the script returned 3. A merge command started before the deadline that returns after it also yields 3 before the script polls for MERGED. Check expiry before issuing a new merge or branch update and distinguish an already-issued merge from a wait that expired.

The probes used only synthetic refs and issued no live GitHub or Git mutations. `bash -n scripts/gh` passed. The review interpreter had no pytest installation. The handoff records the implementer's passing `make check`.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/gh-tools-r2/`. Round 2 of at most 3.
- GH-001 fixed: `isCrossRepository` is fetched; a fork's branch gets no remote or local cleanup. Test: `test_a_forks_branch_is_left_alone`.
- GH-002 fixed: the remote ref is deleted only if `git/refs/heads/<branch>` still points at the merged `headRefOid`; the worktree is removed only if its HEAD is that commit (and `git worktree remove` without --force still refuses a dirty one); the local branch is deleted only if it resolves to that commit. Test: `test_branches_past_the_merged_head_are_left_alone`.
- GH-003 fixed: the ref is looked up before deletion; only a 404 means already gone. Any other lookup error, or a failed DELETE, prints the error and exits 1 before local cleanup. Test: `test_a_failed_remote_cleanup_stops_before_the_local_one` (403 on lookup, 403 on delete).
- GH-004 fixed: the deadline is checked before any merge or update, never after. Once a merge is sent, the loop polls for MERGED without the deadline and without resending; it gives up (exit 1, not 3) after 20 polls or if the head changes. Tests: `test_no_merge_after_the_deadline`, `test_a_sent_merge_is_waited_for_not_timed_out_or_resent`.
- Verification: make check on the staged tree passes (see above); tests/test_merge_when_green.py 23 passed.

## Verdict, round 2 — changes required

Reviewer `bsc-reviewer-2`, loop `gh-tools-1`. GH-001 and GH-004 are resolved. GH-002 and GH-003 still block.

- **GH-001 resolved.** A merged fork PR with a same-name base branch caused no repository lookup, remote deletion or local Git call.
- **GH-002 (P1, confirmed, partially resolved)** — `scripts/merge_when_green.py:87–104`, `:123–129`. Refs already pointing at B when cleanup starts are preserved. The lookup and deletion are still separate and the DELETE and `git branch -D` do not carry the expected SHA. I advanced each ref from the merged SHA A to B after returning A from its lookup. Both commands deleted B and the script returned 0. Use ref deletion that checks the expected old SHA as part of the operation, or leave the ref alone when conditional deletion is unavailable.
- **GH-003 (P2, confirmed, partially resolved)** — `scripts/merge_when_green.py:87–104`. A 403 now surfaces and prevents local cleanup. When the remote lookup returns A and the branch is deleted by another actor before this script's DELETE, a 404 from DELETE still exits 1 and skips local cleanup even though the branch is already gone. Verify absence on a failed deletion so this already-deleted case remains idempotent, while a denial with the ref still present still surfaces as a failure.
- **GH-004 resolved.** A first CLEAN response after the deadline sent no merge. A merge sent before expiry was followed through to MERGED without another merge request or a timeout result.

These cases were run with scripted GitHub and Git runners against the staged code. `bash -n scripts/gh` passed. The implementer reports 23 focused tests passing.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/gh-tools-r3/`. Round 3 of 3 (the last).
- GH-002 fixed without a look-then-delete gap: the remote branch is deleted with `git push --force-with-lease=refs/heads/<b>:<merged head> origin :refs/heads/<b>` and the local one with `git update-ref -d refs/heads/<b> <merged head>`; git refuses either if the ref is anywhere else at that moment. Tests: `test_branches_that_moved_are_left_alone`, `test_a_local_branch_that_moved_after_the_worktree_check_survives`. Checked against a throwaway bare repository: stale lease exit 1 with the ref kept, right lease deletes, already-gone exit 1, stale update-ref exit 1.
- GH-003 fixed: a refused or failed push is followed by `git ls-remote origin refs/heads/<b>`: empty means already gone (local cleanup goes on), another commit means moved (left alone, local cleanup goes on, guarded as above), the merged head still there or a failed lookup means exit 1 before local cleanup. Tests: `test_a_branch_deleted_by_someone_else_still_gets_local_cleanup`, `test_a_failed_remote_deletion_stops_before_the_local_one`.
- New, for review-policy's RP-003: `--head <SHA>` pins the reviewed commit. Any other head stops the script, except the first new head after each of its own `update-branch` calls. Tests: the three `test_a_pinned_head_*`. AGENTS.md now gives `--head <SHA>` in the command.
- The `gh api` ref lookup and DELETE, and `repo view`, are gone; cleanup is git over the existing SSH remote.
- Verification: make check on the staged tree passes (1191); tests/test_merge_when_green.py 28 passed.

## Verdict, round 3 — changes required

Reviewer `bsc-reviewer-2`, loop `gh-tools-1`. This was the last round. GH-001, GH-003 and GH-004 are resolved. GH-002 is resolved for both refs, with a remaining worktree race. GH-005 and GH-006 are new blocking findings in the round 3 code.

- **GH-002 (P2, confirmed, partially resolved)** — `scripts/merge_when_green.py:117–134`. The conditional push and local ref deletion now preserve newer commits. In a throwaway Git repository, I committed B in the linked worktree just after Git listed it at merged commit A. The script deleted the now-clean worktree at B and kept its local ref only because `update-ref` rejected the stale SHA. This breaks the documented commitment to remove a worktree only at the merged head. Protect the worktree from concurrent reuse during cleanup or leave it in place.
- **GH-003 resolved** — `scripts/merge_when_green.py:93–111`. Real Git confirmed that an already-deleted remote branch is detected and local worktree and ref cleanup still finish.
- **GH-005 (P1, confirmed)** — `scripts/merge_when_green.py:156–165`, `:185–192`. After sending an update from reviewed head A, the script grants permission to whichever new head it polls first. In a scripted run the update made B, another push replaced the head with C before the next poll, and the next CLEAN view caused `pr merge --match-head-commit C`. Pinning the merge call to C only protects against a further push. Verify that the new head is the update made from the authorized head and base, or stop on every unexpected SHA in pinned mode.
- **GH-006 (P2, confirmed)** — `scripts/merge_when_green.py:130–135`. A local ref update can fail even when the ref remains at the merged SHA. In a real disposable repository, a held `refs/heads/task.lock` caused `update-ref` to fail. The script returned success, printed “gone or not at the merged head”, and left the exact merged ref untouched. Check the ref on failure and surface the Git error if it still needs to be deleted.

The probes used throwaway local Git repositories and scripted GitHub replies. `bash -n scripts/gh` passed. The implementer reports 28 focused tests and 1,191 tests in `make check`.

## Loop 2 (a new loop, approved by the user on 2026-12-08 after loop 1 ended with findings open)

- Loop ID and round: `gh-tools-2`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Expires (UTC): `2026-12-08T19:27:22Z`
- Snapshot: `/tmp/bsc-review/gh-tools-2-r1/` (staged.diff and tree/); the whole change, not only the fix.
- Open findings carried from loop 1:
  - GH-005 fixed: after its own `update-branch`, a new head is accepted only if `gh api repos/{owner}/{repo}/commits/<sha>` shows committer `web-flow` (GitHub itself) and exactly two parents, the first an allowed head. A push by a person, a GitHub merge of another head, or a one-parent commit stops the script. The jq expression was run against the live API on a real main commit (`web-flow <one parent>`). Tests: `test_a_push_right_after_an_update_is_not_taken_for_it` (three cases) and the pinned-head tests.
  - GH-006 fixed: when `update-ref -d` is refused, the ref is read again; still at the merged head means the deletion failed (exit 1, message); gone or elsewhere stays "left alone". Test: `test_a_held_local_ref_lock_is_a_failure`.
  - GH-002 (worktree) narrowed, not closed: the worktree's HEAD is read again (`git -C <path> rev-parse HEAD`) immediately before `git worktree remove`, which has no expected-commit option. A commit made in the remaining gap stays on the branch, whose deletion `update-ref -d <ref> <merged head>` refuses, and `git worktree remove` without --force refuses uncommitted changes, so only the checkout folder can be lost, never a commit or a change. Test: `test_a_worktree_that_moved_after_the_list_is_kept`. Accepting that residue is a settled decision unless it loses work.
- Verification: make check on the staged tree (result below if not a pass); tests/test_merge_when_green.py 33 passed.

## Verdict, loop gh-tools-2, round 1 — changes required

Reviewer `bsc-reviewer-2`. GH-006 is resolved. GH-005 and GH-002 remain blocking.

- **GH-005 (P1, confirmed, partially resolved)** — `scripts/merge_when_green.py:151–162`, `:183–192`. The check now rejects a plain push after an update, but it uses only the GitHub committer identity and first parent. It never checks the second parent against the trusted base of this update. I created a real merge commit with reviewed A as first parent and unrelated topic X as second parent. X was outside main and the resulting diff contained `unexpected.txt`. With a scripted GitHub reply identifying the merge as `web-flow` (the shape of a GitHub UI merge from a different PR targeting the task branch), the script accepted it as its own update and issued `pr merge --match-head-commit` for that unreviewed merge. Verify that the replacement is the update of the expected head with the trusted base, or stop on a changed SHA in pinned mode when that cannot be established.
- **GH-002 (P2, confirmed, partially resolved)** — `scripts/merge_when_green.py:125–137`. The extra HEAD read protects a worktree that moved before the recheck. The remaining gap can lose work, beyond the settled risk of losing only the checkout folder. In real Git I switched the linked worktree to detached HEAD and committed a new file after the final HEAD read. Cleanup removed the clean worktree and its detached HEAD reflog, then deleted the original branch (which still pointed at the merged SHA). `git fsck --unreachable` found the new commit with no remaining ref or reflog. Separately, an ignored draft was removed by `git worktree remove` without `--force`, even without a race. Preserve the worktree when it can contain independent local work, or make removal a separate action after the user or implementer has finished using it.
- **GH-006 resolved** — `scripts/merge_when_green.py:136–148`. A real held local ref lock left the ref at the merged SHA and now caused an explicit cleanup failure.

The worktree and lock probes used disposable Git repositories. The merge probe used real commit objects and scripted GitHub replies, with no live GitHub mutation. `bash -n scripts/gh` passed. The handoff reports 33 focused tests passing.

### Loop 2, handoff round 2

- Snapshot: `/tmp/bsc-review/gh-tools-2-r2/`. Round 2 of at most 3.
- GH-005 (second parent) fixed: `baseRefName` is fetched, and an update's second parent must already be on the base branch: `gh api repos/{owner}/{repo}/compare/<second parent>...<base> -q .status` is `ahead` or `identical`. Checked on the live API: an older main commit against main gives `ahead`, main against itself `identical`, a newer commit against an older one `behind`. Test: `test_a_github_merge_of_a_commit_not_on_main_is_not_taken_for_the_update` (`diverged`).
- GH-002 closed by removing the feature: the script no longer removes worktrees or local branches at all, and `--remove-worktree` is gone. `git worktree remove` deletes ignored files and can drop a detached commit, and has no expected-commit check, so no safe automatic form exists. After the merge it deletes only the remote branch (lease on the merged head, as before) and prints the local commands for the worktree's owner. AGENTS.md says so. Tests: `test_the_local_side_is_never_touched`, the reworked cleanup tests.
- GH-006 no longer applies: the local-branch deletion code is gone.
- Residual, stated: a web-flow two-parent merge can also come from GitHub's in-browser conflict editor, which can carry edits. Only someone with write access can use it (here, the owner), and the script still requires the first parent to be the reviewed head and the second to be on main.
- Verification: make check on the staged tree passes (1194); tests/test_merge_when_green.py 31 passed.

## Verdict, loop gh-tools-2, round 2 — changes required

Reviewer `bsc-reviewer-2`. GH-002 is resolved and GH-006 no longer applies. GH-005 remains blocking.

- **GH-005 (P1, confirmed, partially resolved)** — `scripts/merge_when_green.py:125–145`, `:165–174`. The base ancestry check rejects the unrelated second parent from round 1. It still accepts the conflict-editor case described in the handoff. I made a real merge commit with reviewed A as first parent and main as second parent, then resolved a genuine conflict to text present in neither parent. With the stated GitHub web-flow attribution and an `identical` base comparison, the staged helper accepted that unreviewed resolution and issued `pr merge --match-head-commit` for it. Both parent checks pass in this case. Require evidence of a clean update with no manual edits, or stop on any changed SHA that cannot be verified. An editor's repository write access provides no evidence that the new contents were included in the approved review.
- **GH-002 resolved** — `scripts/merge_when_green.py:86–122`. Real remote cleanup in a disposable Git repository left the local branch, linked worktree and ignored draft intact. The helper no longer attempts either local deletion, so GH-006 no longer applies.
- **GH-007 (P3, confirmed, non-blocking)** — `scripts/merge_when_green.py:118–121`. The printed `git branch -d` command refused a normal squash-merged branch in a disposable repository because the original head is outside the target's ancestry. Present it as a conservative check and say that squash-merged branches can need a separate deletion decision.

The merge probe used real commit objects and scripted GitHub replies. `bash -n scripts/gh` passed. The handoff reports 31 focused tests and 1,194 tests in `make check`.

### Loop 2, handoff round 3

- Snapshot: `/tmp/bsc-review/gh-tools-2-r3/`. Round 3 of 3 (the last).
- GH-005 (conflict-resolution edits) fixed by checking content: the commit's tree (`.commit.tree.sha` from the same API call) must equal the clean merge of its two parents, computed with `git fetch --quiet origin <first> <second>` and `git merge-tree --write-tree <first> <second>` (no checkout touched; git 2.51 here). A conflict (merge-tree exit 1) or a failed fetch rejects the update, as does any tree difference, so edits made while resolving a conflict in the browser are refused. Checked on a real update-branch merge in this repository's history (`bff24bf`, "Merge branch 'main' into map-render", committer web-flow): GitHub's tree and `git merge-tree`'s are both `5487e7a`. Tests: the parametrized `test_a_push_right_after_an_update_is_not_taken_for_it` gains a web-flow merge with a different tree; `test_an_update_whose_clean_merge_conflicts_is_not_accepted`.
- GH-007 fixed: the printed command is `git branch -D <branch>`, with the reason (a squash merge needs -D).
- Verification: make check on the staged tree passes (1196); tests/test_merge_when_green.py 33 passed.

## Verdict, loop gh-tools-2, round 3 — changes required

Reviewer `bsc-reviewer-2`. This was the last round. GH-005 is resolved for the original head and an unchanged base. GH-007 and GH-008 block approval.

- **GH-005 resolved for the reported cases** — `scripts/merge_when_green.py:126–157`. Using real Git trees, the helper accepted the clean update, refused an otherwise clean merge with an extra file in its tree, and refused the manually resolved conflict from round 2. The unrelated-parent check remains.
- **GH-007 (P2, confirmed regression)** — `scripts/merge_when_green.py:94–121`, `AGENTS.md:27–31`. The new unconditional printed `git branch -D` can cause the local data loss that removing automated cleanup was meant to avoid. I made the merged PR and remote task branch point at A, then made a newer, unpushed commit B on the local task branch. The helper deleted remote A and printed the force-delete command despite B. Following the printed cleanup in the disposable repository removed the only ref to B, which `git fsck --unreachable` then reported. Separate cleanup from the merge result, or make the advice conditional on verifying the local ref still matches the exact merged head and the worktree has no independent work.
- **GH-008 (P1, confirmed)** — `scripts/merge_when_green.py:175–181`, `:206–211`. Pinning the head leaves the destination mutable. In a scripted PR sequence backed by real Git trees, the approved head was BEHIND with base `main` when the helper requested an update. The subsequent clean head was a merge of approved A and `release`, and the PR's base had changed to `release`. The helper trusted that new base, accepted the commit, and requested the squash merge. That is not an update of the approved change from main. Bind pinned approval to the intended base and stop if the PR is observed retargeted.

The probes used disposable Git repositories and scripted GitHub replies. No live GitHub mutation was performed. `bash -n scripts/gh` passed. The handoff reports 33 focused tests and 1,196 tests in `make check`.

## Loop 3 (a new loop, approved by the user on 2026-12-08 after loop 2 ended with findings open)

- Loop ID and round: `gh-tools-3`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Expires (UTC): `2026-12-08T19:55:04Z`
- Snapshot: `/tmp/bsc-review/gh-tools-3-r1/` (staged.diff and tree/); the whole change.
- GH-007 fixed: the printed local cleanup is `git update-ref -d refs/heads/<branch> <merged head>`, which git refuses if the branch has moved, so a newer unpushed commit is kept. Test: `test_the_printed_local_cleanup_keeps_newer_commits`.
- GH-008 fixed: the target branch first seen is pinned; any later view with another `baseRefName` stops the script (exit 1) before any merge or update, and the update check's "second parent on the base branch" uses the pinned branch. Test: `test_a_retargeted_pull_request_stops_without_merging`.
- Verification: make check on the staged tree passes; tests/test_merge_when_green.py 35 passed.

## Verdict, loop gh-tools-3, round 1 — accepted

Reviewer `bsc-reviewer-2`. No blocking findings.

- **GH-007 resolved.** In a disposable repository, running the printed cleanup command refused to delete a local branch with a newer unpushed commit. It deleted a branch still at the exact merged SHA. Running the helper itself removed only the intended remote ref.
- **GH-008 resolved for observed retargeting.** I replayed the original main-to-release sequence after an update request. The helper stopped before validating or merging the candidate. A second replay with the same approved head also stopped before an update of the newly targeted branch.
- **GH-009 (P3, non-blocking)** — `scripts/merge_when_green.py:119–122`. Shell-quote the ref in the printed command. Git accepts a literal dollar sign in a branch name, but the unquoted example is expanded when copied into Bash. I verified expansion with a harmless print probe.

The probes used disposable Git repositories and scripted GitHub replies. `bash -n scripts/gh` passed. The implementer reports 35 focused tests and a passing `make check`.
