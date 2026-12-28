# Review: pedestrian-at-edge

## Current state

- Status: accepted in round 2
- Next action: implementer: commit locally on the branch. Not pushed and no pull request until Geoff's own words ask for one; no redraw of the city maps and nothing published
- Base commit: `fccb58fb9d8a5071d79f7ca3dd980db61261cd58`; snapshots deleted after the verdict
- Open findings: none (PAE-01 and PAE-02 of round 1 were resolved in round 2)
- Decisions needed from the user: whether to open a pull request for this branch

## Loop

- Loop ID and round: `pedestrian-at-edge-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-pedestrian-at-edge`. This session works over Remote Control from that pane and reads the verdict from this file.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T13:30:02Z`

## Handoff, round 1

- Tree: `bad820a6f1fa8cb86c38561346b9a8766d21f0a0` (the merge script checks the pushed commit against it)
- Tier: Standard
- Where the change comes from: it was written in a cloud session and handed over as a patch; this implementer read it, applied it unchanged to `fccb58f`, ran the checks and the browser looks below, and added the rebuilt demo page.
- Intended behavior and acceptance criteria. On the bike crash map, a pedestrian whom the police report puts off the road (SWITRS `PED_ACTION` F, "not in the road" in `walking.ACTION`) was drawn going along a traffic lane, nearer the middle of the street than the cyclist. Now:
  1. `report/crashes.py` `off_road(crashes)`: true for each crash whose `PED_ACTION` is F; `None` for a table built before the column was kept, and the map then draws as before.
  2. `report/__main__.py`: the bike map only (not the walking map) puts it on the map's crashes as the column `walker_off_road` (`crashes.OFF_ROAD`). `california.map_tables` keeps the crash table's rows and order, which the assignment relies on.
  3. `report/movement.py`: `crash_rows` hands the crash's value to `party_entry`, which sets `e: true` on a pedestrian's entry and on no other entry.
  4. `report/diagram.py` and the page (`movement_map.html`), in step and tested against each other: `lane` puts an off-road pedestrian half a metre outside the street's edge (`OFF_ROAD` / `OFFROAD`). Side (`beside`; `offset` on the page): a report never says which side, so a pedestrian walking along the cyclist's street (within 30 degrees either way) is put on the cyclist's side whichever way they walked; one walking across it keeps their own right; with no cyclist who has a direction, their own right.
  5. Drawing only (the page): beside the cyclist, the pedestrian is kept `2*GAP + BESIDE` pixels outside the cyclist's arrow at every zoom, on the side the cyclist is drawn.
  6. Consequence: an off-road pedestrian walking toward the cyclist no longer makes the crash fit only with the cyclist against traffic, so it is no longer counted under "the directions suggest the cyclist" (wrong side).
  7. Grouping (`alike`'s `say`): off the road and in the road are different drawings.
  8. Pop-up: the pedestrian's row ends ", not in the road", and a note says the pedestrian is drawn at the street's edge on the cyclist's side because the report does not say which side.
  9. `site/methods/crashes.md` says both things; `words/fi.json` has the note in Finnish (written by the model, not checked by a speaker; no Finnish map sets the mark today). `docs/demo/crash_movement_map.html` is rebuilt as `docs/demo/README.md` asks: its differences are the template's changed lines only (18 added, 7 removed).
- Changed areas and affected producers and consumers: producer `report map` (bike map only) -> `movement.crash_rows` -> the page's `DATA` rows (`p[].e`, `fit`). Consumers of `fit`: `movement.wrong_side`, the page's `side`, the wrong-side filter and the "Diagram check" list. Consumers of `p[]`: the page's layout, `alike`, pop-ups; `site/corner_drawings.py` reads the page's groups. The walking map, other places' maps (they never set the mark) and tables without `PED_ACTION` are meant to be unchanged.
- Pattern inventory (class-level fixes): the lane rule lives twice, in `diagram.py` and in the page; both were changed and the parity tests (18 new cases, also run keeping left) compare them. `lane` never returns 0 (`max(1.5, ...)`), so `Math.sign(drawn)` in the page's drawing rule cannot be 0.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` (lint, mypy, `pytest -q -n 4 --cov`) | the patch on `fccb58f`, before the demo page was rebuilt | pass: 3,199 passed, coverage 93.29% | 1 skipped, slow tests deselected | bsc-implementer |

  The demo page is under `docs/` and no test reads it. New tests, all on made-up data: `tests/test_movement_diagram.py` (lane, fit, drawn positions at four zooms and two widths, a cyclist coded on the wrong side, crossing, page-against-Python parity), `tests/test_corner_groups.py` (grouping), `tests/test_movement_page.py` (record to pop-up words, no wrong side suggested), `tests/test_report.py` (`off_road`, `party_entry`), `tests/test_commands.py` (`report map` end to end). No expected value of an existing test was changed.

