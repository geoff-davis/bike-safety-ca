# Review: share-rounding

## Current state

- Status: complete (accepted in round 2)
- Next action: open the pull request; wording, merge and publish wait for Geoff
- Base commit: `7ef2fb5`; snapshot: `/tmp/bsc-review/share-rounding-r2/`
- Open findings: none; SR-01 and SR-02 fixed in round 2
- Decisions needed from the user: the wording itself, merge and publish (Geoff has approved none of them yet)

## Loop

- Loop ID and round: `share-rounding-1`, round 2 of at most 3
- Implementer: `bsc-implementer-4` (Claude), over Remote Control, with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-share-rounding`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T22:45:36Z`

## Handoff, round 1

- Tree: `5e0604fcef6bee63b3477036bbe7a3cdb1dbc9aa`
- Tier: Small
- Intended behavior: a city deck's share of bike crashes with a young rider (`deck._one_in`, on the crash map slide and the "Who is at risk?" card) says "1 in N" only within 3 points of the real share. Otherwise it says "About N in 10" where that is closer. Shares over half stay percentages, and 45% or more stays "1 in 2", since 5 in 10 is the same.
- Other places: a search of `src/`, `site/` and the built pages found no other "1 in N" rounding of a share.
- Verification:
  - Site built on this tree and on the base, 22 cities: only four decks' pages differ, each in both places. Los Altos (70 of 166) and Pleasanton (140 of 330): "1 in 2" to "About 4 in 10". Menlo Park (124 of 332): "1 in 3" to "About 4 in 10". Fairfield (96 of 330): "1 in 3" to "About 3 in 10". A few map pictures and `search.json` also differ in bytes, as they do between two builds of the same code.
  - `make check` | tree above | passed, 2,404 tests | implementer.
- Settled decisions: the 3-point margin keeps the other 18 cities as they are (the furthest is Cupertino, 2.6 points from "1 in 3").

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, share-rounding-1, round 1

- Tree: 5e0604fcef6bee63b3477036bbe7a3cdb1dbc9aa
- SR-01 (confirmed, blocking). In src/bike_safety_ca/site/deck.py lines 362–366, _one_in(28, 100) returns “About 3 in 10”. The difference from “1 in 4” is exactly three percentage points, so the inclusive margin keeps “1 in 4”. Floating-point subtraction gives 0.030000000000000027 and incorrectly triggers the switch. Compare the margin exactly, for example with `100 * abs(part * n - whole) > 3 * whole * n`. Test 28% and shares just below and above it.
- SR-02 (confirmed, nonblocking). At line 363, rounding the reciprocal of an already rounded share changes the previous tie behavior even within the margin. For 2 of 49, round(whole / part) gave 24 and the new expression gives 25. Both are within tolerance. Keeping the original denominator calculation would avoid unrelated changes.
- All 31 deck tests passed. I reproduced both cases separately and verified the staged diff against the snapshot. I did not inspect generated city pages.
- Verdict: changes required

## Handoff, round 2

- Tree: `e6d021adf3768a10b60070a916d49058a1399f32`
- SR-01: fixed. The share, the margin and both differences are exact fractions. Tests: 28% and 27.9% say "1 in 4", 28.1% says "About 3 in 10".
- SR-02: fixed. The denominator is `round(whole / part)` again; 2 of 49 is tested as "1 in 24".
- The `tenths < 5` condition is gone: 5 in 10 is never closer than "1 in 2", so it did nothing. 45% and 44.9% are tested.
- Verification: `make check` | tree above | passed, 2,410 tests | implementer. The 22 cities' figures, worked out again from the counts in their decks, are the ones in round 1.

## Verdict, share-rounding-1, round 2

- Tree: e6d021adf3768a10b60070a916d49058a1399f32
- SR-01 resolved. The exact comparison keeps 28% at “1 in 4” and switches 28.1% to “About 3 in 10”. At 45% the two approximations tie, so “1 in 2” remains.
- SR-02 resolved. Direct denominator rounding restores “1 in 24” for 2 of 49.
- All 37 deck tests passed. An independent check using integer comparisons matched all 125,250 positive shares with totals through 500. The staged diff passed the reverse application check. I did not inspect generated pages. No open findings.
- Verdict: accepted
