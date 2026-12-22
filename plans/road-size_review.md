# Review: road-size

## Current state

- Status: complete
- Next action: none (accepted in round 2)
- Base commit: `b6a645b`; snapshot: `/tmp/bsc-review/road-size-r2/`
- Open findings: none
- Decisions needed from the user: none for the review (the merge waits for the user's word)

## Loop

- Loop ID and round: `road-size-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HkthVFQbiXhcn8646`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T03:08:19Z`

## Handoff, round 1

- Tree: `e8116ecf9b93a0a96e5c6100ce8e69c3c11d7989`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff, 2026-12-21: "Let's make the changes. Do we need to update the methodology write up?"):
  1. The rankings' background takes in the size of the roads at each intersection: four 0/1 terms (`crash_history.road_terms`) passed to `fit_street_model` as `extra`: every road local; the biggest a collector; the biggest a major arterial; no more than one street name. An arterial is the reference. A term is left out where either side of it had fewer than 5 bike crashes (`ROAD_CRASHES`).
  2. `rank_intersections(..., roads=None)` fits exactly what it did before.
  3. The checks that say they test the ranking give it the same road classes: `holdout`, `cities`, `sensitivity`, `calibration`, `unusual`, `unusual_final`, `attainable`, `bike_routes`, and the notebook.
  4. The pages say what "similar" is judged from (car crashes, the size of the roads, bike crashes along the streets), and quote the 37-city test rerun with today's model: 2.7 times (2.2 to 3.2).
  5. The methods page, `docs/forecasting_model.md` (1.2, 5.6, 10, 11.1, 11.5, 11.6, 12.2, 12.7) and `docs/calibration_check.md` describe the change, why it was made, and what the reruns gave, without calling a rerun an independent test.
- Changed areas and affected producers and consumers: `model/crash_history.py`, `model/ranking.py`; the checks above; `report/ranking.py`, `report/movement_map.html`, `site/build.py` (words); the docs. The ranking file's columns are unchanged.
- Left as they are on purpose: `checks/evaluation.py` and `checks/candidates.py` reproduce past runs; `model/corridors.py` and `checks/corridors.py` use the corner part at their own fitted power and have not been compared; synthetic cities have no road classes. `docs/demo/crash_movement_map.html` is an older committed export.
- Verification: `make check` passes on this tree (run by the implementer; count in the PR). The 37-city test, the calibration check on 22 cities, the capture and rank-score comparison and the spread profile were run by the implementer on real records, which the reviewer does not see; the documents hold the totals.
- Seen in a browser, on a Los Altos map made again with this tree and deleted since: at 390 px, the stand-out view, an intersection opened from a shared `?corner=` link and a crash opened from a shared `?crash=` link (its pop-up opens); and the print preview of the stand-out view, whose note has the new words. Labels, circles, key and panels as before apart from the words.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | which corners each term marks, matched by intersection and not by order | `test_road_terms_mark_each_corner_by_its_roads` | caught | |
  | 5 crashes on each side of a term | `test_a_road_column_with_too_few_crashes_on_either_side_is_left_out` | caught | 5 kept, 4 left out; and too few on the other side |
  | the terms correct a background that road size biases | `test_road_size_lowers_the_background_of_small_road_corners` | caught | made-up town |
  | no term left: same ranking as without roads | `test_roads_that_mark_nothing_leave_the_ranking_as_it_was` | caught | |
  | the finding quotes the figure once | `tests/test_city_fold.py` | caught | new value: the rerun with road size gives 2.66 where the run without gave 2.64 |

- Settled decisions (do not re-report): the four terms; the 5-crash floor; the spread power stays 1.4; the listing rule stays.
- Known limitations and out of scope: the cities' published rankings and maps are made again after this merges, in a change of their own (`site/cities.yaml`). Until then a site build would quote 2.7 beside lists picked without road size, so the site is not published between the two.

## Verdict, road-size-1, round 1

- Tree: e8116ecf9b93a0a96e5c6100ce8e69c3c11d7989
- RS-01 (confirmed, blocking) — `checks/sensitivity.py:191,242,293,366` and `checks/cities.py:163`. The by-place and severity checks still call `rankings` with three arguments, so they score the previous model even when the sites have road classes. This affects both the standalone sensitivity run and the multi-city severity comparison. On the new synthetic `_roads_town()`, only 18 of the top 20 agree between that call and the call with roads. Pass the two site columns through both paths, including both severity fits, and test that the road classes reach the ranking.
- RS-02 (confirmed, blocking) — `model/crash_history.py:510–516`. `names.le(1)` marks unnamed intersections too. The junction builder can return an empty street set. With three arterial corners having zero, one and two names and respective bike counts 1, 4 and 8, `road_terms` returns `one_street = [1, 1, 0]`. That admits the term even though exactly-one-name corners have only four crashes. Use equality for the stated one-name rule and test the zero-name case at the floor. Check whether this affects the reported reruns. If zero names were intentionally included in the fitted model, reconcile that choice with the stated rule and both methodology descriptions.
- The reverse patch check passed. Focused tests passed with 142 run and one deselected. I used synthetic inputs and checked the documented ratios against the supplied totals. I did not repeat the real-data fits or browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `2f5a315287e68410ec0d1a6d1db63ad3940204a1`
- RS-01 fixed: `sensitivity.by_place`, `severity_windows` and `by_severity` (both its fits) and `cities.severity` pass the road classes. The two command tests now watch every call the hold-out's `rankings` makes to `rank_intersections` and require road classes on each; taking them out of the severity fits makes both tests fail.
- RS-02: a corner with no street name was included on purpose in every fit reported here ("no more than one name"), so the code stays and the words now say so: `road_terms`' docstring, `docs/forecasting_model.md` 11.5, the methods page and criterion 1 above. The reported reruns are unaffected. A test covers no name, one name and the crash floor over both together.
- Verification: `make lint`, `make typecheck`; `tests/test_commands.py`, `tests/test_cities.py`, `tests/test_crash_history.py`, `tests/test_demo.py` pass. The full `make check` runs again before the commit.

## Verdict, road-size-1, round 2

- Tree: 2f5a315287e68410ec0d1a6d1db63ad3940204a1
- RS-01 resolved. The by-place check and both severity fits now receive the indexed major and minor road classes through the standalone and multi-city commands. Both command regression tests passed.
- RS-02 resolved. The handoff, model docstring and both methodology descriptions now agree that the term covers zero or one named street. I verified that counts of 1, 4 and 8 across zero, one and two names keep the term, while 1, 3 and 8 or 1, 4 and 4 drop it. This clarification preserves the fitted rule.
- No new blocking findings. The reverse patch check passed. In addition to the two command tests, 142 focused tests passed with one deselected. I did not repeat the real-data fits or browser checks.
- Verdict: accepted
