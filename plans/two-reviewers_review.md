# Review: two-reviewers

## Loop

- Loop `two-reviewers-1`, round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`), worktree `../bike-safety-ca-two-reviewers`; reviewer `bsc-reviewer` (pane `wF:p2`); started `2026-12-08T02:44:05Z`, expires `2026-12-08T03:44:05Z`.
- Base `57914b2`; snapshot `/tmp/bsc-review/two-reviewers-r1/`.

## Handoff, round 1

- Intended behavior: Geoff asked (2026-12-07) for a second Codex reviewer, `bsc-reviewer-2` (pane `wF:p6`), used when `bsc-reviewer` is busy. `AGENTS.md` assumed one reviewer and one lock, which every reviewer checks before starting, so a request to either would block or be refused by the other.
- Change: each reviewer has its own lock (`reviewer.lock` for `bsc-reviewer`, `reviewer-2.lock` for `bsc-reviewer-2`). A new loop takes whichever is free, `bsc-reviewer` first; every round of a loop goes to the same reviewer, which the handoff names; a reviewer checks its own lock file. The prompt and read commands use `$RV`. `plans/review-handoff.md`'s reviewer line names both.
- The lock loop iterates over the suffix (`""`, `-2`) rather than `set -- $pair`, which zsh (the agents' shell) does not word-split. Tested in bash and zsh with three contenders in a scratch folder: first got `bsc-reviewer`, second `bsc-reviewer-2`, third "both held".
- Settled: reviewed under the current single-lock rules (this request holds `reviewer.lock`), since both reviewers follow the old text until this merges.
- Verification: `make check` | staged | passed (exit 0) | bsc-implementer-2.

## Review verdict, two-reviewers-1 round 1

- Verdict: **changes required**, round 1.
- **TR-01 — Blocking, confirmed.** `AGENTS.md:99–114`. A working primary reviewer can have no lock. For example, the prior implementer may release it after reading the appended verdict while the reviewer is still sending its reply and deleting the snapshot. With both locks absent, the staged loop takes the primary lock and breaks. The subsequent idle-or-done check prevents the send, and the procedure has no step that releases the just-acquired lock and tries the idle secondary. For a new loop, hold each candidate's lock while verifying its identity and readiness. If the candidate is unavailable, release that lock and try the next reviewer. Later rounds should retain their named reviewer.
- Verification: ran the staged lock snippet in Bash and Zsh with scratch locks and simulated agent states. It chose the primary when both were free and idle, fell back when the primary lock was held, and reported both locks held when both were occupied. With a working primary and an idle secondary and both locks absent, it selected the working primary in both shells and failed the send precondition. No live review requests were sent as part of this check.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/two-reviewers-r2/`
- TR-01: the lock loop now checks readiness while holding each candidate's lock. A `ready` function reads `herdr agent list` and succeeds only if that reviewer's status is `idle` or `done`; if not, the loop removes the lock it has just taken (never another's: the `rm` runs only in the branch where this shell created the file) and tries the next reviewer. The send step no longer repeats the idle check. Later rounds run the same loop over the named reviewer's suffix only.
- Tested in bash and zsh with a stand-in `herdr` function giving set states and locks in a scratch folder, one run per case: both idle -> `bsc-reviewer`; primary working, no locks -> `bsc-reviewer-2`, no stray `reviewer.lock`; primary lock held -> `bsc-reviewer-2`, other's lock untouched; both working -> none free, no locks left; primary held and secondary working -> none free, other's lock untouched; primary `done` -> `bsc-reviewer`.
- Verification: `make check` | staged | passed (exit 0) | bsc-implementer-2.

## Review verdict, two-reviewers-1 round 2

- Verdict: **accepted**, round 2.
- **TR-01 — fixed.** The loop chooses the idle backup when the primary is working and has no lock, and releases the primary lock it just created. A follow-up round restricted to the original reviewer's suffix waits for that reviewer.
- **TR-02 — Nonblocking, confirmed.** `AGENTS.md`, the `none free` message. When both reviewers are working and neither has a lock, the reporting glob emits `no matches found` in Zsh before the expected `none free` line. Selection, exit status and lock ownership are correct. This is a documentation cleanup in the lock snippet.
- Verification: ran the staged snippet as rendered from Markdown in Bash and Zsh with simulated Herdr responses and scratch locks. Each shell passed nine routing and lock-ownership cases and ten runs with three concurrent requesters. Each concurrent run assigned two distinct reviewers and left the third requester waiting. The implementer reports that `make check` passed. The simulated runs sent no live review requests.
