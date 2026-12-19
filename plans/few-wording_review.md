# Review: few-wording

## Current state

- Status: complete (accepted in round 2)
- Next action: reviewer reviews round 1
- Base commit: `b357130b0f9c913cf8caf75fc8b5862ef4c31fc8`; snapshot: `/tmp/bsc-review/few-wording-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `few-wording-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-few-wording`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T00:35:00Z`

## Handoff, round 1

- Tree: `30a1e73e2a06b65363f77a239d1b6c06bbfd6ed9`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - One shared rule, `crash_history.weak(bike, severe)`: a corner is weak when it has 2 or fewer bike crashes and none of them serious or fatal (`SEVERE = ("1", "2")`). `FEW` and `SEVERE` moved from `actions/facts.py` to `model/crash_history.py`; `facts.FEW` and `facts.SEVERE` still point at them. The report's places-to-watch rule (`facts.choose()`) behaves exactly as before.
  - The crash map, site and printed stand-out list call a weak corner "Only 2 crashes: too few to be sure" in place of its chance wording. They list weak corners after the others, keeping each group's order, and number them again. On the map, weak corners get the light-purple ("unlikely") badge, plus a line in the key and the list note.
  - A weak corner never fills a city-page top-5 place: a city with 3 stronger corners shows 3. Weak corners are also kept out of `search.json`, the region page's top 3 and the cross-city tags. The city page says how many it left out and why. If every corner in a city is weak, the page says so.
  - No corner page live today disappears. A weak corner that had a page under the old order (in the first 5, with watched changed corners left out) keeps it at the same slug and path. The page carries the "too few" line and no number, and the city page links it under "Their pages". Any corner page of a weak corner, including one from the risky list, shows the line where the stand-out sentence goes.
  - Crash maps made before this change keep working: the site reorders and renumbers the map's stand-out data with `ranking.weak_last` (`build.as_listed()`), wherever it reads it. It also rewrites the copied `crash-map.html`, so links, search entries, corner pages and pop-up numbers all agree. An old map keeps its old JavaScript, so its badge colours and list text change only once `report map` is run again.
- Changed areas and affected producers and consumers:
  - Model: `model/crash_history.py`, which adds `weak`, `FEW` and `SEVERE`.
  - Report: `actions/facts.py`; `report/ranking.py` (`severe_at`, `with_weak`, `weak_last`, `few_words`, and the `chance()` and `stands_out()` wording); `report/movement.py` (applies `weak_last` when building the map); `report/movement_map.html`; `report/__main__.py` (the printed list is numbered as on the map).
  - Site: `site/build.py` (`unusual`, `_listed`, `first_listed`, `as_listed`, `road_note`, a cached `map_crashes`, the "Their pages" line and the city-page sentence); `site/corner_pages.py` (`listed`, `_paged_before`, `weak_pages`).
  - Decks read the stand-out order from the map, through the rewritten copy.
- Pattern inventory: every reader of the map's stand-out data in `site/build.py` goes through `as_listed()` (page links, pattern column, search, corner pages, the copied map and the deck).
- Verification:
  - `make check` | staged tree | pass, 2209 tests | slow tests deselected | bsc-implementer-3
  - Temporary site builds of Los Altos, Fairfield, Pleasanton, San Francisco and Sunnyvale, compared with today's published build. Every live corner-page path is still there: Los Altos 11 → 12 pages, Fairfield 9 → 9, Pleasanton 9 → 9. Top 5: Los Altos 4 rows, Fairfield 3, San Francisco and Sunnyvale unchanged.
  - Browser check of the crash map, with the Los Altos map rebuilt by `report map` from this code into a scratch folder that was deleted afterwards:
    - Phone width (390 px): the page lays out as before.
    - Shared link `?corner=<lat,lon>&open=1` to a weak corner, at phone width: the pop-up reads "number 6: 2 bike crashes … Only 2 crashes: too few to be sure".
    - Print preview of `?view=unusual`: weak corners come last (6–10) with "· only 2 crashes: too few to be sure" in light purple, and the list note explains them.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | ≤2 crashes, none serious → weak | `test_the_one_rule_for_too_few_crashes` | caught | |
  | 2 crashes with one serious → not weak | same | caught | |
  | Report's places to watch unchanged | `test_the_report_keeps_out_the_corners_the_rule_calls_weak` | caught | |
  | Weak corner never in top 5 | `test_a_weak_corner_never_fills_a_top_five_place` | caught | |
  | Old-order map keeps its links | `test_a_map_made_before_weak_corners_went_last_keeps_its_links` | caught | |
  | Weak corner keeps its page at the same address | `test_a_weak_corner_keeps_the_page_it_had_at_the_same_address` | caught | |
  | Watched non-weak corner not in "Their pages" | `test_a_watched_corner_that_is_not_weak_is_not_among_the_weak_pages` | caught | |
  | Risky-list page of a weak corner says "too few" | `test_a_weak_corner_s_page_says_it_has_too_few_crashes` | caught | |

