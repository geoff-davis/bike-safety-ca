# Review: merge-guards

## Current state

- Status: accepted (merge-guards-2, round 1, tree `165e248`)
- Base commit: `d79b309`; snapshots deleted
- Open findings: none (merge-guards-1 ended with MG-07 and MG-09 open; Geoff approved merge-guards-2, which closed them)
- Decisions needed from the user: none (settled below)

## Loop

- Loop ID and round: `merge-guards-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-merge-guards`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-10T19:14:23Z`

## Handoff, round 1

- Tree: `bdff5ef1e74484e5798e65480775ec03f85489c6`
- Tier: Critical. This is the script that merges to `main` on the standing approval.
- Intended behavior: `scripts/merge_when_green.py` fixes issues #260 to #264. Each issue's "Expected" is the acceptance test, adapted as noted below.
  - **#260:** before any other check, it refuses a pull request from a fork, one opened by anyone but `geoff-davis` or Dependabot (`app/dependabot` or `dependabot[bot]`), and (for #262) one whose base is not `main`. `--head` is required.
  - **#261:** it no longer relies on GitHub reporting the pull request clean. Any rollup check that completed without success stops it, including skipped, neutral and stale ones; a running or pending check means wait. Before merging, it reads the latest `ci.yml` run for the head SHA, filtered to event `pull_request`, head repository `geoff-davis/bike-safety-ca` and `head_sha` equal to the head. In that run's jobs, `quality` and `test (3.15)` must each appear exactly once and each succeed. A missing or running run means wait; anything else stops it.
  - **#262:** besides the refusal, before merging it asks GitHub's compare API whether `main...<head>` is `ahead` or `identical`. If not, it asks for an update from main instead of merging, once per head, the same as the `BEHIND` case.
  - **#263:** every gh call passes `--repo geoff-davis/bike-safety-ca` or uses `repos/geoff-davis/bike-safety-ca/...`, and gh runs with `GH_REPO` and `GH_HOST` removed (`gh_env`). git fetches, pushes and runs `ls-remote` against the HTTPS address, using `scripts/gh auth git-credential` as the only credential helper, never against `origin`.
  - **#264:** the approval is checked once, before any merge or update.
    - **Reviewed:** the body has exactly one `Review: plans/<task>_review.md` line. In the `--head` commit, that file's last verdict must be an acceptance. Two verdict forms count: the template's `- Verdict: accepted` line, and a `## Verdict ...` heading whose first line starts `Accepted`; a later "changes required" overrides an earlier acceptance. The last `Tree: <40 hex>` line before that verdict names the accepted snapshot's tree, and `git diff --quiet <tree> <head> -- . ':(exclude)<review file>'` must find no difference.
    - **Exempt:** with no `Review:` line, the pull request must be Dependabot's, or every changed path (`filename`, plus `previous_filename` for renames) must be exempt. Exempt means `docs/**` or `*.md`, never a file named `AGENTS.md` or `CLAUDE.md` anywhere, or `uv.lock` as the only file.
    - A gh or git failure while checking is retried, up to five tries in a row, as for the update check.
  - `AGENTS.md` says all this, adds `git write-tree` to the snapshot step and a `Tree:` line to the handoff, and says the body carries the `Review:` line. `plans/review-handoff.md` gets a `Tree:` line.
- Adaptation of #264: the issue asks for "the accepted SHA". Here the review is of a staged snapshot, before any commit exists, so the handoff records the snapshot's tree (`git write-tree`) instead. The script compares the pushed commit to that tree, leaving out the review file, which gains the verdict after the snapshot. Tree objects live in the clone's shared object store, which the main checkout (where the script runs) shares with the worktrees.
- Changed areas: `scripts/merge_when_green.py`, `tests/test_merge_when_green.py`, `AGENTS.md`, `plans/review-handoff.md`. No other code calls the script.
- Verification:
  - `make check` passes on the staged tree: 1523 passed.
  - `tests/test_merge_when_green.py` has 96 tests, and 44 of them are new.
  - Breaking each guard in turn makes a test fail: the fork refusal, the skipped-check stop, the main-in-head check, the tree diff, the exempt check, `--repo` on `pr view`, and the job count. Each mutation was caught.
  - Read-only probe against GitHub, run with `GH_REPO=someone/else` set: for #258, #256 and #254 (all merged), `refusal` was empty, `ci_not_passed` passed, and `not_approved` reported a missing Review line naming the non-exempt files. The Review path against #254's real head `11f1e84` fetched by URL, found the accepted verdict in the reviewer's form, and reported "no round before its accepted verdict recorded a Tree: line", as expected for a handoff from before this change.
