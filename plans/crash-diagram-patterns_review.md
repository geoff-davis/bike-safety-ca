# Review: crash-diagram-patterns

## Current state

- Status: accepted in round 2
- Next action: implementer: commit, push and open the pull request. Geoff asked for an open pull request only, so it is not merged, the maps are not redrawn and nothing is published until he says
- Base commit: `6478c5aac1c4bab5f20bd9b01a6afbb7d302c1fa`; snapshots deleted after the verdict
- Open findings: none (CDP-01, CDP-02 and CDP-03 of round 1 were resolved in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-diagram-patterns-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-crash-diagram-patterns`. This session works over Remote Control from that pane and reads the verdict from this file, so the verdict here is what counts.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T08:40:00Z`

## Handoff, round 1

- Tree: `53181b251844d1f162fa4c905ec0213f68c3888b` (the merge script checks the pushed commit against it)
- Tier: Standard
- Intended behavior and acceptance criteria. The crash map (`src/bike_safety_ca/report/movement_map.html`) drew every crash at an intersection at diagram zoom and pushed overlapping drawings apart on a spiral; a busy intersection was unreadable. Geoff asked for this change ("Build the new crash diagrams as a pull request") and chose the design, which is not under review:
  1. Crashes at an intersection whose reports give the same directions, movements, kinds of road user and sides (`alike`) are one drawing, with their count on the dot in the color of the worst injury and heavier arrows (`heavy`, `badge`). Its pop-up (`likePopup`) lists each crash; choosing one opens that crash's own pop-up (`data-one`).
  2. An intersection with more than `FOLD` (6) different drawings, some of which repeat, draws only those that repeat (`FOLDED`, 5 at most). The rest, with the crashes that cannot be drawn (no direction for the cyclist, movements that do not meet), are one dashed box at the middle, "+N" (`morePopup`), which lists them and can show the folded ones faintly (`data-faint`, `faintAt`).
  3. Room by zoom (`ROOM`, `roomAt`, `opensAt`, `openZoom`): an intersection stays the numbered circle of the neighborhood view until its drawings fit: 3 at zoom 17, 6 at 18, 14 at 19, any number at the map's closest zoom. Its pop-up's link, "See this intersection's crashes" and a shared link to a crash go to the zoom at which it opens.
  4. Drawings that would lie on one another are set side by side (`sideBySide`); the spiral is gone. Arrows at an intersection are 38 px below zoom 19.
  5. Maps with no directions (walking; places like Oulu): an intersection with two or more crashes is one numbered circle at diagram zoom with, beside it, up to three kinds of crash that happened there more than once, each with its count, and "+N more" (`repeats`, `seat`, `briefly`). Geoff chose this on a card ("Count plus what repeats, in words").
  6. Corner pages take the same grouped drawings from the map (`site/corner_drawings.py`, `site/corner_parts.py`); a map drawn before this change still works (`g`).
  7. Key and docs say what the new marks are.
- Changed areas and affected producers and consumers: the map page's script (layout, draw, the model views' diagram layer `ovDiagrams`, pop-ups, the key, shared links); `words/fi.json` and `words/short.json`; `site/corner_drawings.py` (reads `GROUPS` and `cornerMarks` from a built map) and `site/corner_parts.py` (the corner page's figure and caption); docs (README, `docs/guide.md`, `site/how-to.md`, `site/methods/crashes.md`); the rebuilt demo map `docs/demo/crash_movement_map.html` and two retaken pictures (`docs/images/demo_collision_diagram.png`, `site/images/how-to/diagrams.png`).
- Pattern inventory (class-level fixes): one found in the browser before this round. The arrows of an intersection are one 1 x 1 `<svg>` in a 0 x 0 marker; left inline it sat on the text baseline and Chrome drew every arrow 12.4 px below its dot (measured: the marker at y 385, its svg at 397.4). It is now `display:block` (measured 0), with `test_the_arrows_are_drawn_from_the_middle_of_the_intersection`. Every other `.cr` picture is at least 20 px high and measured 0 to 0.4 px off; none is changed. The corner pages were not affected (they place the pieces in one SVG).
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` (lint, mypy, `pytest -q -n 4 --cov`) | the staged tree above | pass: 3,131 passed | 1 skipped, slow tests deselected | bsc-implementer |

  New tests: `tests/test_corner_groups.py` (21, the grouping functions in node), `tests/test_corner_marks.py` (15, the page in the stand-in browser), one each in `tests/test_corner_drawings.py` and `tests/test_corner_parts.py`.

  Expected values changed, each with its reason in a comment: `tests/test_movement_page.py` in 4 places (crashes alike are now one mark, so a count of marks became the crashes of each mark; seven crashes are [1, 1, 2, 3] per mark at zoom 17; the shared-crash fixture makes its two crashes different drawings, since two alike are now one mark and would not move apart); `tests/test_cross_words.py` (`atCorner(inWords(` is used 3 times, not 2: the third is the pop-up of several crashes drawn as one, a line about one intersection).

- Seen in a browser (headless Chrome 1400 px and 390 px), on the demo city built with `--offline` and on trial biking and walking maps of one large real city built into a scratch folder (not in the snapshot):
  - Computer width: the demo corner of the README draws one drawing with "5" and one left-turn crash, arrows meeting their dots after the fix above. The real city's busiest intersection (43 crashes) is a numbered circle at zoom 17 and draws "11", "10", "2" and a "+20" box at 18 and 19. No page errors in any look.
  - Phone width, 390 px: the demo corner at zoom 19; the real city's biking map at zoom 18 (counts, boxes and a dashed watching ring beside a "+5" box read apart); its walking map at zoom 18 (circles with "2 Right turn, in crosswalk", "+1 more" beside them). Lines written left of a circle near the window's edge are cut by the edge or lie under the zoom buttons, since they are placed over the whole map and not the window.
  - Print (the page printed to PDF): the marks and the words print; the printed key has the new sentences; "The map shows 6 of these 388 crashes" (demo) still counts every crash. The printed map is at a lower zoom than the screen, so the busiest intersection prints as its numbered circle while its neighbors print their drawings.
  - Opened from a shared link to a crash (`?crash=<key>`): demo, a crash drawn with four others opens its own pop-up at their "5" mark at zoom 18 (390 px picture). Real city (read back from the page in a 500 px window, the narrowest Chrome's text mode gives, plus one 390 px picture): a crash drawn with ten others opens at their mark at zoom 18; a crash left out for room opens at the "+20" box; a crash at an intersection of 13 different drawings opens at zoom 19 on its own drawing. In that last case the pop-up's left edge is off a 390 px screen by about 20 px; today's published map does the same for the same link (a marker's own pop-up, before this change), so it is not from this change.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Crashes alike are one mark | `test_crashes_alike_are_one_mark_with_their_count` | caught | |
  | More than 6 drawings, some repeated: fold | `test_a_busy_intersection_counts_what_it_does_not_draw`, `test_corner_groups.py` | caught | |
  | Cannot be drawn: in the box | `test_crashes_that_cannot_be_drawn_are_one_count_in_the_middle` | caught | |
  | No room at this zoom: numbered circle | `test_an_intersection_waits_as_a_numbered_circle_until_there_is_room` | caught | |
  | Shared link opens where drawn | `test_a_link_to_a_crash_opens_where_its_intersection_is_drawn`, `..._opens_at_their_mark` | caught | also seen in Chrome |
  | No directions: words beside the circle | `test_a_map_with_no_directions_writes_what_repeats_beside_the_circle` | caught | |
  | Arrows placed from the middle | `test_the_arrows_are_drawn_from_the_middle_of_the_intersection` | caught | the stand-in browser has no layout; measured in Chrome |
  | A map drawn before the groups (`g`) on a corner page | `tests/test_corner_parts.py`, `tests/test_corner_drawings.py` | caught | |
  | The model views' diagram layer (`ovDiagrams`) | existing tests in `tests/test_movement_page.py` | survived | not looked at in Chrome this round |

- Settled decisions (do not re-report): the design in 1 to 5 above is Geoff's. The limits (fold above 6, keep 5, room 3 / 6 / 14) are judgments about what can be read, not tested rules, and the methods page says so. The count of crashes not drawn is a dashed box, not the dashed circle of the mock-ups, because a dashed circle is also the ring round a changed corner still being watched. A shared link to a crash left out for room opens at the "+N" box, and its drawing shows only after "Show them faintly". The words beside a circle may overlap a stand-out or watching ring. How a crash's street is chosen (`movement.py` `snap()`) is not touched: Geoff wants more investigation first.
- Known limitations and out of scope: two Finnish strings in `words/fi.json` are unreviewed by a Finnish speaker (the key sentence of a map with no directions, and "+{1} more"). The city maps are not redrawn and nothing is published by this change. `site/images/how-to/corner.png` and `crash-map.png` come out different from the committed ones on unchanged main too, so they are not retaken here.

## Verdict, crash-diagram-patterns-1, round 1

- Tree: 53181b251844d1f162fa4c905ec0213f68c3888b
- CDP-01 (confirmed, blocking) — `src/bike_safety_ca/report/movement_map.html:1327–1335,1573`. In Risky intersections with recorded crashes enabled, zoom 18, use the busy fixture with one pair and six singletons. Click “Show them faintly” in the +6 popup. Layout creates six faint groups, but the overlay still has the same three markers and the popup still says “Show them faintly”. The overlay reuses the intersection's cached markers at the same zoom. Refresh the affected intersections and popup on show, hide and switching corners. Test through the model view.
- CDP-02 (confirmed, blocking) — `src/bike_safety_ca/site/corner_parts.py:485` and `src/bike_safety_ca/report/movement_map.html:2218`. Seven distinct drawings with two crashes each produce five pairs and a +4 box. All four omitted crashes belong to repeated drawings. The caption says each was of a kind that did not repeat, and the key makes the same claim. Describe the limit of five and omissions for space without inferring uniqueness. A box can also contain both folded and undrawable crashes.
- CDP-03 (confirmed, blocking) — `src/bike_safety_ca/report/movement_map.html:688`. With one drawable crash and one whose movements do not meet, the groups are d1 and m1. The unconditional single-crash branch renders the latter as an ordinary dot, bypassing the dashed count and its explanation required by criterion 2. Handle a one-crash box separately from a one-crash drawing and check that its list and shared link still reach the crash.
- Verification: All 449 tests across the six affected test files passed after rerunning the Chrome tests outside the sandbox. Reproduced all three cases with synthetic inputs in the Node stand-in browser. The text diff reverse check and both PNG blob hashes matched. I did not inspect real maps.
- Verdict: changes required

## Handoff, round 2

- Tree: `2e50e847adcd41144b57613eeff968a1361161e8`
- Snapshot: `/tmp/bsc-review/crash-diagram-patterns-r2/` (`staged.diff` against the base commit, `tree/`, and `since-r1.diff`: what changed since the round 1 tree, without the rebuilt demo map)
- Each finding was tested first: the three new tests below fail against the round 1 page and pass now.
- CDP-01, fixed. `ovDiagrams` keeps, beside the zoom its marks were made at (`ovZ`), the intersection whose folded drawings they were made showing (`ovF`), and makes the marks again when either differs: on show, on hide and when another intersection's are asked for. The open pop-up goes to the new count by the path a zoom already used, so it then says "Hide them again". Test, through the model view: `test_a_models_view_shows_and_hides_the_folded_drawings` (show, a redraw with nothing changed, hide, and another intersection asked for).
- CDP-02, fixed in the words; the rule is unchanged. The pop-up says "At a busy intersection only the diagrams that repeat most are drawn, 5 at most." The key says "dashed box: crashes not drawn. A + means some were left out for room: an intersection with more than 6 different diagrams shows only those that repeat most, 5 at most. The others have no direction recorded for the cyclist, or movements that do not meet", which also covers a box holding both. The corner page's caption says "N more are left out to keep the drawing readable, as a busy intersection shows only the drawings that repeat most: the crash map lists them." The same claim is gone from `site/how-to.md`, `site/methods/crashes.md`, `docs/guide.md` and two comments. Test: `test_drawings_left_out_for_room_can_repeat_too` (seven drawings of two crashes: `d2 d2 d2 d2 d2 m4`, the box "+4", shown faintly as `f2 f2`, and no "did not repeat" anywhere in the page).
- CDP-03, fixed. Only a one-crash drawing takes the single-dot branch; a box of one crash is the dashed box with "1" (or "+1"), titled "1 crash not drawn", and its pop-up says "1 crash here is not drawn" with the reason and the list. `cornerGroups` gives the box its room whatever its count, and `cornerDot` counts a crash in a box as sharing a mark, so a shared link to it opens its own pop-up at the box. That pop-up's caveat now says "the crash is in the count at the middle of the intersection" in place of "the dot is at the middle". Test: `test_one_crash_that_cannot_be_drawn_is_a_count_too` (the mark, the list, the chosen crash and a shared link).
- Also changed: `docs/demo/crash_movement_map.html` rebuilt from the fixed page by the same two commands; the two pictures are as in round 1 (the demo corner has no box, and the compact key is unchanged).
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make lint` | the round 2 tree | pass | none | bsc-implementer |
  | `make typecheck` | the round 2 tree | pass: no issues in 228 source files | none | bsc-implementer |
  | `pytest -q tests/test_corner_marks.py tests/test_corner_groups.py tests/test_corner_parts.py tests/test_corner_drawings.py tests/test_movement_page.py tests/test_cross_words.py` | the round 2 tree | pass: 452 passed | none | bsc-implementer |
  | the three new tests against the round 1 page | round 1 page, round 2 tests | 3 failed, as expected | none | bsc-implementer |

- Expected values changed since round 1, with the reason: the pinned wording of the pop-up and the key in `tests/test_corner_marks.py` and of the caption in `tests/test_corner_parts.py` (CDP-02: the old sentences said the crashes left out were the only ones of their kind).
- Not looked at in a browser this round: the changes are in what is drawn when (tested in the stand-in browser) and in words; the dashed box itself is drawn by the code seen in Chrome in round 1.

## Verdict, crash-diagram-patterns-1, round 2

- Tree: 2e50e847adcd41144b57613eeff968a1361161e8
- CDP-01 resolved. In the model view I verified showing, switching between two busy intersections and hiding the faint drawings. The overlay and popup updated together.
- CDP-02 resolved. Seven pairs still produce five drawings and a +4 box. The key and corner caption now explain the space limit without calling the omitted pairs unique.
- CDP-03 resolved. A single undrawable crash gets a dashed count of one. Both the list and shared link open its details.
- Verification: All 452 focused tests passed, including four headless Chrome tests. Both text diffs passed reverse checks and the PNG hashes matched. I used synthetic inputs and did not inspect real maps.
- Findings: None open.
- Verdict: accepted