- Settled decisions (do not re-report):
  - The user chose to reword 2-crash corners and take them out of city-page top 5s. The report's own places-to-watch rule stays as it is.
  - Published corner pages are kept at their addresses.
  - The light-purple badge is used for weak corners even when their chance is high.
- Known limitations and out of scope:
  - Each city's crash map needs `report map` run again before its badge colours and list text show the weak marking; that and the `site/cities.yaml` pointer update are a follow-up after merge.
  - A corner is matched to its crashes by intersection id, so a map built from a different ranking than the site's could misjudge a 2-crash corner.
  - No change to the ranking model.

## Verdict, few-wording-1, round 1

- Tree: 30a1e73e2a06b65363f77a239d1b6c06bbfd6ed9
- Verified the tree excluding the handoff and reverse-checked the diff. All 527 tests in test_few_crashes, test_changed_marks, test_site and test_movement_page passed. Additional synthetic checks found the following regressions.
- FW-01 (confirmed, blocking), `site/corner_pages.py:99–106`, 133–151. A weak corner with a watching or cleared state can lose its existing page. I used the `test_few_crashes` Alder fixture first in the old order, outside the risky list, at (37.011, -122.011). Both states previously produced alder-street-first-street without a number. Both now produce no page. The original loop created pages for unnumbered rows encountered before the fifth numbered row. `_paged_before` skips those rows altogether. Preserve every row the old loop visited, counting only numbered rows toward the cutoff. Keep retained pages separate from the list of weak links where appropriate.
- FW-02 (confirmed, blocking), site/corner_pages.py:99–114. The weak branch exits before attaching a change note. With the same Alder fixture in state noted and a January 2020 lane, its page survives but loses “Changed: New lane, January 2020.” A weak watching corner retained via the risky list also loses its watching note. Apply the existing noted/watching note logic to retained weak pages alongside the new wording. Keep cleared pages unmarked.
- FW-03 (confirmed, blocking), site/build.py:1228, report/movement_map.html:479 and 1130, report/ranking.py:846. The city page and capped lists still claim they show the most extra crashes overall. In test_a_weak_corner_never_fills_a_top_five_place, Alder has the highest extra count of the three but is omitted while the page says “The 2 with the most extra crashes are listed, of 3.” The map tooltip likewise says the most extra crashes come first. Describe the order within groups and use the first N in that order for capped lists. Update the test expecting the inaccurate sentence.
- Verdict: changes required

## Handoff, round 2

- Tree: `135dd7efe21b5bd46ec4423f9c9105e2c238b877`
- Answers to round 1:
  - FW-01 fixed (`site/corner_pages.py`): `_paged_before` walks the old list as the old loop did. Every row it passes keeps its page, watched and cleared corners included, until 5 numbered rows; only numbered rows count. A kept weak corner that is watched or cleared is flagged off the list and left out of "Their pages". Test: `test_a_weak_corner_watched_or_cleared_keeps_its_page`.
  - FW-02 fixed (`site/corner_pages.py`): kept weak pages carry the noted or watching change note beside the "too few" line; cleared pages stay unmarked. Test: `test_a_kept_weak_page_keeps_its_change_note`.
  - FW-03 fixed:
    - City page (`site/build.py`): with weak corners left out it reads "Of 3, the 2 with the most extra crashes are listed, leaving out those with too few crashes to be sure."
    - Map tooltip (`movement_map.html` ~479): adds that corners with only two bike crashes, none serious or fatal, come after all the others.
    - Capped-list note (~1130): orders by extra crashes, then those with too few to be sure.
    - Printed list (`report/ranking.py`): `_few_last` replaced by `_order`, with matching wording.
    - Tests: `test_the_crash_map_does_not_say_its_list_is_in_order_of_extra_crashes`, plus two existing tests whose expected sentence changed, because the old sentence was the inaccurate claim.
  - Each new test was checked to fail with the four source files reverted to their round-1 versions.
- Verification: `make check` | staged tree | pass, 2212 tests | bsc-implementer-3 (subagent run, checked).

## Verdict, few-wording-1, round 2

- Tree: 135dd7efe21b5bd46ec4423f9c9105e2c238b877
- FW-01 and FW-02 resolved. I compared the Alder fixture before and after reordering. All three states kept the same page slug. Watching and noted retained their change notes, and cleared stayed unmarked.
- FW-03 resolved. The city page explains the exclusion, and the map and printed list describe how corners with too few crashes come last.
- Verified the tree excluding the handoff and reverse-checked the diff. All 530 tests in test_few_crashes, test_changed_marks, test_site and test_movement_page passed. No open findings.
- Verdict: accepted
