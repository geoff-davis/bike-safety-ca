# Review: drive-on-left

## Current state

- Status: accepted in round 2
- Next action: open the pull request; merge waits for the user
- Base commit: `03cc047` (main); snapshot: `/tmp/bsc-review/drive-on-left-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `drive-on-left-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-drive-on-left`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T00:51:20Z`

## Handoff, round 1

- Tree: `c0773f4cd7ad782ce628f44756991f9d870a4626`
- Tier: Standard
- `staged.diff` is the whole branch against main, its first commit included.
- Intended behavior and acceptance criteria: a `Place` with `drives_on_left` may have collision
  diagrams. The crash is mirrored east for west, worked out by the existing code and mirrored
  back, in `diagram.fit`, `wrong_side_pattern` and the page's `plan`, which must agree.
  `compass_points=8` gives directions in eight points. Left-hand and eight-point wording sits in
  `left` and `eight` marks. California's pages stay byte for byte as they are.
- Changed areas: `report/diagram.py`, `keys.py`, `codes.py`, `movement.py`, `places.py`,
  `movement_map.html` and three test files.
- Verification:
  - `make check` passed on this tree.
  - California's version of the template is the same text as main's. All 22 site cities with
    PYTHONHASHSEED=0: 582 files, 22 maps, 0 differ. PDFs were not printed.
  - Browser, a made-up page with five crashes and its mirror image for driving on the right:
    the drawings mirror each other at 1100 px. On the left page alone: 390 px from a link to a
    corner and to a crash, and print. No script errors.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | page and Python sort alike, and like the mirror image | `test_keeping_left_the_page_and_python_sort_crashes_alike` | caught | |
  | two headings exactly 45 degrees apart, either way round | `test_eight_points_read_the_same_from_either_side` | caught | was asymmetric before this round |
  | wrong-side readings against the mirror image, all eight points | `test_a_crash_and_its_mirror_image_suggest_the_same` | caught | |
  | a party with no direction | `test_nobody_with_a_direction_suggests_nothing_where_traffic_keeps_left` | caught | |
  | U-turn symbol where paths do not meet | `test_a_u_turn_symbol_turns_away_from_the_side_traffic_keeps_to` | caught | text only |

- Settled decisions (do not re-report): exactly 45 degrees apart counts as along one line; two
  plain letters are read as letters, as for California.
- Known limitations and out of scope: no Finnish or other translation of the left-hand wording;
  a place that needs both stops the build until its table has it. No place uses this yet.

## Verdict, drive-on-left-1, round 1

- Tree: c0773f4cd7ad782ce628f44756991f9d870a4626
- DOL-01 (confirmed, blocking) in `src/bike_safety_ca/report/movement.py:339–344`, `_angle`. With eight compass points, pass a northbound cyclist going straight and a northeast-bound car turning right through `party_entry` with street bearings [19.4, 64.4]. Their snapped headings are exactly 45 degrees apart. Subtraction gives 45.00000000000001, so `_angle(car, bike)` gives 90 while the reverse gives 0. The pattern says “from the cyclist's left” while `wrong_side_pattern(entries, True)` says “going the same way”. Compare in integer tenths of a degree or allow for floating-point error at the boundaries. Add fractional snapped bearings to the reversal and mirror tests.
- All 496 tests in test_map_languages, test_other_place, test_movement_diagram and test_movement_page passed. The staged diff passed the reverse application check and the resolved California template matched the base byte for byte. I used synthetic inputs and did not repeat browser checks or city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `2fda09086a40f87182ae1e155d4eafe18614ba89`; snapshot: `/tmp/bsc-review/drive-on-left-r2/`
- DOL-01 fixed: `_angle` compares whole tenths of a degree, the precision bearings are kept in.
  The reversal and mirror tests now also use streets at fractional bearings, 19.4 among them,
  and fail without the fix. `make check` passed on this tree. Only `_angle` and tests changed,
  and California's four plain letters never reach the changed lines.

## Verdict, drive-on-left-1, round 2

- Tree: 2fda09086a40f87182ae1e155d4eafe18614ba89
- DOL-01 verified fixed. For 19.4° and 64.4° the crash pattern and wrong-side explanation now agree that both parties traveled the same way. Reversal and mirror checks passed for 43,200 synthetic cases at the four classification boundaries and 0.1° to either side.
- All 528 selected tests in test_map_languages, test_other_place, test_movement_diagram and test_movement_page passed. The staged diff passed the reverse application check and the resolved California template matched the base byte for byte. I did not repeat browser checks or city builds.
- No open findings.
- Verdict: accepted
