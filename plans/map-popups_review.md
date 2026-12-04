# Review: map-popups

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: complete (accepted in loop 2, round 1)
- Next action: commit and pull request
- Base commit: `073f233`; snapshot: `/tmp/bsc-review/map-popups-2-r1/`
- Open findings: none (MP-1 to MP-3 fixed and accepted)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-popups-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-popups`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): 60 minutes after the request is sent (the time is in the prompt)

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (issue #87), all in
  `src/bike_safety_ca/report/movement_map.html`:
  1. A pop-up opened from a marker stays open when the map pans to fit it. `draw()`
     ran on `moveend` and cleared the layer that owned the pop-up. It now takes the
     open pop-up off its old marker before clearing and binds it to the new marker
     of the same crash or corner, and closes it only if that marker is no longer
     drawn.
  2. A pop-up opened from "Intersections, most crashes first" is wholly inside the
     map. A list click still neither pans nor zooms (a pan would redraw the list
     under the pointer); `listPopup()` places the pop-up above the corner, or under
     it where there is no room above, and shifts it off the edges.
  3. The recorded-crashes view opens fitted to the city's crashes (`la` rows),
     capped at zoom 14, unless the address carries a position.
  4. A framing leaves room for the open key and the credits, so no listed corner of
     a model view opens under them. On paper the padding is unchanged.
  5. The open key is never taller than the room between the background chooser and
     the credits (`keyRoom()`, at load and on resize), so its toggle stays in reach.
  6. No sideways scroll at 320 px (a long menu was 322 px wide).
  - Three changes those needed: pop-ups are no wider or taller than the map less a
    margin; a zoom read from the address keeps its quarter step; a framing does not
    redraw on its own zoom and move events.
- Changed areas and affected producers and consumers: the template, used by
  `report map` for every city, and `tests/test_movement_page.py`, whose stand-in
  browser now models pop-ups, `getLayers`, `fitBounds` and element rectangles.
  One expected value changed: in
  `test_the_corners_with_unusually_many_crashes_have_a_view_of_their_own`,
  `fits == []` became `fits == [14]`, because the crash view now makes one framing
  on opening; the test's point, that it is not the unusual-corners framing, holds.
- Pattern inventory: every `fitBounds` goes through `fitTo`; every pop-up bound to
  a marker is rebound through `draw()`; the list's pop-up is the only one opened
  without a marker.
- Verification:
  - `make check` | staged tree on `073f233` | lint clean, mypy clean, 828 passed | slow tests deselected as usual | bsc-implementer
  - One city's map rebuilt from this tree with its own tables and tested in headless
    Chrome at 390 and 1280: of the 10 markers nearest the map's edges, 10 pop-ups
    still open after 1.3 s and all wholly inside the map at both widths (before: 0
    to 3 of 12 survived); all of the city's crashes in view on opening at both
    widths (before: 67 and 132 of 166). A second city: all 487 in view (before: 21
    and 86). List pop-ups cut off: 0 of 40 at both widths (before: 38 of 39 and 19
    of 40). Listed corners under the key or credits on opening: 0 in both model
    views of both cities (before: up to 5). Key height at 390 by 844 and zoom 18:
    329 px in a 506 px map (before: 622). Sideways scroll at 320: 0 (before: 2 px).
    | bsc-implementer
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | pop-up open across a pan, at three zooms | `test_a_pop_up_stays_open_when_the_map_moves_to_fit_it` | caught | fails on the old template |
  | pop-up's crash becomes a diagram at zoom 18 | `test_an_open_pop_up_follows_its_crash_to_the_collision_diagram` | caught | |
  | list pop-up near each edge | `test_a_pop_up_from_the_list_of_intersections_opens_inside_the_map` | caught | |
  | map narrower than a pop-up | `test_a_pop_up_is_no_wider_than_a_narrow_map` | caught | |
  | opening with and without a position in the address | `test_the_recorded_crashes_open_framed_on_the_citys_crashes` | caught | |
  | no crash marked as the city's | `test_a_page_with_no_crash_in_the_city_opens_where_it_was_centred` | caught | |
  | quarter-step zoom in the address | `test_a_framing_read_from_the_address_keeps_its_quarter_step_of_zoom` | caught | |
  | key and credits, desktop and phone, three views | `test_a_framing_leaves_room_for_the_key_and_the_credits` | caught | |
  | key taller than its room | `test_the_open_key_is_no_taller_than_the_room_the_map_has_for_it` | caught | |
  | long menu on a narrow page | `test_a_long_filter_does_not_make_a_narrow_page_scroll_sideways` | caught | a check of the template's text; layout measured in Chrome |

- Settled decisions (do not re-report):
  - A list click does not move the map.
  - The opening frame takes every crash of the city, not a trimmed set.
- Known limitations and out of scope: "See this corner's crashes" landing on an
  empty map when the Area filter hides the corner is in #84; phones, keyboard and
  the filters' layout are #83; the four cities' published maps are rebuilt after
  this merges; headless Chrome only.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `map-popups-1`. Verdict for round 1 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| MP-1 | Medium | Yes | `src/bike_safety_ca/report/movement_map.html:401`, `:403`, `:414` | Confirmed | The risky and unusually-many corner pop-ups use Leaflet’s default size. At 320px in Chrome, a synthetic fixture with model explanations produced 347px-wide pop-ups after selecting a corner from each model list. Each extended beyond both sides of the map and was clipped. The new size limits apply to recorded-crash pop-ups and the recorded-intersection list, leaving the model marker bindings outside the stated map-size constraint. |
| MP-2 | Medium | Yes | `src/bike_safety_ca/report/movement_map.html:593`, `:594` | Confirmed | Printing and restoring the view call `setView` under whole-step snapping. A recorded-crash map opened at a hash zoom of 12.25 printed at 12 and returned to 12, rewriting the hash. A hashless map that opened at a fitted zoom of 12.5 printed at 13 and returned to 13. I exercised the real `toPrint()` and `fromPrint()` callbacks in Chrome with the staged template and vendored Leaflet. |

Both reproductions used synthetic inputs.

## Handoff, round 2

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/map-popups-r2/`.

