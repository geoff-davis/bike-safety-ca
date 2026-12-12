# Review: crash-map-marks

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer-2 reviews round 1
- Base commit: `a40fc94`; snapshot: `/tmp/bsc-review/crash-map-marks-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-map-marks-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634K4CnJw9Nn6Yoha6Rw`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T00:16Z`

## Handoff, round 1

- Tree: `7d28315f2dcb8ddc84e1b4fef0e04b55bd39c457`
- Tier: Standard
- Intended behavior and acceptance criteria (the owner picked "Option A" of a design proposal):
  - In the recorded-crashes view, the model's corners are drawn over the crashes as outlines with their numbers: stand-out corners as purple rings (on as the page opens), the risky intersections' top list as blue square frames (off). Badges are round purple (stand-out) and square blue (risky); they are placed at the first of eight spots round the mark that no badge already covers, with a thin leader when placed further out. At diagram zoom only the badges are drawn. The marks pane takes no pointer events. Other views draw no marks.
  - The key gains a "Marked corners" part with one checkbox per list; the filters change the crashes, never the marks.
  - The panel lists "Marked corners in view: N" after the in-view block, each with its badges, a button that centres the map on it (zoom at least 16), what marked it and how many of its crashes match the filters. A corner whose crashes all lie beyond the city line, with the city alone chosen, says so and offers "Show them" (Area to the wider choice).
  - A corner's crash pop-up, and the "No bike crash here matches the filters" pop-up, add what the model's lists say of the corner (stand-out number and text; risky rank and expected crashes), whatever the marks; the empty one also says when its crashes are beyond the city line.
  - The address keeps a choice that differs from the opening one: `marks=risk,unusual`, `marks=unusual`, `marks=risk` or `marks=none`; read at load. The printed filter line names the marks in force; the printed key hides the checkboxes and the lists not marked.
  - The owner asked for the boundary of the shown area to be clearer: the city line is 2.5 px (was 1.5) and the veil outside it 50% on built-in streets and 60% on OpenStreetMap (was 40% and 55%); with the city alone chosen the key says "City line: crashes outside the city are not shown" (not "inside it only": a city crash can be drawn just beyond the line, MR-002).
- Changed areas: `src/bike_safety_ca/report/movement_map.html` (template script and CSS); `tests/test_movement_page.py` (two new tests; one expected pop-up text and one pinned veil value updated, each with its reason in a comment). No Python producer changes: the marks use RANKED, UNUSUAL and DATA already on the page.
- Pattern inventory: every pop-up of a corner in the crash view goes through `sitePopup` or `cornerSays`; both carry `modelSays`. Every "about X" with `figure()` in new text goes through `abt` so "under 0.1" is not "about under 0.1".
- Verification: `make check` | staged tree above | 1787 passed, coverage 93.4% | slow tests deselected | bsc-implementer-3. Browser (headless Chrome via `site.build.thumbnail` and `hospital.pdf.print_url`, on a copy of the built Los Altos map with this diff applied): desktop city and neighbourhood zoom with stand-out only and with both lists; diagram zoom at Homestead / Sweet Oak; 390 px phone (marks and badges readable; key sheet unchanged); print preview (Letter: filter line names the marks, key shows both marked lists without checkboxes); shared link `?corner=37.33749,-122.06371&open=1&marks=risk,unusual` opens the corner's pop-up with the marks.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | marks default = stand-out only; none in address | test_stand_out_corners_are_marked_over_the_crashes_and_the_choice_is_kept | caught | |
  | address marks=risk read at load | test_the_address_chooses_the_marks | caught | |
  | marks=none written when cleared | same first test | caught | |
  | empty corner pop-up names its stand-out status | test_a_pop_up_from_a_list_keeps_the_focus... (expected text updated) | caught | |
  | beyond-the-line note in panel and pop-up | browser probe at Sweet Oak | not exercised by a unit test | |
  | print key hides unmarked lists | print preview | not exercised by a unit test | |

- Settled decisions (do not re-report): the owner chose stand-out on and risky off by default; marks are outlines over the crashes, not a separate view; the stronger veil and wider line are the owner's request; badge placement is simpler than the risky view's pill placement (it avoids other badges, not other frames).
- Known limitations and out of scope: with both lists on at the city view, a badge can sit over a neighbouring frame along El Camino; marked corners on the city line do not draw their beyond-the-line crashes automatically (the panel and pop-up offer them instead, so counts never change silently).

## Verdict, crash-map-marks-1, round 1

- Reviewer: bsc-reviewer-2

- **CMM-01 (confirmed), `src/bike_safety_ca/report/movement_map.html:775–781`.** At city zoom the frame and ring radius use the count from `draw()`'s filtered crash array. For a marked corner whose crashes are all hidden by the child filter, toggling that filter shrinks its model mark to the 9 px fallback, and also moves its badge. The acceptance criterion says the filters never change the marks. Base the mark geometry on a filter-independent count or size.
- **CMM-02 (confirmed), `src/bike_safety_ca/report/movement_map.html:798–800, 871–873`.** Both locations can say all of a corner's crashes are beyond the city line when it has crashes on both sides. For example, take one adult-only city crash and one child crash in the margin at the same corner, with the child filter and city area selected. The filtered count is zero and the outside count is one, so the panel and empty pop-up say “Its crashes are beyond the city line,” even though the city crash was hidden by the child filter. Check that every crash is beyond the line before using that wording, or qualify the statement to describe only crashes the wider area would add under the current filters.

The staged diff reverse-checks against the snapshot. I traced the cases through the staged JavaScript and did not rerun the tests or browser checks.

- Verdict: changes required

## Handoff, round 2

- Tree: `e7d923896dcd40372bb8940c82b1546cbb110e63`
- Snapshot: `/tmp/bsc-review/crash-map-marks-r2/`
- CMM-01 fixed: a mark's ring and frame are sized by every crash on the map at its corner (`allAt`, built once from DATA on the first drawing), never by the filtered list; `drawMarks()` takes no argument now. Test: `test_the_filters_never_resize_a_mark` (fails on the round 1 code).
- CMM-02 fixed: the panel row and the empty corner pop-up say "Its crashes are beyond the city line" only when the corner has crashes and every one is beyond the line. Test: `test_a_marked_corner_with_crashes_on_both_sides_of_the_line_is_not_said_beyond_it` (both sides: not said; all beyond: said; fails on the round 1 code).
- Verification: `make lint`, `make typecheck` pass; `pytest tests/test_movement_page.py tests/test_map_terms.py tests/test_report.py`: 356 passed | bsc-implementer-3. Full `make check` runs again before the commit.

## Verdict, crash-map-marks-1, round 2

- Reviewer: bsc-reviewer-2

**CMM-01 resolved.** The ring and frame use the unfiltered corner count, which also keeps their badge offsets independent of crash filters.

**CMM-02 resolved.** The panel and empty pop-up require a nonempty set of crashes all beyond the city line before saying so. The regression fixtures check the panel for both a mixed corner and an all-margin corner.

The diff reverse-checks against the snapshot. I checked the staged code and test assertions and relied on the implementer's reported test run.

- Verdict: accepted
