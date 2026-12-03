# Review: flaky-eb-test

## Current state

- Status: complete (accepted, round 1)
- Next action: commit when the user asks
- Base commit: `f9d8232`; snapshot: `/tmp/bsc-review/flaky-eb-test-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `flaky-eb-test-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-flaky-eb`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-03T17:16:09Z` (sent `2026-12-03T16:16:09Z`)

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: `_city()` in
  `tests/test_standard_eb.py` makes the same made-up city in every process.
  Before, it drew each street's effect while walking the sites' *sets* of
  street names, so which street got which draw followed Python's string
  hashing, which is randomised per process. Each test run (and each xdist
  worker) therefore fitted a different city. Now there is one draw per
  street, taken in sorted name order.
- Why it matters: `test_estimate_is_the_gamma_update_of_the_background`
  asserts that the fitted coefficient for arterial roads is positive. On CI
  (pull request 61, Python 3.12) it came out at -0.16 and the job failed; a
  rerun with no change passed.
- Changed areas and affected consumers: `tests/test_standard_eb.py` only.
  `tests/test_candidates.py` uses the same `_city()`.
- Verification (run by bsc-implementer):
  - Before the change, 30 runs with `PYTHONHASHSEED` 0 to 29 gave 30
    different cities (bike crash totals 547 to 1,043) and coefficients from
    -0.43 to +1.32; one of the 30 was negative.
  - After it, four hash seeds give the identical city (573 bike crashes,
    coefficient +0.70), and the two test files pass under hash seeds 0, 7
    and 23 (29 passed each time, with `-m ''` too).
  - `make check`: 772 passed, lint and mypy clean.
- Pattern inventory: the other made-up cities were checked for the same
  pattern. `bike_safety_ca.synthetic.make_city` already draws in sorted name
  order (identical crash table under three hash seeds).
  `tests/test_evaluation.py::_city` builds sets of names but draws nothing
  while walking them.
- Settled decisions (do not re-report): no expected value in any test
  changes. The city the tests now see is a new one (any city seen before was
  an accident of the hash seed), and every existing assertion holds on it.
- Known limitations and out of scope: the sign assertion is still a
  statement about one made-up city, now a fixed one; its margin (+0.70) was
  not widened further.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Collecting unique street names and drawing effects in sorted order removes the hash-dependent assignment and redundant per-site draws. The change preserves the fixture's intended street-effect model and leaves every test assertion intact.
- Validation: snapshot `tests/test_standard_eb.py` and `tests/test_candidates.py` with `PYTHONHASHSEED=23` and `-m ''`: **29 passed** (numerical-fit warnings emitted). Independent processes with hash seeds 0, 7, 23 and 99 produced identical SHA-256 digests of the bike/later/car counts, classes and street effects, with 573 bike crashes each.
- Review confined to `/tmp/bsc-review/flaky-eb-test-r1/` and this handoff; all inspected/generated fixture data were synthetic. No production data or outputs inspected.
- Acceptance does not authorize a commit, push or merge.