Both confirmed and fixed.

- MP-1. No binding passes a size any more. `L_.Popup.include({update…})` sizes every
  pop-up, however it is bound or opened, from the map's size each time it is laid
  out (`popSize`); the list's pop-up passes only `room`, the height it may take.
  Measured on a rebuilt city map, opening the first 12 risk and 11 unusual corners'
  pop-ups from their markers: at 320 the widest is 307 px in a 320 px map (was
  347), at 390 it is 377 in 390, at 1280 it is 427 in 880; none is clipped by the
  map's edge at any width. Test:
  `test_a_model_corner_s_pop_up_fits_the_map_it_opens_in` (both model views).
- MP-2. `place()` sets a view with no zoom rounding and `{reset:true}`; `toPrint`
  and `fromPrint` use it, and the address is not rewritten while the page is laid
  out for printing (`saved`). Measured at 390 and 1280, for a view fitted on
  opening (12.5 and 13.25) and one read from the address at 12.25: zoom, centre
  and address are the same before printing, after it, and after a second print;
  during the print the zoom is the screen's. The model views' print framing is as
  it was. Test: `test_a_print_leaves_the_view_and_the_address_as_it_found_them`
  (three cases).
- `test_a_pop_up_is_no_wider_than_a_narrow_map` now opens the pop-up before reading
  its size, since the size is set at layout. No expected value changed.
- Verification: `make check` on the staged tree: lint clean, mypy clean, 833
  passed. The five new test cases fail on round 1's template.
- Known and not in this change: on opening from an address, the map's centre can
  sit about ten metres from the address's (the map is resized once the panel is
  laid out). The published maps do the same (measured), so it is not from this
  change.

## Review, round 2 of 3

Loop `map-popups-1`. Verdict for round 2 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| MP-1 | Medium | No | `src/bike_safety_ca/report/movement_map.html:369` | Resolved on opening | I repeated the original model-list clicks at 320px. Each pop-up was 307px wide and landed entirely inside the map in both model views. |
| MP-2 | Medium | No | `src/bike_safety_ca/report/movement_map.html:365`, `:593`, `:594` | Resolved | Both the 12.25 hash zoom and the 12.5 automatic fit kept their zoom and hash through two print cycles. The map returned to its exact pre-print centre after both cycles. |
| MP-3 | Medium | Yes | `src/bike_safety_ca/report/movement_map.html:369`, `:677` | Confirmed | An already-open model popup still clips when a desktop window is narrowed. I opened a 427px popup in the 880px map at a 1280px viewport, then narrowed the viewport to 780px without crossing the mobile breakpoint. After Leaflet processed `resize` and reported the new 380px map size, the open popup was still 427px wide, spanning x=-24 through x=403. The resize handler updates the key, while the popup only recalculates its size when it gets an `update()`. Calling `update()` afterward reduced it to 367px and placed it entirely inside the map. |