- Expected values that changed in existing tests, and why:
  - The failed-check message is now "checks did not pass: name (result)", since it now covers skipped, neutral and stale.
  - The gh calls now carry `--repo`, and git uses the URL in place of `origin` (#263).
  - The first test now uses the GitHub-update fixture, because `--head` is required and the head changes after an update.
  - Two tests filter out the new lookups (`acts` leaves out the approval, CI and main-in-head API reads).
  - The test helper `go` passes `--head aaaaaaa1` unless a test gives one.
- Settled decisions (do not re-report):
  - Dependabot is allowed as an author and needs no Review line (Geoff, 2026-12-10).
  - All five issues ship on one branch.
  - Owner only, not collaborators.
  - The required job names are hard-coded to match branch protection and `ci.yml`. Changing those means changing the script, as `AGENTS.md` already says for branch protection.
- Known limitations:
  - The handoff's `Tree:` is the implementer's record, and nothing ties it to what the reviewer saw beyond the round order in the file. It guards against agent mistakes (a commit changed after acceptance, an unreviewed change), not against an implementer that forges the record.
  - The CI run must come from the `pull_request` event. A push run on a branch never happens with `ci.yml` (`push` is limited to `main`).
  - This pull request will itself be merged by `main`'s current script.
  - The four walkbike-routes issues (#185 to #188) are for walkbike-implementer.

## Verdict, merge-guards-1, round 1

Changes required for merge-guards-1, round 1.

- **MG-01 (confirmed)** — `scripts/merge_when_green.py:343–348`. The accepted-tree diff uses `-- .`, so its scope depends on the caller's working directory. In a synthetic Git repo, an edit to root-level `app.py` correctly failed approval from the root but passed from `docs/`. Compare the entire tree from the repository root while excluding exactly the named handoff.
- **MG-02 (confirmed)** — `scripts/merge_when_green.py:423–428,439,463–464`. An initial `MERGED` view skips the eligibility, approval and pinned-head checks. A fake merged PR from the same repository with a different author, base and head still requested branch deletion and returned success. Require the applicable eligibility and head checks before remote cleanup, including when the first look says merged.
- **MG-03 (confirmed)** — `scripts/merge_when_green.py:100–148`. A `CLEAN` view with an in-progress check run or a pending legacy status can request a merge when the required CI jobs passed. The rollup check ignores pending entries and relies on GitHub changing the merge state. Make pending rollup checks cause a wait independently of that state.
- **MG-04 (confirmed)** — `scripts/merge_when_green.py:381–397`. The script ignores the latest workflow run's own status and conclusion. A queued run with zero jobs caused a stop, while an in-progress or failed run with both required jobs marked successful counted as passed. Wait for a nonterminal run and require a successful conclusion before trusting completed job results. The jobs request also reads only the first page. A synthetic response with 100 jobs and `total_count: 101` passed the exactly-one check despite an unread page. Verify the whole jobs list.
- **MG-05 (confirmed)** — `scripts/merge_when_green.py:521–525`. The update request carries no expected head. If the PR head changes after the eligible view is read, the script can ask GitHub to update the replacement head before the next look detects it. Pin the update request to the authorized head that was checked.
- **MG-06 (confirmed)** — `scripts/merge_when_green.py:65–72,90–97`. Git runs with the original environment, so its `scripts/gh auth git-credential` subprocess inherits `GH_REPO` and `GH_HOST`. The hard-coded URL also remains subject to Git URL rewriting. A synthetic clone's `insteadOf` setting redirected the exact URL used here. Apply repository and host pinning to the actual Git and credential-helper operations, including branch deletion.
- **MG-07 (confirmed regression)** — `scripts/merge_when_green.py:475–518`. The deadline is checked before the new CI and compare lookups. A synthetic compare that returned after the deadline still led to a merge request. Recheck time after the lookups and immediately before either mutation.
- **MG-08 (confirmed)** — `scripts/merge_when_green.py:343–348,429–438`. A transient exit 128 from the approval diff stopped on the first attempt and was reported as a missing tree. A failure in the follow-up name listing is also outside the retry handling. Preserve the difference-found result as a final denial and send operational failures through the five-look retry.
- **MG-09 (confirmed)** — `scripts/merge_when_green.py:305–326,428–430`. The exempt check fetches the PR's current changed files by PR number, independently of the pinned commit. A fake sequence supplied the files of a different, docs-only revision while the authorized head stayed the one named to the merge request. The script accepted the exemption. Compute or verify the exempt paths against the exact head and base associated with the approval.

All 96 tests in `tests/test_merge_when_green.py` passed from the snapshot. The reproductions used local synthetic Git trees and fake GitHub responses. No GitHub request, update, merge or remote branch deletion was performed.

## Handoff, round 2

- Tree: `c373155fd7e8360264cb5ce4335818291a42e5b9`
- Loop `merge-guards-1`, round 2 of 3, for `bsc-reviewer`; the loop expires at the time in "Loop" above.
- **MG-01:** the accepted-tree diff and the exempt diff use `-- ':(top)' ':(top,exclude)<review file>'`, so the result doesn't depend on the current folder. `test_the_accepted_tree_is_compared_from_the_top_wherever_it_runs` builds a real git repository of made-up files and runs from `docs/`, where the old `-- .` passed.
- **MG-02:** on `MERGED`, the remote branch is deleted only if `refusal()` is empty and the head is `--head` or an update of it checked here. Otherwise the script prints "merged, but not on this approval (...)" and exits 1, leaving the branch untouched. The fork-cleanup test now expects exit 1 instead of 0: a fork's pull request is not covered by this approval, and its branch is still left alone.
- **MG-03:** `decide` returns wait whenever a rollup check is still running or pending (`pending_checks`), whatever the merge state.
- **MG-04:** the latest CI run must have `status: completed` (otherwise wait) and `conclusion: success` (otherwise stop). Runs and jobs are read with `gh api --paginate --slurp`. If the number of jobs read is not the first page's `total_count`, the script waits.
- **MG-05:** the update request is now `PUT repos/geoff-davis/bike-safety-ca/pulls/<n>/update-branch` with `expected_head_sha=<the head checked>`, so GitHub refuses it if the head moved.
- **MG-06:** git and the gh it runs for credentials get `git_env()`:
  - gh's environment without `GH_REPO` and `GH_HOST`, plus `GIT_CONFIG_NOSYSTEM=1` and `GIT_CONFIG_GLOBAL=/dev/null`;
  - every `GIT_CONFIG_*` variable passed in (parameters, count, key and value), `GIT_DIR` and `GIT_WORK_TREE` removed.

  The clone's own config (with includes) is read once at the start under that environment (`rewrite_rules`). Any `url.*.insteadof` or `pushinsteadof` rule stops the script before anything else. On the main checkout today there are none.
- **MG-07:** the deadline is read again just before sending a merge or update, after the CI and main-in-head lookups. `test_a_sent_merge_is_waited_for_not_timed_out_or_resent` now uses a one-minute timeout instead of half a minute: its fake clock moves 30 s per reading, and the new reading comes before the merge. What it tests is unchanged (no timeout and no second merge once a merge is sent).
- **MG-08:** in the approval check, only exit 1 from `git diff --quiet` counts as a difference, which is a final denial naming the files. Any other failure, including in the `--name-only` listing, the fetch or `git show` (other than a missing review file), raises `LookFailed` and is retried up to five looks.
- **MG-09:** exempt paths now come from the pinned head itself, never from the pull request's file list:
  - `git ls-remote <URL> refs/heads/main`;
  - fetch that tip and `--head`;
  - `git merge-base`;
  - `git diff --name-only --no-renames <fork point> <head> -- ':(top)'`. A rename's old and new paths are each judged.
- Tests: `tests/test_merge_when_green.py` has 109 tests (13 new this round). Disabling each fix in turn makes a test fail: MG-01, 02, 03, 04 (run status, run conclusion, total count), 06, 07 and 08. All were caught.
- Checks: `make lint` and `make typecheck` pass, and the 109 tests above pass.
- Read-only probe from the main checkout with the round 2 script:
  - `rewrite_rules` finds none.
  - `ci_not_passed` passes for #258 and #256.
  - The new git-based exempt check names the same non-exempt files as GitHub's file list did in round 1.
  - The Review path on #254's `11f1e84` still reports a missing `Tree:` line.

## Verdict, merge-guards-1, round 2

Changes required for merge-guards-1, round 2.

- **MG-02 (confirmed, partly fixed)** — `scripts/merge_when_green.py:480–495,519–530`. An already-merged PR with an ineligible author, base or head now keeps its branch. An initial `MERGED` view with an eligible author, base and pinned head still skips approval and requests deletion even if the pinned commit changes `scripts/main.py` with no review line. Require evidence of approval before cleanup, including when the script starts after a merge.
- **MG-06 (confirmed, partly fixed)** — `scripts/merge_when_green.py:95–125`. The exact `GIT_CONFIG` variable survives the filter for `GIT_CONFIG_*`. In a synthetic clone it directed `git config` to an empty file, so `rewrite_rules` reported no rules, while a later `git ls-remote --get-url` in the same environment still used the clone's rewrite. Both operations need to see the same configuration.
- **MG-09 (confirmed, partly fixed)** — `scripts/merge_when_green.py:379–394`. The exemption now uses the pinned head's diff. A synthetic docs-only commit adding `docs/café.md` is rejected. Git's default quoted output adds quotes and escapes, so the resulting string no longer matches either exemption. Read NUL-delimited paths from Git so exemptions apply to the actual filename.
- **MG-10 (confirmed)** — `scripts/merge_when_green.py:479–483,544–604`. In a synthetic PR that keeps the same authorized head but is retargeted from main to release during preflight, the script still sends the merge or update request. It first recognizes the new base on the subsequent poll. Revalidate the target after the slow checks and before sending either write. Preserve the intended base as a write precondition wherever the service supports one.

MG-01, MG-03, MG-04, MG-05, MG-07 and MG-08 are closed. All 109 tests in `tests/test_merge_when_green.py` passed from the snapshot. The remaining cases were reproduced with local synthetic Git repositories and fake GitHub responses. No live remote operations were performed.

## Handoff, round 3

- Tree: `fa11224733c309025da4607d047e4f4c7d55c1a5`
- Loop `merge-guards-1`, round 3 of 3, for `bsc-reviewer`; the loop expires at the time in "Loop" above.
- **MG-02:** the approval check now runs for a pull request found `MERGED` too, so a script started after the merge checks it as well. A denial there prints "merged, but not on this approval (...): the branch is left alone" and exits 1. The deletion also requires `approved`. Test: `test_a_pull_request_found_merged_keeps_its_branch_without_an_approval` covers an eligible author, base and pinned head that changes `scripts/main.py` with no Review: line (kept), and an exempt change found merged (still cleaned up).
- **MG-06:** `git_env()` drops every `GIT_*` variable, including `GIT_CONFIG`, `GIT_COMMON_DIR` and `GIT_CONFIG_PARAMETERS`, then sets `GIT_CONFIG_NOSYSTEM=1` and `GIT_CONFIG_GLOBAL=/dev/null`. `rewrite_rules` and every later git call run under that same environment. Test: `test_rewrite_rules_and_git_read_the_same_config` uses real git with no network:
  - with `GIT_CONFIG` pointing to an empty file, the look still finds the clone's rule, and `git ls-remote --get-url` shows git using it;
  - a rule passed only in the environment is ignored by both.
- **MG-09:** both `--name-only` listings use `-z` and split on NUL, so names arrive unquoted. Test: `test_an_exempt_path_with_any_characters_is_exempt` uses a real git repository with a made-up docs commit adding a file named with an accent and quotes; it is exempt, and a later `café.py` is named as not exempt. `test_the_exempt_paths_are_the_pinned_heads_own` now expects `-z` in the diff command, because the command now asks for NUL-separated names.
- **MG-10:** after the CI, main-in-head and deadline checks, just before sending a merge or update, the script reads the pull request again (`changed_since`, with fields `state,baseRefName,headRefOid,isCrossRepository,author`). If `refusal()` objects, the pull request is no longer open, or the head moved, nothing is sent. It prints "<action> not sent: <why>; looking again" and the next look decides: a retarget stops there, and a moved head goes through the existing head check. Neither `gh pr merge` (only `--match-head-commit`) nor `update-branch` (only `expected_head_sha`) accepts an expected base, so the head is the only precondition GitHub can enforce. A retarget in the moment between this read and the request remains possible; it is documented in the script's docstring. Tests:
  - `test_a_pull_request_retargeted_during_the_lookups_gets_no_request`, for CLEAN and BEHIND;
  - `test_a_head_that_moves_during_the_lookups_gets_no_request`.

  The Fake answers that read with the view it last gave, or with `fake.recheck`.
- Mutation checks, each fix disabled in turn: MG-02, MG-06, MG-09 (no `-z`, and a newline split), MG-10 (no re-read, and no head comparison). Each made a test fail.
- Checks: `make lint` and `make typecheck` pass. `tests/test_merge_when_green.py` passes 115 tests (6 new).

## Verdict, merge-guards-1, round 3

Changes required for merge-guards-1, round 3.

- **MG-07 (confirmed regression, reopened)** — `scripts/merge_when_green.py:596–612`. The final deadline check precedes the new pull request read. With a 60-second timeout and a successful final read returning at second 61, the script sent a merge for a CLEAN pull request and an update for a BEHIND pull request in separate synthetic runs. Check the deadline after the final read and before either write.
- **MG-09 (confirmed, partly fixed)** — `scripts/merge_when_green.py:113–115,375–387`. The NUL-delimited diff handles accents and quotes, but the subprocess still decodes the raw filename bytes as text. A synthetic Git commit adding only `docs/synthetic-<0xff>.md` raised an uncaught `UnicodeDecodeError` during approval, so the script could not apply the docs exemption. Preserve arbitrary Git path bytes through decoding and classification.

MG-02, MG-06 and MG-10 are closed. MG-10's final read catches target changes during preflight, with the documented interval between that read and the request. All 115 tests in `tests/test_merge_when_green.py` passed. The remaining cases were reproduced with a local synthetic Git repository or fake GitHub responses. No live remote operations were performed. The three-round loop ends with MG-07 and MG-09 open.

## Loop merge-guards-2

- Geoff approved a new loop for MG-07 and MG-09, the findings still open when merge-guards-1 ended.
- Loop ID and round: `merge-guards-2`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-merge-guards`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-10T19:35:26Z`

## Handoff, merge-guards-2, round 1

- Tree: `165e24889f960302a59abb0b83c7e9da4ac7db98`
- Base commit `d79b309`. The snapshot holds the whole change (#260–#264), as in merge-guards-1.
- **MG-07:** the deadline is now read after the final pull request read (`changed_since`), as the last step before `gh pr merge` or `update-branch`. The check before it (after the main-in-head lookup) is gone, because this one comes later. Test: `test_no_request_when_the_last_read_crosses_the_deadline`, for CLEAN and BEHIND, uses a timeout of 1 minute and a final read that takes 61 s. It exits 3 with no request sent. The existing MG-07 test still passes.
- **MG-09:** `run()` decodes output as UTF-8 with `errors="surrogateescape"`, the way Python keeps file names that aren't UTF-8. Such names therefore reach `exempt()` as the same characters, with no decode error. `shown()` turns a surrogate into U+FFFD only where a name is printed (the non-exempt list and the not-the-snapshot list), so `print` can't fail. Test: `test_a_path_that_is_not_utf8_is_judged_not_a_crash` uses a real git repository with a made-up commit adding `docs/synthetic-<0xff>.md`, which is exempt. A following `synthetic-<0xff>.py` is named as not exempt and printed with U+FFFD.
- Mutation checks: without the deadline read, MG-07's tests fail. Without `surrogateescape`, or without `shown()`, MG-09's test fails.
- Checks: `make check` passes, with 1545 tests (`tests/test_merge_when_green.py` has 118, 3 new).

## Verdict, merge-guards-2, round 1

Accepted for merge-guards-2, round 1.

- **MG-07 closed.** With a 60-second timeout, a final PR read returning at second 61 exits with status 3 and sends no merge or update request.
- **MG-09 closed.** A docs-only change with a non-UTF-8 filename qualifies for the exemption. A non-exempt path and a path outside the accepted tree both produce a printable rejection.

All 118 tests in `tests/test_merge_when_green.py` passed in the snapshot. The accepted-tree rejection was also checked in a separate local Git repository with synthetic files. No live remote operations were performed.
