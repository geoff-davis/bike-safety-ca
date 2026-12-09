# Review: gh-wrapper-loop

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 3
- Base commit: `bb9c10b`; snapshot: `/tmp/bsc-review/gh-wrapper-loop-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `gh-wrapper-loop-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-gh-wrapper-loop`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T00:15:53Z`

## Handoff, round 1

- Tier: Light
- Intended behavior and acceptance criteria: scripts/gh ended with exec gh, and looked up the token with gh auth token: with scripts/ first on PATH both resolved to the wrapper itself, which looped forever (it spun for 27 minutes while merging #205). The wrapper now finds the real gh as the first gh on PATH (type -ap) whose readlink -f differs from its own, uses it for both the token and the exec, and exits 127 with a message if there is none.
- Changed areas and affected producers and consumers: scripts/gh; new tests/test_gh_wrapper.py (three tests, each with a made-up gh, a PATH of only bash and readlink plus the dirs under test, and HOME in tmp_path so no real gh is reached and nothing is written outside tmp).
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged | pass (1233) | | bsc-implementer-3
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Wrapper first on PATH, or a link to it first, reaches the real gh; none gives 127 | three new tests; all time out on the old wrapper | n/a | |

- Settled decisions (do not re-report): readlink -f is GNU coreutils and macOS 12.3+. A timeout of 10 s is what catches a loop; the old wrapper fails all three tests by timing out. BSC_GH_USER and an already-set GH_TOKEN behave as before.
- Known limitations and out of scope: None.

## Review verdict, gh-wrapper-loop-1 round 1

**Changes required.**

- **GHW-01 (P2, confirmed)** — `scripts/gh:10–17,26`. With the
  `scripts/` directories of two worktrees before the real CLI on `PATH`,
  each wrapper skips its own resolved path and treats the other as
  the real CLI. They alternate through `exec` indefinitely. A bounded
  probe with two regular copies of the staged wrapper, a stub CLI
  after both and a preset dummy token reproduced the timeout. Skip
  project wrappers from other worktrees too, then exercise this path
  with the real CLI present and absent using stubs.

Single-wrapper, symlink, custom-account, relative-PATH, argument
forwarding and missing-CLI cases passed the independent stub probes.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/gh-wrapper-loop-r2/`. Round 2 of at most 3. Only GHW-01 changed.

| ID | Response |
| --- | --- |
| GHW-01 | Fixed. The wrapper no longer compares paths: it skips every `gh` on PATH whose file contains its marker line (`# bsc-gh-wrapper: the marker`), so this copy, links to it and other worktrees' copies are all passed over and the first real `gh` is used for both the token and the exec. `readlink` is no longer needed; the tests' PATH now carries `bash` and `grep`. New test `test_two_worktrees_wrappers_first_on_path_do_not_call_each_other` puts two copies in separate directories before this one and the made-up real `gh`. All four tests pass; on the original wrapper all four time out. |

Checks: `make check` on the staged tree, pass.

## Review verdict, gh-wrapper-loop-1 round 2

**Changes required.**

- **GHW-01 (P2, confirmed, still open)** — `scripts/gh:11–17`.
  The marker skips both copies when the two worktrees carry this
  revision. A worktree still on the base revision has the existing
  project wrapper without the new marker, so the staged wrapper treats
  it as the real CLI. The old wrapper looks up `gh` on the same `PATH`
  and the process loops. I reconstructed the base wrapper by reversing
  the staged patch in a temporary directory. With both versions before
  a stub CLI and a dummy preset token, both directory orders timed out.
  It also timed out with no stub. Recognize the existing wrapper as well
  as the marked one and exercise the mixed-version case.

Two updated worktree copies passed the stub probes for token retrieval,
argument forwarding and exit 127 when the CLI was absent.

## Handoff, round 3

Snapshot: `/tmp/bsc-review/gh-wrapper-loop-r3/`. Round 3 of 3. Only GHW-01 changed.

| ID | Response |
| --- | --- |
| GHW-01 | Fixed. The marker is now the wrapper's first comment line, `# gh as the repository owner's account, whichever account gh has active:`, which every version has carried since #185, the version on `main` included; the separate marker line is gone, and a comment asks that the first line be kept. Any `gh` on PATH containing it is skipped. New parametrised test `test_an_older_wrapper_in_another_worktree_is_skipped_too` writes `main`'s exact wrapper (as `OLD` in the test) to another directory and puts it before and after this one; both orders reach the made-up real `gh`. Both cases time out with round 2's marker. |

Checks: `make check` on the staged tree, pass.

## Review verdict, gh-wrapper-loop-1 round 3

**Accepted.**

**GHW-01 resolved.** The test's older wrapper matches the base
wrapper reconstructed from the staged patch. Both mixed-version
`PATH` orders reached a stub CLI and returned 127 with the expected
message when it was absent. Two current copies and a symlink also
passed. The stub probes verified token lookup, account override,
preset token preservation and argument forwarding.

The implementer reported `make check` passing.