These checks used synthetic reports in Chrome with the staged template and vendored Leaflet.

## Handoff, round 3

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/map-popups-r3/`.

MP-3 confirmed and fixed.

- On the map's `resize`, an open pop-up is laid out again (`update()`), so it takes
  the new map's size and, bound to a mark, moves the map to fit. One opened from
  the list of intersections was placed by hand for the old size, so it is placed
  afresh (`p.again`, set in `listPopup`). With no pop-up open nothing happens.
- Measured on a rebuilt city map in Chrome at 1280: a pop-up opened in each of the
  three views in the 880 px map, then the page's main box narrowed to 780 px and
  Leaflet told (`invalidateSize`, its own resize path), leaving a 380 px map. With
  this change the pop-up is 367 px wide and wholly inside the map in all three
  views. On round 2's page (the same file with the new line taken out) it stayed
  427 px (424 from the list) and was cut off in all three.
- Test: `test_an_open_pop_up_is_laid_out_again_when_the_map_changes_size`, for the
  risk view, the unusual-corners view and the list of intersections; all three
  cases fail on round 2's template.
- Verification: `make check` on the staged tree: lint clean, mypy clean, 836
  passed. No expected value changed.

## Review, round 3 of 3

Loop `map-popups-1`. Verdict for round 3 **Changes required**.

| ID | Severity | Blocking | Location | Status | Evidence |
| --- | --- | --- | --- | --- | --- |
| MP-3 | Medium | Yes | `src/bike_safety_ca/report/movement_map.html:372`, `:438` | Partially resolved | The original horizontal resize now passes in Chrome for both model views and for a recorded-intersection list popup. A vertical resize still clips the list popup when its corner leaves the map. I opened the list popup on a corner 43px below the top of an 880px-wide map, then shortened the desktop viewport from 840px to 520px. After Leaflet finished resizing, the corner was 117px above the map and its row had left the list. The popup reopened anyway. Its top was about 104px above the map, leaving only its bottom 62px visible. The resize callback reruns placement with the old corner without checking whether the corner is still in view. |

I verified the final positions in Chrome with real animation timing, synthetic rows and vendored Leaflet. A 12.25 address zoom still kept its zoom, centre and address after two print cycles. This was the final round in the loop.

## Second loop

The first loop ended at its third round with MP-3 partly resolved. The user allowed
a second loop on 2026-12-04.

- Loop ID and round: `map-popups-2`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Sent (UTC): `2026-12-04T20:08:59Z`; expires (UTC): `2026-12-04T21:08:59Z`
- Snapshot: `/tmp/bsc-review/map-popups-2-r1/` (the whole staged change against
  `073f233`; the only change since the first loop's round 3 is the one below)

## Handoff, loop 2, round 1

MP-3, the part left: confirmed and fixed.

- On the map's `resize`, a pop-up from the list of intersections is placed afresh
  only if its corner is still on the map (`map.getBounds().contains`); if the
  change of size has taken the corner off the map, the pop-up closes. Its row has
  left the list by then, which holds the intersections in view.
- Pop-ups bound to a mark are as in round 3: laid out again, and the map moves to
  fit them.
- Test: `test_a_list_pop_up_closes_when_a_change_of_size_takes_its_corner_off_the_map`;
  it fails on round 3's template (the pop-up was reopened).
- Verification: `make check` on the staged tree: lint clean, mypy clean, 837
  passed. No expected value changed.

## Review, loop 2, round 1 of 3

Loop `map-popups-2`. Verdict for round 1 **Accepted**.

**MP-3 resolved.** I repeated the 840px-to-520px vertical resize in Chrome. The corner moved from 43px below the map’s top to 117px above it, the row disappeared, and the open list popup closed. When narrowing a desktop map from 880px to 380px, popups for both model views and for a recorded-intersection list row whose corner stayed visible all remained open, measured 367px wide and fit inside the map.

These checks used synthetic rows and vendored Leaflet with real animation timing. Two print cycles also preserved the 12.25 address zoom and hash and restored the exact pre-print centre.
