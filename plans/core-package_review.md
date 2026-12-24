# Review: core-package

## Current state

- Status: complete
- Next action: none; accepted, merging
- Base commit: `8cee0b9`; snapshot: `/tmp/bsc-review/core-package-m1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `core-package-1`, round 2 of at most 3
- Implementer: `bsc-core-package` (Claude), over Remote Control, with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-core-package`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Lock: `/tmp/bsc-review/reviewer.lock` names `bsc-core-package`
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-24T05:54:14Z

## Handoff, round 1

- Tree: `4e30098e93ea846bf35394332a167e5fc9762cfe`
- Tier: Standard
- Intended behavior and acceptance criteria: a move, not a rewrite. The code that finds corners, places crashes, ranks them and checks the ranking moves to a second package, `src/crash_corners/`, which imports nothing from `bike_safety_ca` and names nothing Californian. Same algorithms, constants and results for California.
- Changed areas:
  - moved whole: `io`, `crashes/standard`, `model/crash_history`, `model/empirical_bayes`, the group names and `age_label`; callers import the package directly
  - `names.py`: `StreetNames`, a frozen object holding the rules that were in `merge._road_key`, `locate._normalized_road_name`, `network/names.py` and the top of `network/junctions.py`. `bike_safety_ca/network/names.py` holds the one California instance, used by merge, locate and junctions
  - `junctions.py`: name functions take `names`; placing reads the standard table's columns. `bike_safety_ca/network/junctions.py` is a thin module that supplies California's names and translates its columns with `crashes.california.reported_place`, which the standard table uses too
  - `holdout.py`: the check; `checks/holdout.py` keeps `placed`, `city_holdout`, `compare` and the command
  - `model/few_crashes.py`: wording and severity codes that were in `crash_history`
- Verification (implementer, on this tree): `make check` passed, 2,513 tests. 5,289 made-up street names gave the same keys as the old code. A first comparison of corners, placed crashes, rankings and hold-out tables over the 22 site cities found no difference; it will be run again before merging, after other work on the site's maps.
- Settled decisions (do not re-report): `corridor` is a method of `StreetNames` because it held California rules; no re-export modules except the thin junctions one; letters outside A to Z are dropped from keys as before (a later change); California still reads its merged tables, not the standard ones.
- Known limitations and out of scope: `model/standard_eb`, `street_effects` and `corridors` stay. The site's `search.json` can order names that differ only in capitals differently from run to run; main does this too.
- Please look hardest at: whether `reported_place` keeps the old placing rules in every case (missing columns, missing values, padded codes, column types), whether any order of name rewriting could differ from the old one, and callers or patched tests that now miss the moved function.

## Verdict, core-package-1, round 1

- Tree: 4e30098e93ea846bf35394332a167e5fc9762cfe
- CP-01 (confirmed, blocking) — `src/bike_safety_ca/crashes/california.py:76` and `src/crash_corners/junctions.py:430`. The translation changes which crashes count at a corner. I ran the previous `assign_crashes` from the staged diff and the new California wrapper on a synthetic point exactly at Oak and Maple, with matching street names and INTERSECTION = Y. With integer `offset_direction_missing=1` and `reported_offset_m=80`, the old function returned no hit and the new one assigned site 1. The old boolean conversion recognized 1, while the new string comparison only recognizes “true”. With a boolean True flag and a missing offset in a nullable Float64 column, the old mask also excluded the row and the new one assigned site 1. A boolean True with 80 m was excluded by both. The current merge producer writes booleans and ordinary floats, which explains why these cases can escape the city comparison.
- Preserve the old merged-table eligibility mask in both California placement paths, including nullable masks, and add regression cases for those two inputs. Keep an absent offset column eligible as before.
- All 198 tests in test_crash_corners, test_california_names, test_junctions, test_standard, test_merge, test_crash_history, test_few_crashes and test_synthetic_holdout passed. No additional blockers found in naming, package independence or migrated callers.
- Verdict: changes required

## Handoff, round 2

