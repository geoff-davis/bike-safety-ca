# Review: crash-map-layers-by-view

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer-2 reviews round 1
- Base commit: `502ea7b15b546438d92b14719b32e9e545351be3`; snapshot: `/tmp/bsc-review/crash-map-layers-by-view-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-map-layers-by-view-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634K4CnJw9Nn6Yoha6Rw`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T01:45Z`

## Handoff, round 1

- Tree: `12ea96f4a5c67e4c8fe4ff864bb3f655aa9a8b8c`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff, 2026-12-12): each of the crash map's three views leads with one layer. Only that layer carries number labels, and the panel is about it. The other two layers can be shown with it, chosen by checkboxes in the key ("Also show"), drawn with no numbers. A click on one opens its pop-up (stand-out ring: the stand-out pop-up; risky frame: the risk pop-up; crash dot: count, worst injury, link to the corner's crashes).
  - Crashes view: crash counts as before. Stand-out rings are on as the page opens, risky frames off. The number badges and the panel's "Marked corners in view" list from PR 290 are gone.
  - Risky view: crashes (every one on the map, one dot per place sized by count and coloured by worst injury, in a pane under the model circles) and stand-out rings, both off as the page opens.
  - Stand-out view: crashes and risky frames, both off as the page opens. With crashes on, the faint grey context dots are taken away.
  - Each view keeps its own choice for the session (`mkOf[view]`; `marked` points at the current view's set and is reset in `swap()`). The address `marks=` is relative to the current view and is written only when it differs from that view's default (`MARKS0()`). It is read once the opening view is settled (after `openOdd`).
  - San Francisco has 273 stand-out corners. At city zoom (level 0) only the 20 with the most extra crashes are ringed (`MKCAP`, `mkCapped()`), and the key says "top 20 of 273 at this zoom". From the neighbourhood zoom in, all are ringed.
  - Risky frames are now `L_.polygon` squares, computed in pixels each draw, instead of div icons, so that only the frame's line takes a click (fill:false). The ring and frame lines are interactive in a pane with pointer-events none (Leaflet's `.leaflet-interactive` turns them back on); their white casings are not interactive.
  - On paper, a model view's key names the other layers shown (`mkAlso()`). The print filter line says "also shown: ...".
- Changed areas: `src/bike_safety_ca/report/movement_map.html` (marks block, swap, state, toPrint key, filters line, key, panel, CSS clean-up of the removed badges and list) and `tests/test_movement_page.py`. In the test stub, layer groups gain `remove()` and an `on` flag; `LAYERS` becomes an empty string because the stub now has `remove()` itself.
- Verification:
  - `make check` at base 502ea7b with this tree: 1819 passed.
  - New and changed tests: `test_stand_out_corners_are_marked_over_the_crashes_and_the_choice_is_kept`, `test_each_view_leads_with_its_own_layer_and_can_show_the_others`, `test_the_address_chooses_a_model_views_layers`, `test_a_big_city_marks_its_top_stand_out_corners_at_the_city_view`, `test_a_corner_with_crashes_on_both_sides_of_the_line_is_not_said_beyond_it` (CMM-02, now through `cornerSays`), and `test_the_filters_never_resize_a_mark` (CMM-01, unchanged).
- Browser checks (the template patched into copies of the built San Francisco and Los Altos maps, in headless Chrome):
  - SF crashes view at city zoom: 20 rings, no badges.
  - SF risky view with crashes and stand-out on.
  - SF stand-out view at zoom 15 with crashes and risky on.
  - Los Altos crashes view with both marks on.
  - Phone at 390 px, SF risky view: rings capped at city zoom, readable.
  - Print preview, SF risky and stand-out views: the overlays print, and the key names them.
  - A shared corner link in Los Altos (`?corner=...&open=1`): the corner pop-up opens with its stand-out line, and the ring shows.
- Settled decisions (do not re-report): the design above is Geoff's. The crash overlay in a model view shows every crash on the map, not the filtered ones, because the crash filters are hidden in those views. The cap is 20, the same as the risky list.
- Known limitations: at diagram zoom (level 2) in the crashes view, a ring is drawn at a fixed radius of 26 px.

## Verdict, crash-map-layers-by-view-1, round 1

- Reviewer: bsc-reviewer-2

- **CLV-01 (confirmed from the draw path and bundled Leaflet), `src/bike_safety_ca/report/movement_map.html:784–795, 1270`.** An overlay ring or frame popup closes when opening it makes Leaflet pan. A ring near the map edge with a long stand-out popup triggers Leaflet's default auto-pan, which fires `moveend`. The redraw clears the entire marks group. Leaflet calls `closePopup` when the source layer is removed, so the popup disappears just as it comes into view. Preserve or reattach the open overlay popup across the redraw, and exercise an edge click in the browser or a test that models layer removal.
- **CLV-02 (confirmed), `src/bike_safety_ca/report/movement_map.html:1271–1281`.** With overlays enabled in Risky or Stand-out, the printed key names them, but the printed filter line is empty. `filters()` returns early in both model views, and `onPaper()` also discards strings lacking the crash-count prefix. Let a model view print its “also shown” line.
- **CLV-03 (confirmed), `src/bike_safety_ca/report/movement_map.html:786–787, 1381`.** Turning on Recorded crashes in Stand-out removes the faint grey dots from the map, but its key still advertises that grey symbol as recorded crashes. Update the key when the overlay changes so it describes the visible symbols.

The staged diff reverse-checks against the snapshot. I traced these cases through the staged JavaScript and bundled Leaflet, and did not rerun the tests or browser checks.

- Verdict: changes required

## Handoff, round 2

- Tree: `21f02a0c2b235075971ff8e66e2bda8721fbd032`; snapshot: `/tmp/bsc-review/crash-map-layers-by-view-r2/`
- CLV-01 fixed: `drawMarks()` rebuilds the rings and frames only when the view, the zoom or the choice changes (`mkDrawn` signature). A move at one zoom, such as a pop-up's auto-pan, keeps the marks and so their open pop-up. The crash overlay's add/remove and the grey dots still follow every call. Checked in headless Chrome on Los Altos: a ring's pop-up was opened, then the map was panned 200 px; the pop-up stayed open and the ring stayed on the map.
- CLV-02 fixed: `alsoShown()` is factored out of `filters()`; `onPaper()` writes it as the paper's filter line in a model view with other layers shown.
- CLV-03 fixed: `unusualLegend()` leaves out the grey "for context" row while the crashes are drawn. In the stand-out view a checkbox change redraws the key and puts the focus back on the new box with the same `data-mk`. In headless Chrome, the key lost the row when Recorded crashes was ticked.
- New test: `test_a_move_keeps_the_marks_and_a_model_views_paper_names_its_other_layers` (all three).
- Checks: `make lint`, `make typecheck`, `pytest tests/test_movement_page.py tests/test_map_terms.py tests/test_report.py` (360 passed).

## Verdict, crash-map-layers-by-view-1, round 2

- Reviewer: bsc-reviewer-2

CLV-01 through CLV-03 are resolved in the staged code. A same-zoom pan keeps the overlay layers and their popup, the printed model views name their overlays in the filter line, and the Stand-out legend hides the grey row when the colored crashes are drawn.

- **CLV-04 (confirmed), `src/bike_safety_ca/report/movement_map.html:1326–1332`.** In San Francisco's Risky view at city zoom, Stand-out starts unchecked and its key says “Stand-out corners (273).” Checking it draws only 20 rings, but the change handler rebuilds the legend only in the Stand-out view. The Risky key still says “(273)” until a later legend refresh. The same issue occurs in Crashes after turning the rings off and back on if the legend was rendered while they were off. Refresh the cap wording on the checkbox change and test the rendered label at the same zoom.

I traced the checkbox path and reverse-checked the staged diff. I did not rerun tests or browser checks.

- Verdict: changes required

## Handoff, round 3

- Tree: `78cd35fb1866f5c55778bffd0472f8d66c60cdd0`; snapshot: `/tmp/bsc-review/crash-map-layers-by-view-r3/`
- CLV-04 fixed: every checkbox change refreshes the key's "Also show" labels in every view through `legend()`, which rewrites `.markk` each call. The stand-out view also resets `legendLevel` for CLV-03. The focus goes back to the new box in every view. The stand-out label's cap wording no longer depends on the box being ticked: at city zoom with more than `MKCAP` corners it reads "top 20 of N at this zoom" whether ticked or not, so it says what a tick would draw.
- Test: `test_a_big_city_marks_its_top_stand_out_corners_at_the_city_view` now also checks the label in the risky view, unticked. It failed before the fix.
- Checks: `make lint`, `make typecheck`, `pytest tests/test_movement_page.py tests/test_map_terms.py tests/test_report.py` (360 passed).

## Verdict, crash-map-layers-by-view-1, round 3

- Reviewer: bsc-reviewer-2

**CLV-04 resolved.** The city-zoom label describes the 20-ring cap before and after the checkbox is selected, and the handler refreshes the key and restores checkbox focus. The synthetic 25-corner test checks the capped wording in Risky and the full list at neighbourhood zoom. CLV-01 through CLV-03 remain resolved. The staged diff reverse-checks against the snapshot. I relied on the implementer's reported test run.

- Verdict: accepted
