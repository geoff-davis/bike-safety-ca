# Review: kind-map

The crash map marks the corners where one kind of crash stands out, the same list
and test as the city report's (PR 375), and can pick out those crashes.

## Current state

- Status: complete (accepted in round 2; KM-02 Area edge left, nonblocking)
- Next action: reviewer, round 2
- Base commit: `a02a431` (branch `street-map`, PR 378, not yet merged: this change stacks on it); snapshot: `/tmp/bsc-review/kind-map-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `kind-map-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-kindmap`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T20:53Z`

## Handoff, round 1

- Tree: `76e40f5a989ba2f6d5502fe04ec25e385048ced2`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - New `report/kinds.py`: `excess` (moved unchanged from `facts.excess_kinds`, which is
    now an alias), `metres` (moved from facts), `tallies` (each corner's conflict kinds
    from map crash rows at given corners in given years; the loop facts.crash_kinds had,
    now shared), `for_map` (the report's list, top `TOP`=10, for the page: place, si,
    name, lat/lon, kind, x, of, others' share, and `ix`, the indices into the page's DATA
    of the crashes counted). A ranked corner whose map intersection is more than 15 m
    away is left out (the report raises instead). KIND_* constants in facts alias kinds'.
  - `facts.crash_kinds` keeps its site check and output; only the tally moved.
  - `movement.build(kind_corners=, kind_years=)` computes `for_map` after the rows and
    fills `/*KINDS*/`; `__main__` passes the ranking's in-city corners and ranked years
    (the report's inputs: `ranking._in_city(ranking.read(path))`, `ranking.period`).
  - Page: green diamonds (`marked` "kinds"; default on in the stand-out view, a Layers
    row elsewhere; print "also shown"); a stand-out corner's pop-up names its kind; a
    table after the stand-out list; "See these N crashes" (`seeKind`) opens the corner's
    crashes with those crashes picked (`hk`, a Set of DATA rows) and the rest faint (dots
    and circles), with a "Picked:" note and "Show every crash"; cleared by a view
    change, a filter change or reset.
  - No kinds (none found, no ranking, a ranking with no placed corners): nothing changes.
- Browser checks (AGENTS.md), on a Berkeley map built from this code with real data (not
  in the snapshot; one corner found, 8 of 8 of one kind): desktop stand-out view at the
  corner (diamond, table, pop-up line); 390 px `?view=crashes&marks=kinds&corner=<lat,lon>`
  (opens on the corner, diamond round its diagrams); print preview of the stand-out view
  (also shown line, key row, the table on page 2).
- Verification: `make check` | staged tree | 1945 passed | slow deselected | bsc-implementer-5.
  New tests: tests/test_kinds.py; tests/test_movement_page.py `-k kind`.
- Settled decisions (do not re-report): Benjamini-Hochberg at 10% (Geoff); the map shows
  the report's list, not a separate one; the street-map view and its findings are PR 378's.
- Known limitations: unlike a picked pattern (`pattern=`), the kind pick is not written to
  the address, so Copy link keeps the corner but not the pick; left for a later change.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, kind-map-1, round 1

- KM-01 (confirmed, blocking) in `report/movement_map.html:1038,1176,1405,1413–1414`. With four picked rows of pattern right and a fifth of pattern other, open `?view=unusual&pattern=other` and choose “See these 4 crashes”. Both picks remain active. All five rows are faint and two “Show every crash” buttons appear, each clearing only one pick. Make pattern and kind picks mutually exclusive in both directions and test switching between them.
- KM-02 (confirmed, nonblocking) in `report/movement_map.html:1035–1038,1112`. With four picked crashes in 2020 and one unrelated crash in 2024, `?view=unusual&y0=2024` then “See these 4 crashes” shows zero picked crashes. The ordinary corner link intentionally preserves filters and offers a recovery button. Consider indicating that the kind link is subject to filters or widening conflicting filters for this explicit selection.
- KM-03 (confirmed, blocking) in `report/kinds.py:tallies` and `report/movement_map.html:825,1071–1072`. Adding four in-period rows with empty pk to corner 1 in the kinds fixture gives ten in-period bike crashes. The popup says “5 of its 6 bike crashes”. Six is the count with a known kind. Qualify the denominator and comparison in the popup and table with the classification requirement and the ranked years when supplied.
- KM-04 (confirmed, blocking) in `report/kinds.py:142`, `report/movement_map.html:825,1071` and `actions/facts.py:1600`. With five falls in six at the corner and one fall in 68 elsewhere, the report shows 1%. The map rounds 1/68 to 0.015 and then displays 2%. Compute the displayed percentage once with the report's rounding rule from the original share and use it in both map locations.
- 29 selected tests passed. I reproduced the cases above with synthetic inputs and the Node page harness. I did not repeat the browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `27cdf09e5f5e45d2729f212ab8249e93a008c764`
- Fixes:
  - KM-01: `seeKind` clears `hi`; a pattern row's click clears `hk`. One pick at a time.
    Test: `test_a_kind_of_crash_that_stands_out_is_marked_and_picks_out_its_crashes`
    (`swap`, and the template's pattern handler).
  - KM-02: `seeKind` puts the filters (Area aside, which `seeAt` widens) back to their
    start values when any of the kind's crashes would be hidden, so the pick is never
    empty. Test: same (`widened`).
  - KM-03: the pop-up says "x of its N bike crashes in <years> whose movements are
    recorded"; the table's note says Here and Other corners count crashes whose movements
    are recorded, in the years. `for_map` gives `y`. Test: same (pop-up text).
  - KM-04: `for_map` gives `pc = round(100 * share)`, the report's rounding; both pop-up
    and table use it. Test: `test_the_map_marks_the_corner_where_one_kind_stands_out`.
- Verification: `make lint`, `make typecheck`, `pytest tests/test_kinds.py
  tests/test_movement_page.py tests/test_actions.py tests/test_report.py tests/test_commands.py` | 556 passed.

## Verdict, kind-map-1, round 2

- KM-01, KM-03 and KM-04 resolved. The kind pick replaced the previous pattern and left all four picked rows bright. The popup and table qualified the count by movements and years, and both showed 1% for 1/68.
- KM-02 (confirmed, nonblocking) in `report/movement_map.html:755–759,1035–1042`. The original year and darkness cases now show all four picks. One Area edge remains. With Area set to city only, four picked rows outside the line and the ranked latitude 0.00005 degrees from the map intersection (about 5.6 m, within the allowed 15 m), the panel reports zero picked crashes in view. At identical coordinates it shows four. The five-decimal coordinate lookup misses the site. Consider widening Area directly when any indexed row has a false la flag.
- The staged diff checked against the snapshot. 29 selected tests passed. I used synthetic cases in the Node harness and did not repeat the browser checks.
- Verdict: accepted