- Seen in a browser (headless Chrome; trial maps of two real cities built with this code into a scratch folder, each pointed at a copy of its ranking folder; not in the snapshot):
  - Closest zoom, 1400 px and 390 px: at the corner this was asked about (a cyclist and a pedestrian going the same way, pedestrian not in the road) the pedestrian's arrow is now just outside the cyclist's; with the mark taken off the same page it is inside, nearer the middle of the street. The other crash at that corner is unchanged.
  - 390 px from a shared link to that crash (`?crash=`): the map opens at the crash with its pop-up open; the pedestrian's row ends ", not in the road" and wraps onto two lines. The pop-up's right edge runs a few pixels past the screen's edge with and without the mark, and on the live map built before this change, so that is not from this change.
  - 1400 px from the same link: the new note is the pop-up's last line; the list beside the map words the crash as before.
  - Print preview from the same link: three pages, page 1 whole, the new drawing prints.
  - A crash in the larger city with the pedestrian walking toward the cyclist: before, the cyclist was dotted (against traffic) and the pedestrian drawn about 8 m from the street; now the cyclist is solid and the pedestrian is beside them at the street's edge.
  - No page errors.
- Counts on those trial maps (the page's own `fit`, and the same rule with the mark taken off; recomputed `fit` equals the page's for every crash): larger city, 5,728 crashes, 279 with a pedestrian, 52 with the pedestrian not in the road: 35 fit before and after, 10 go from "against" to "fits", 1 from "nomeet" to "fits", 5 stay "nomeet", 1 has no directions; "suggested" wrong side 524 -> 514, coded 288 and unclear 46 unchanged. Smaller city: 206 crashes, 3 with a pedestrian, 1 not in the road, fits before and after.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Table without `PED_ACTION` | `test_the_record_s_not_in_the_road_is_read_for_each_crash` | caught | `off_road` is `None`, no column added |
  | Mark on a party that is not a pedestrian | `test_only_a_pedestrian_is_marked_off_the_road` | caught | |
  | Pedestrian walking toward the cyclist | `test_a_pedestrian_off_the_road_does_not_put_the_cyclist_against_traffic` | caught | both directions |
  | Cyclist coded on the wrong side | `test_a_pedestrian_off_the_road_is_drawn_beside_a_cyclist_coded_on_the_wrong_side` | caught | |
  | Pedestrian crossing the cyclist's street | `test_a_pedestrian_off_the_road_crossing_the_cyclist_s_street_keeps_their_own_side` | caught | |
  | Keeping left | the parity cases | caught | |
  | Walking map | `report map --walking` sets no mark (the `elif`) | not exercised by a new test | the branch is the existing walking one |
  | No cyclist with a direction | `offset` returns the pedestrian's own right | not exercised by a new test | `fit` returns `None` before any offset then |

- Settled decisions (do not re-report): the side rule (the cyclist's side when walking along the cyclist's street) and the half metre are the requester's choices; the Finnish wording is not speaker-checked and is listed for checking; the demo pictures are not rebuilt because the demo city has no pedestrians (the corner picture comes out pixel-identical).
- Known limitations and out of scope: an off-road pedestrian standing still on the cross street still reads "do not meet"; a pedestrian in the road walking toward the cyclist still sorts as an oncoming vehicle would; "the street's edge" is by the street's mapped width, and the gray street line of the built-in background is drawn at another width; real cities' maps show the change only after a redraw, which is not part of this change.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| PAE-01 | medium | yes | `movement_map.html`, `planRight` routes | fixed in round 2 | an off-road pedestrian on the other leg of a bent street ran into the cyclist's arrow; drawn parallel to the cyclist; `test_a_pedestrian_off_the_road_stays_clear_of_the_cyclist_where_the_street_bends` |
| PAE-02 | medium | yes | `movement_map.html`, pop-up note | fixed in round 2 | the note said the cyclist's side for a pedestrian crossing the cyclist's street; second wording; `test_a_pedestrian_not_in_the_road_who_crosses_is_not_said_to_be_on_the_cyclist_s_side` |

## Verdict, pedestrian-at-edge-1, round 1

