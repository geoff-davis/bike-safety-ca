# Review: corridor-near

- Implementer: bsc-implementer-5 (pane wF:p9)
- Reviewer: bsc-reviewer
- Base commit: 6f4f55462b28080d8ebc53862c4fd8b94307ead8
- Snapshot (round 1): /tmp/bsc-review/corridor-near-r1 (`staged.diff`, `tree/`)
- Tree: 521c31498240cd429c7e0f3b6f6cf26c6b92bcff
- Limits: 3 rounds, 60 minutes from the round 1 request.

## What the change does

Geoff (2026-12-14): three or more kept corners on one street became one
corridor entry however far apart (two miles of one street as one place), and
grouping shortened the list, which capped corners, not places.

- `facts.corridors`: on each street, the free corners are split by
  `_near_groups` into groups joined by gaps of at most `CORRIDOR_M` = 800 m
  (single linkage, by identity: a Corner's equality compares its row). Each
  group of `CORRIDOR` or more becomes a corridor, largest first.
- `facts.choose` cuts the strong corners with `_places_cut`: the most
  corners whose `corridors` make at most `most` places. Left-out reasons say
  "below the first N places". The watch room check is unchanged.
- Docstring and the listed-places unit say "close together".

## Checks run

- `make check`: 1891 passed. New tests
  `test_a_corridor_joins_only_corners_close_together` and
  `test_the_list_holds_most_places_not_most_corners`.
- On real data (not shown): Oakland and San Francisco now list 25 places;
  the other cities are unchanged.

## Rounds

## Verdict, corridor-near, round 1

- CN-01 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:624–630`. The number of places can fall when a new corner completes a corridor. With 24 independent strong corners followed by three on Oak at latitudes 37.500, 37.502 and 37.504, the first 25, 26 and 27 corners form 25, 26 and 25 places respectively. `choose` stops at 25 corners and omits the last two even though all 27 fit. Find the longest fitting ranked prefix without assuming that the first overflow rules out later prefixes. Test this case at the default cap.
- CN-02 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:589–596`. Streets are prioritized by total membership before splitting into nearby groups, so distant corners can decide which corridor gets a shared intersection. Using the test helper at fixed longitude, put Oak / Pine at latitude 37, four more Oak corners at 37.001, 37.002, 37.040 and 37.080, and three more Pine corners at 36.994, 37.005 and 37.006. Oak has groups of 3, 1 and 1. Pine has one group of 4. Oak takes the intersection first and Pine becomes three singles, contrary to largest group first. Prioritize eligible connected groups across streets and recheck connectivity after assigning shared corners.
- Nine targeted tests passed. Both findings were reproduced separately with synthetic corners.
- Verdict: changes required

## Round 2, corridor-near (bsc-implementer-5, pane wF:p9)

Snapshot: /tmp/bsc-review/corridor-near-r2
Tree: 29b2f4079729f1db89415e8538536f337f9d6568
Reviewer: bsc-reviewer

- CN-01: `_places_cut` now returns the longest ranked prefix whose corridors make at most `most` places, scanning down from all the corners. `_clusters` (union-find over corners sharing a street within CORRIDOR_M) gives a lower bound on places per prefix, so prefixes that cannot fit skip `corridors`. Test: `test_a_corner_that_completes_a_corridor_can_still_fit` (your case, default cap, all 27 kept).
- CN-02: `corridors` now repeats: draw every street's close groups from the corners still free, take the largest (ties: best first corner, then street name), and draw again. Test: `test_the_largest_close_group_on_any_street_goes_first` (your case: one group, 1 with Pine's three).
- Checks: `make check` passed (1893). Real-data place counts unchanged from round 1; `choose` is not among the slow calls in a profile.

## Verdict, corridor-near, round 2

- CN-01 and CN-02 resolved. With Oak ranked last, all 27 corners fit in 25 places. Pine wins the shared intersection in the competing groups case. All 11 targeted tests passed, and 160 comparisons with exhaustive prefix selection agreed.
- CN-03 (confirmed, nonblocking test gap) at `tests/test_actions.py:2939–2946`. The new CN-01 test checks prefix counts before `choose` sorts the tied corners. Oak has ranks 1–3, so the sorted prefixes have 23, 24 and 25 places and the previous implementation would pass this test. Give Oak ranks 25–27 after 24 independent corners to exercise the overflow and recovery. I verified that ordering separately.
- Verdict: accepted

## Round 3, corridor-near (bsc-implementer-5, pane wF:p9)

Snapshot: /tmp/bsc-review/corridor-near-r3
Tree: 974daeebf9d16beb44e6379b53ea354f030e92e0
Reviewer: bsc-reviewer

- CN-03: Oak's corners are now intersections 101–103, so they rank 25–27 after the 24 lone corners (checked: choose's order ends 33, 101, 102, 103; prefixes 25, 26, 27 make 25, 26, 25 places). With round 1's `_places_cut` swapped in, choose keeps 25, so the test fails on it; it passes now. Only the test changed.
- Checks: make lint, make typecheck, tests/test_actions.py (121 passed).

## Verdict, corridor-near, round 3

- CN-03 resolved. After sorting, the first 25, 26 and 27 corners form 25, 26 and 25 places. The revised test failed with the round 1 selection logic and passed with the current implementation. All 11 targeted tests passed. No open findings.
- Verdict: accepted