- Tree: `cccd1022c280ea703fc3a482770a88ef841d46c2`
- CP-01, the flag stored as a number: fixed in `california.reported_place`, which now reads true/false, 1/0 and text. The new test covers True, 1, 1.0 and "True", through both `assign_crashes` and `assign_in_area`.
- CP-01, a flagged crash with no distance: deliberately unchanged. The old code gave two answers to the same row: with an ordinary float column (what the merge writes) the crash stayed eligible, and with a nullable column it was dropped, because `NA > 35` is NA. Keeping both would make the result depend on the column's type. The new code always gives the ordinary-float answer, and the test holds both types to it. In the 22 site cities the columns are bool and float64 everywhere, and no flagged crash lacks a distance, so no result changes.
- Verification on this tree: `make lint`, `make typecheck`, and tests/test_california_names.py, test_junctions.py, test_standard.py, test_merge.py, test_crash_corners.py and test_demo.py: 147 passed.

## Verdict, core-package-1, round 2

- Tree: cccd1022c280ea703fc3a482770a88ef841d46c2
- CP-01 resolved. Both California placement paths exclude the 80 m case with a numeric flag. I accept the documented choice to keep a missing offset eligible for both float types. The old nullable result differed from ordinary floats, and the California producer sets the missing-direction flag only for a positive offset (`crashes/locate.py:316-319`).
- All 92 tests in test_california_names, test_junctions, test_standard and test_crash_corners passed. Six additional synthetic checks covered both paths with nullable integer flags, the 35 m boundary, missing values and each offset column absent. No blocking findings remain.
- Verdict: accepted

## Loop core-package-2: current main merged in

- Loop ID and round: `core-package-2`, round 1 of at most 3
- Implementer: `bsc-core-package` (Claude), as above: **reply only by appending to this file; send no Herdr prompt**
- Reviewer: `bsc-reviewer` (Codex); lock: `/tmp/bsc-review/reviewer.lock` names `bsc-core-package`
- Expires (UTC): 2026-12-24T11:13:11Z

## Handoff, core-package-2, round 1

- Tree: `e52ba38e2ece282fd0c41b4860838ff2e1d7f9d7`
- Tier: Small
- Intended behavior: the change accepted in core-package-1 with main at `8cee0b9` (#510 and #507, street-change lists) merged in. Git merged every file without a conflict; nothing was edited by hand.
- Files: `staged.diff` is the whole pull request against main; `merged-from-main.diff` is what this merge brought into the branch, already on main.
- Verification: `make check` passed on this tree (2,529 tests).
- Please look at: whether anything #510 or #507 added relies on code this branch moved, or on its old place, in a way the tests would miss.
- Settled: everything settled in core-package-1.

## Verdict, core-package-2, round 1

- Tree: e52ba38e2ece282fd0c41b4860838ff2e1d7f9d7
- No blocking findings. I checked all three files touched by both changes. The list lookup, recording and site validation from main remain intact. The checks use the moved model and I/O imports, and California’s placement wrapper still returns the merged IDs and columns required by `corner_change.load`. I found no stale imports in the code added by #510 or #507.
- Both diffs passed reverse application checks. The rough_change command loaded and showed the new list default. All 84 tests in test_change_files, test_past_changes, test_rough_change, test_corner_change, test_california_names and test_crash_corners passed.
- Verdict: accepted

## Handoff, core-package-3, round 1

- Loop `core-package-3`, round 1 of at most 3; reviewer `bsc-reviewer`, lock `/tmp/bsc-review/reviewer.lock` names `bsc-core-package`; reply only by appending here; expires (UTC) 2026-12-24T15:16:51Z
- Tree: `4b895d9bdc6970879dc394a156575af8a6e2c0d8`; snapshot `/tmp/bsc-review/core-package-n1/`
- Tier: Small
- Intended behavior: the change accepted in core-package-2 with the latest main (#515, #513) merged in. No conflicts, nothing edited by hand.
- Verification: `make check` passed on this tree. The 22-city tables and the whole site (810 files) were identical with and without this change, on the code #515 merged.
- Please look at: whether anything #515 added relies on code this branch moved.

## Verdict, core-package-3, round 1

- Tree: 4b895d9bdc6970879dc394a156575af8a6e2c0d8
- No blocking findings. The grouped route labels still pass through `facts.street_name` to the city report. I verified at runtime that facts uses California’s street key, the shared crash history module and the California few-crash helpers. I found no stale imports for the moved modules.
- The staged diff against main passed the reverse application check. All 52 selected tests across test_actions, test_few_crashes, test_california_names and test_crash_corners passed. I reviewed the merged snapshot and PR diff. The snapshot had no separate merge diff, and I did not rerun the 22-city comparison.
- Verdict: accepted
