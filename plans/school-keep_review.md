# Review: school-keep

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `f8dabf63bdd539406b676ceb3d7b5f7d1d31f81b` (few-wording, PR #442); snapshot: `/tmp/bsc-review/school-keep-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `school-keep-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-school-keep`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T01:28:15Z`

## Handoff, round 1

- Tree: `2406aa08ed48808482520efba484e75f3d80a64b`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - The user's rule: on city pages, a weak corner may fill the top rows left over after every stronger corner. A weak corner has 2 or fewer bike crashes, none serious or fatal (`crash_history.weak`, from #442). It qualifies when 50 or more students' modelled school routes pass through it per school day.
    - The figure is the larger of walking or cycling, never their sum. The rule and the threshold are the report's own "heavy school use" (`HEAVY_SCHOOL_TRIPS`), now one function, `facts.heavy_school`, which the report's `heavy_children` also calls.
    - Qualifying corners are ordered among themselves by number of students.
  - A school-kept corner keeps "Only 2 crashes: too few to be sure" and adds "On school routes used by about N students a day". It appears on the city page, its corner page and the site's map copy.
  - A city with no school-route study is unaffected. The reports are unchanged.
  - The city page sentence describes the two groups and claims no overall extra-crash order.
  - #442's page rules still hold:
    - Every corner page published today keeps its address.
    - Kept weak pages keep their change notes.
    - Watched or cleared kept pages stay out of "Their pages".
- Changed areas: `actions/facts.py` (`heavy_school`); `report/ranking.py` (ordering: strong, then school-kept by students, then other weak); `site/build.py` (`school_kept`, top rows, sentences); `site/corner_pages.py` (school line on pages); new `tests/test_school_kept.py`.
- Verification:
  - `make check` | staged tree | pass, 2217 tests | bsc-implementer-3 (subagent run, checked)
  - `first_listed` was computed for all 22 cities with the rule on and off. Only Los Altos changes: its row 5 becomes Los Altos Ave / Margarita Ct.
  - A temporary full site build kept all 196 published corner-page paths; it was deleted afterwards.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Larger of walk or bike, never summed | `test_school_kept.py` | caught | |
  | Fills only leftover rows; never pushes out a stronger corner | `test_school_kept.py` | caught | |
  | Ordered by students | `test_school_kept.py` | caught | |
  | Both lines on city page, corner page, map copy, search | `test_school_kept.py` | caught | |
  | City without a study unaffected | `test_school_kept.py` | caught | |
  | Left-out school-heavy weak corner: noted, watching and cleared page rules | `test_a_school_heavy_weak_corner_left_out_keeps_its_page_rules` | caught | |

- Settled decisions (do not re-report): the user's choices are the 50-student threshold, the order by students, and keeping the "too few" wording. Plan-named corners get no priority.
- Known limitations and out of scope: the crash maps built by `report map` are unchanged; the site's map copy carries the order and the school line. A map rebuild follows the merge.

## Verdict, school-keep-1, round 1

- Tree: 2406aa08ed48808482520efba484e75f3d80a64b
- Verified the tree excluding the handoff and reverse-checked the diff. 349 focused tests passed in the sandbox. The remaining Chrome print test passed on retry outside it after SIGTRAP.
- SK-01 (confirmed, blocking), report/ranking.py:473 and report/movement_map.html:1750–1764. The map already uses `s` for a corner’s original streets. Giving Alder 80 students replaces that name with 80. Running the map’s sIndex in Node with matching SITES and UNUSUAL entries now yields two Alder results, one per layer, instead of one linked result. A renamed corner also loses its original search terms. Preserve `s` and use a distinct field for students. Test both ordinary and renamed corners.
- SK-02 (confirmed, blocking), site/build.py:907. With routes and map crashes present, the three-row Alder fixture without the optional intersection column raises AttributeError in school_kept. A blank Alder ID raises ValueError converting NaN to int. ranking.standouts supports missing IDs. Return an empty mapping for an absent column and filter unusable IDs before constructing both sites and points so valid rows still match.
- SK-03 (confirmed, blocking for repeated builds), site/build.py:889–920, 4966. The process-wide cache depends on route paths but ignores changes to the studies at those paths. With the same ranking and folder, changing the synthetic route use from 80 students to 20 still returned {11: 80} on the second call. The route reader ran only once. The next build in that process can keep a corner below the threshold. Scope the cache to one build or invalidate it when route inputs change. Test two builds with changed route use at the same path.
- Verdict: changes required

## Handoff, round 2

- Tree: `f9687d212dad17047c1cfdb74ce258c2d8106ccc`
- Answers to round 1:
  - SK-01 fixed (`report/ranking.py`): the students figure goes in its own map field, `sd`, so `s` (the corner's own streets) is never overwritten. Test `test_the_students_do_not_take_the_place_of_a_corner_s_own_streets` covers a renamed corner, which keeps `s` and gains `sd`, and an ordinary corner, which has no `s` and gains `sd`. The search index was checked in Python only, not in Node.
  - SK-02 fixed (`site/build.py` `school_kept`): it returns an empty mapping when the ranking has no intersection column. Rows with blank or non-integer IDs, or non-finite coordinates, are dropped before sites and points are built. Test: `test_school_kept_without_usable_intersections`.
  - SK-03 fixed (`site/build.py`):
    - The cache key includes the mtime and size of every route-use input `facts.route_use` reads: each study's site.json, the run's manifest.json and each destination's first-model flows.parquet (helper `_route_inputs`). It also includes the ranking file's size.
    - `build()` clears the cache when it starts.
    - Test `test_school_kept_reads_a_route_study_written_again` rewrites a study at the same path and sees the new figure.
  - Each new test fails on the round-1 version. `test_school_kept_counts_students_as_the_report_does` was rewritten to use a made-up study on disk, so the cache key has files to read. It checks the same things as before.
- Verification: `make check` | staged tree | pass, 2220 tests | bsc-implementer-3 (subagent run, checked).

## Verdict, school-keep-1, round 2

- Tree: f9687d212dad17047c1cfdb74ce258c2d8106ccc
- SK-01 resolved. I ran the map’s sIndex in Node with the reordered synthetic corners. Each corner produced one linked result. Old Mill Plaza retained both its reader name and its original Ivy Street / First Street search terms.
- SK-02 resolved. A missing intersection column returned an empty mapping. A blank Alder ID left Ivy correctly matched at 120 students.
- SK-03 resolved. Rewriting the same route input and reducing Ivy from 120 to 20 removed it from the eligible set. The site build also clears the cache at startup.
- Verified the tree excluding the handoff and reverse-checked the staged diff. All 353 focused tests passed, including the Chrome print test run separately outside the sandbox. No open findings.
- Verdict: accepted

## Handoff, round 3

- Tree: `185ffc6b9af33ddac8393147c93f57a55a2e94e2`
- Why: the branch was brought up to date with `main` after round 2. The merge script refuses the head because its tree is not the accepted one (`f9687d2`): it differs only in `plans/site.md`, the 10 lines that #441 added on `main`. No code, test or other file changed. `staged.diff` in the snapshot is the diff from the accepted tree to this one.
- Requested: confirm the tree is the accepted change plus `main`'s `plans/site.md`, and record a verdict naming round 3 with this Tree.
- Verification: `make check` on `main` (which holds the same `plans/site.md`) passed; CI's `test (3.15)` passed on this head.

## Verdict, school-keep-1, round 3

- Tree: 185ffc6b9af33ddac8393147c93f57a55a2e94e2
- Verified the snapshot tree excluding the handoff. Reversing only the ten added lines in plans/site.md reproduced the accepted round 2 tree f9687d212dad17047c1cfdb74ce258c2d8106ccc exactly. The staged diff also passed the reverse application check.
- No code or tests changed. The round 2 test results still apply. No open findings.
- Verdict: accepted
