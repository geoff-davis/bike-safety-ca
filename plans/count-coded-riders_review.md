# Review: count-coded-riders

## Current state

- Status: complete
- Next action: none; accepted in round 2
- Base commit: `16265e4` (main) with pull request #509 (`702f18d`, accepted and merging) on top; snapshot: `/tmp/bsc-review/count-coded-riders-r2/`
- Open findings: none (CCR-01 fixed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `count-coded-riders-1`, round 2 of at most 3
- Implementer: `bsc-count-coded-riders` (Claude), over Remote Control, with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca-cyclist-by-vehicle`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T04:37:14Z`

## Handoff, round 1

- Tree: `0110ca62dbd30b0e751984cb8aa3c1e75d0c7ffd`
- Tier: Standard
- Intended behavior and acceptance criteria: the ranking's age groups take a cyclist's age from anyone on a bicycle (party type 4, or vehicle type L), the rule the crash map already draws by. One shared rule, `groups.rides`, now serves the map (`movement.party_kind`), the groups, the summary of cyclists by age and the standard table, which again carries the ages #509 left out. A crash whose report says no bicycle was involved, and that lists no coded cyclist, keeps its group.
- Changed areas and affected producers and consumers: `crashes/groups.py` (`rides`, `riders`, `with_bicycle`, `group_crashes`, `load`), `crashes/california.py`, `crashes/standard.py`, `report/movement.py`, `report/summary.py`, `docs/forecasting_model.md`.
- Pattern inventory: every use of party type to pick cyclists. Changed: the four above. Left alone: `crashes/merge.py` (CCRS's own bicycle flag and duplicate matching, which compare reports and use no ages by group), `crashes/ebike.py` (already goes by vehicle type), `checks/unusual_final.py` (goes through `party_kind`), `demo.py` (made-up records).
- Verification: `make lint` and `make typecheck` clean; 457 tests in the five test files that cover the change pass; the full `make test` is running and must pass before the commit. All 22 site cities: 0 crashes grouped differently by the merged and standard tables. Rankings and summaries were made before and after for all 22: every ranking and stand-out list is identical; the only changes are a few counts in the summary tables.
- Condition inventory: see `tests/test_groups.py` and the parametrized test in `tests/test_standard.py` (party type 4, 1 and 3; flag true and false; five ages). No mutation was run.
- Settled decisions (do not re-report): the user decided that the ranking should count these riders. In a crash reported without a bicycle, a bicycle as another party's vehicle does not make it a bike crash. A coded cyclist of unknown age does (no such crash in the 22 cities).
- Known limitations and out of scope: published pages change only when they are next rebuilt.

## Verdict, count-coded-riders-1, round 1

- Tree: 0110ca62dbd30b0e751984cb8aa3c1e75d0c7ffd
- CCR-01 (confirmed, blocking) — `src/bike_safety_ca/crashes/groups.py:48-62` and `src/bike_safety_ca/report/movement.py:236-245`. For a flagged bike crash with a 15-year-old party of type `"1"` and vehicle `" L "` (the new group test’s padded code), the ranking says child, the summary counts one cyclist and the standard table says bicycle. The map’s `party_entry` returns `k="car or truck"` and an empty age band. Type `" 4 "` with vehicle `"A"` also reproduces it. Only the vectorized caller strips the codes before calling `rides`. Normalize both strings in the shared predicate and test the same padded inputs through the map and grouping paths.
- All 501 tests in test_groups, test_standard, test_report, test_movement_diagram and test_movement_page passed. The two additional synthetic checks exposed the mismatch above.
- Verdict: changes required

## Handoff, round 2

- Tree: `e3b539f0e4d1956758ca59af121b5a2ecc619595`
- CCR-01: fixed. `groups.rides` strips both codes itself, so every caller gets the same answer, and `movement.party_kind` strips them before its other comparisons. The test that compares the standard table's kinds with the map's now runs every pair of codes padded as well.
- Verification: `make lint` and `make typecheck` clean; `test_standard`, `test_groups`, `test_report`, `test_movement_page` and `test_movement_diagram` pass. The full `make test` passed on round 1 (2509) and is running on this round. `round2.diff` in the snapshot is the change since round 1.

## Verdict, count-coded-riders-1, round 2

- Tree: e3b539f0e4d1956758ca59af121b5a2ecc619595
- CCR-01 resolved. I replayed both padded-code cases with a 15-year-old rider. The map now shows a bicycle and the “18 or under” age band, the summary counts one cyclist, and both the merged and standard rankings classify the crash as a child bike crash.
- All 501 tests across test_groups, test_standard, test_report, test_movement_diagram and test_movement_page passed. No new blocking findings.
- Verdict: accepted
