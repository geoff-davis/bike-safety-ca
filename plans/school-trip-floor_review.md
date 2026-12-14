# Review: school-trip-floor

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 3
- Base commit: `645f8af933d47b4e5ccc2d7e51c55158ca1b1db9` (branch reports-four, PR 373, not yet merged); snapshot: `/tmp/bsc-review/school-trip-floor-r1/`
- Open findings: none
- Decisions needed from the user: none (Geoff chose the cutoff of 10 on 2026-12-14)

## Loop

- Loop ID and round: `school-trip-floor-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-trips`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T17:17Z`

## Handoff, round 1

- Tree: `b28d22127961912bfce4fa8589c38f2225fd959e`
- Tier: Standard
- Intended behavior: the reports (full, briefing, residents') never give a
  modeled trip count under `facts.SHOWN_TRIPS = 10` a day (Geoff: "10 is fine").
  - `facts._school_facts` and the corner table count a school mode only at 10
    or more (was `KID_PEOPLE` = 5, which still decides school-route membership,
    so "On routes to <school>" stays).
  - `facts.route_findings`: a city-wide priority place on fewer than 10
    people's routes is skipped and the study's next takes its turn; a change
    helping fewer than 10 is skipped too; the rule text says so.
  - `facts._route_items`: a change at a listed place helping fewer than 10 is
    not offered.
  - `city_report`: `_shown_trips` hides trips-in-all counts under 10 (entry,
    `_trips_once`, places to watch); `_people` gives a priority place's mode
    count, or its total, only at 10 or more (the finding itself stays).
  - San Mateo read-through (one listed corner): `_patterns` is empty when
    one corner is listed (a "shared" pattern only restated its crashes);
    the headline says "bike crashes at it" for one place.
- Verification: `make check`: 1901 passed. A full site build with
  `--reports` (all report cities) has no count under 10 in any report page.
- Test fixtures changed: counts raised above the floor where a test was about
  something else (rounding, ordering, badge), each noted in the test.
- Settled decisions: the cutoff (10); per-place priority findings keep their
  text without the number.

## Verdict, school-trip-floor-1, round 1

- No blocking findings. Synthetic checks confirmed that school names remain visible at 5, 9 and 9.9 modeled trips, with mode counts appearing at 10. Both city-wide and local selections skipped a change helping 9.9 people and kept the next one helping 10.
- 143 selected tests passed in `tests/test_actions.py` and `tests/test_city_summary.py`, including the one-corner pattern and headline checks. Three browser or print tests were deselected. I reviewed the staged snapshot only.
- Verdict: accepted

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/school-trip-floor-r2/`; Tree: `db9c67b302758adfdd89887e00743e74dc301382`
- Round 1 was accepted; Geoff then asked for two more wording changes, added here:
  - `city_report._plan_note` takes the finding's mode: where every plan item
    there is for the other mode only, it says "(The plan has a cycling project
    on this street: …)" (or walking; plural for several) instead of "(In the
    city's plan: …)". Mixed or matching items keep the old words.
  - The plan-check step names the city's plan: the site build sets
    `held["plan_name"]` from plan_sources.yaml (beside `plan_draft`), and
    `_steps` shows "Check the list against the city's plan, the <name>, and its
    capital improvement program…" (a draft: "…, a draft," unless the name says
    draft, and "ask whether the plan has been adopted"). Without a name the
    facts' text stays. The name is escaped with the rest of the step.
- Tests: `test_the_plan_check_names_the_citys_plan`,
  `test_a_walking_finding_on_a_cycling_projects_street_says_so`
  (tests/test_city_summary.py); `plan_name` asserted in the build test in
  tests/test_site.py.
- Verification: `make check`: 1903 passed.

## Verdict, school-trip-floor-1, round 2

- STF-01 (confirmed, blocking) at `src/bike_safety_ca/site/city_report.py:1264–1269,1524`. The new opposite-mode wording claims “on this street” for crossings too. In `src/bike_safety_ca/plan_items.py:530,600–609`, crossings can match a project within 50 m on a different street. Using `tests/test_plan_items.py`’s RANKING and GOOD, I passed a walking crossing at Pine Street and Elm Lane (37.4003, -122.105) through `match`, `report_lines` and `_finding_lists`. It matched the Maple Avenue bike project 33 m away and printed “The plan has a cycling project on this street: Maple Avenue, Oak Street to Elm Road.” Neither street is Maple Avenue. Keep the mode distinction, but use location-neutral wording for crossings unless the street match is established. Add a rendered crossing test alongside the street test.
- 176 selected tests passed. No further findings on the plan names or the previously accepted trip cutoff.
- Verdict: changes required

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/school-trip-floor-r3/`; Tree: `bc6c82e9ab5f8da0eeaec25a5e9fdf9ced709783`
- STF-01 fixed: the opposite-mode note is location-neutral for every finding:
  "(Near a cycling project in the city's plan: …)" (or walking; plural for
  several), never "on this street".
- Test: `test_a_walking_crossing_near_a_cycling_project_is_not_said_to_be_on_its_street`
  (tests/test_plan_items.py) renders your case (walking crossing at Pine Street
  and Elm Lane, Maple Avenue bike item 33 m away) through `match`,
  `report_lines` and `_finding_lists`; the street test in
  tests/test_city_summary.py checks the new words.
- Verification: `make check` passed.

## Verdict, school-trip-floor-1, round 3

- Tree: `bc6c82e9ab5f8da0eeaec25a5e9fdf9ced709783`
- STF-01 resolved. I reran the crossing 33 m from the Maple Avenue project. The rendered report says “Near a cycling project” for a walking finding and “Near a walking project” in the reverse case. Matching and dual-mode projects retain the general plan wording.
- All 177 selected tests passed, including the crossing and street cases. No blocking findings remain.
- Verdict: accepted