- Tree: bad820a6f1fa8cb86c38561346b9a8766d21f0a0
- PAE-01 (confirmed, blocking) — `src/bike_safety_ca/report/movement_map.html:486` (`lift`). A cyclist heading north and an off-road pedestrian heading south can snap to 0° and 160° on a bend. Both go straight, with legs at 0°, 160°, 90° and 270° of half-width 10 m. They qualify as along the same street and both implementations return `fits`. At 4 px/m, `_drawn` puts the tips at (38, −32) and (38.33, −32.12), less than 0.4 px apart. At 8 px/m the pedestrian tip is even inside the cyclist's x position. The extra offset is measured perpendicular to each party's own bearing, so it does not preserve the intended clearance at the drawn tips. Check the final paths in the cyclist's frame for skewed along-street headings and test both 160° and 200° across zooms. Keep the change confined to drawing.
- PAE-02 (confirmed, blocking) — `src/bike_safety_ca/report/movement_map.html:626` (`popup`). With a northbound cyclist and a pedestrian marked F walking east or west, the popup always says “they are drawn on the cyclist's side.” The drawing correctly uses the pedestrian's own right on the cross street, south for eastbound and north for westbound. Limit the cyclist-side explanation to along-street bearings and use accurate wording for crossing pedestrians. Keep the party row's “not in the road” in both cases. Add E/W cases to the N/S popup test.
- Verification: Reverse diff check passed. All 277 movement diagram tests and the 50-test focused selection across five files passed, with overlap. Reproduced both issues separately with synthetic inputs using the page script. No real maps inspected.
- Verdict: changes required

## Handoff, round 2

- Tree: `d859ff7ec45961d30e7e4dd43cd0d3732b6e5fa8` (the staged files other than this file are the snapshot's)
- PAE-01, confirmed and fixed, drawing only. Reproduced in the page script with a made-up crash: cyclist heading 0, off-road pedestrian heading 160, 200, 20 or 340 (and 150, 210, 30, 330), legs of half width 10: the least distance between the two drawn paths was 0 to 3.4 px at 1, 2, 4 and 8 px a metre. Fix in `planRight`'s `routes` (`movement_map.html`): when drawing (`drawn!==null`), a pedestrian off the road along the cyclist's street (`alongBike`, the same 30 degrees as `offset` and `lift`) has their path made at the cyclist's heading or its reverse, so the two arrows are parallel and `lift`'s clearance holds: 9 px at 1, 2 and 4 px a metre and 12 px at 8, for all eight headings. Sorting (`drawn===null`) is untouched, so `fit` and the parity with `diagram.py` are as in round 1. New test `test_a_pedestrian_off_the_road_stays_clear_of_the_cyclist_where_the_street_bends` (16 cases: 160, 200, 20, 340 at four zooms).
- PAE-02, confirmed and fixed. The note "so they are drawn on the cyclist's side" is now shown only when a pedestrian off the road walks along the cyclist's street (`offRoad(r,true)`); for one walking across it the note ends "so they are drawn on the side that traffic going their way keeps to." (`offRoad(r,false)`; worded without left or right because the page also draws places that keep left). The party's row says ", not in the road" in both cases. `words/fi.json` has the second note too (the model's Finnish, not speaker-checked, as the first). New test `test_a_pedestrian_not_in_the_road_who_crosses_is_not_said_to_be_on_the_cyclist_s_side` (east and west); the north and south test now also checks the crossing wording is absent.
- Not changed: a crash whose movements do not meet has `r.plan` null, so neither note is shown for it (as in round 1).
- `docs/demo/crash_movement_map.html` rebuilt again from the template (24 lines added, 8 removed against `fccb58f`).
- Verification, on the staged tree above, run by bsc-implementer: `make lint` pass; `make typecheck` pass (228 source files); `pytest -n 4` on `tests/test_movement_diagram.py tests/test_movement_page.py tests/test_corner_groups.py tests/test_corner_marks.py tests/test_corner_drawings.py tests/test_corner_parts.py tests/test_report.py tests/test_commands.py tests/test_other_place.py`: 870 passed. The full `make check` runs again before the commit.
- Seen in a browser after the fix: the smaller city's trial map rebuilt; the corner at the closest zoom and the 390 px shared-link view are pixel-identical to the round 1 pictures (the two there walk the same heading, so the fix does not touch them).

## Verdict, pedestrian-at-edge-1, round 2

- Tree: d859ff7ec45961d30e7e4dd43cd0d3732b6e5fa8
- PAE-01 resolved. The drawing keeps the pedestrian parallel to the cyclist on bends while the fit calculation retains the reported bearings. I checked 448 synthetic straight-movement combinations across seven cyclist bearings, eight relative headings, four scales and both cyclist sides. The minimum outward separation between arrow tips was 9 px.
- PAE-02 resolved. The east and west crossing cases now give the traffic-side explanation. The north and south cases retain the cyclist-side explanation. Both keep the off-road wording in the party row.
- Verification: The staged diff passed the reverse check and all 324 selected tests passed. I used synthetic inputs and did not rebuild real maps or independently verify the Finnish translation.
- Findings: None open.
- Verdict: accepted
