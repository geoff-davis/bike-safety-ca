# Review: crash-map-layers-menu

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer-2 reviews round 1
- Base commit: `4636eae92efa526983b196c41a4cdfad6c8132ae` (PR 293's head, not yet merged); snapshot: `/tmp/bsc-review/crash-map-layers-menu-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-map-layers-menu-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634K4CnJw9Nn6Yoha6Rw`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T02:30Z`

## Handoff, round 1

- Tree: `5753e204d923b2335483ef2e4481220d60559c87`
- Tier: Standard
- Intended behavior: these are the five fixes from Geoff's UX re-review of PR 293 (he approved them on 2026-12-12).
  1. **Layers menu.** A `<details id="lyr">` "Layers" menu sits next to the view tabs, holding the same checkboxes as the key's "Also show" (`markKey(true)` leaves out the heading and the note). `legend()` fills `#lyrbox` and hides the menu when the view has no other layer. One change handler serves both boxes: a change in either redraws both and puts the focus back on the new box in the same container. The menu is hidden in print. On phones (760 px block) its tap targets are 44 px.
  2. **A distinct stand-out ring.** Two thin rings in one dark purple (`UCOL[1]`), with a white band behind them. The pale "unlikely" shade is gone from the rings. Only the outer ring takes a click. The key's swatch is the same double ring.
  3. **Phones.** When the map is under 500 px wide, the city zoom draws 10 rings instead of 20 (`mkCap()`), with thinner lines. The width is part of the marks' redraw signature.
  4. **Crashes panel.** One line, "N stand-out corners are ringed in view. See the stand-out list" (`mkNote`, `#toodd`), switches to the stand-out view. It is not printed.
  5. **Diagram zoom.** The base radius is 30 (was 21), so the ring clears more of the arrows.
  - Clean-up: `UNDARK` and the leftover `"allmk"` id are removed. The test stub gains the ids `lyr` and `lyrbox`.
- Verification:
  - `make check` at this tree: 1821 passed.
  - New test: `test_the_layers_menu_by_the_tabs_and_the_crashes_panel_lead_to_the_other_layers` covers the menu contents, the panel line, the link to the stand-out view and the phone cap of 10.
  - Changed expectations: the mark counts in two tests go from 2 to 3 per ring (white band plus two rings) and from 4 to 5 for ring plus frame. The comments say why.
- Browser checks, with the template patched into copies of the built SF and Los Altos maps in headless Chrome:
  - SF Mission at zoom 16 with the menu open: the double rings read apart from the teal child rings and the grey outlines, the menu lists both layers, and the panel line reads "12 stand-out corners are ringed in view".
  - SF at 390 px: 10 rings, and the panel line shows. The toolbar wraps to three rows; it was two before.
  - Los Altos print PDF with both layers on: no "Layers" or panel line on paper; the filter line and the key name the layers.
  - Shared links: no change in this round.
- Settled decisions (do not re-report): stand-out rings stay on by default in the crashes view (Geoff); the overlay in a model view shows every crash; the caps are 20 on desktop and 10 on phones.
- Known limitations: on a phone the toolbar is one row taller.

## Verdict, crash-map-layers-menu-1, round 1

- Reviewer: bsc-reviewer-2

- **CLM-01 (confirmed), `src/bike_safety_ca/report/movement_map.html:1473–1476`.** At city zoom, resizing the map from 600 px to 390 px redraws 10 rings instead of 20, but the resize path does not refresh either Layers menu or the key. Both can still say “top 20” until a zoom or another key refresh. Refresh both labels when crossing the width threshold and test the resize at a fixed zoom.
- **CLM-02 (confirmed), `src/bike_safety_ca/report/movement_map.html:784–787, 797–801`.** The panel counts any selected corner that appears in `unBy`, even if it is outside the ring cap and was included only because it is on the risky list. At phone city zoom, if the 11th stand-out corner is also risky and both overlays are on, the panel counts it as ringed. The draw path also gives it a ring, because it independently checks `unBy` once the risky selection has put the corner into the combined list. Use the capped stand-out selection for both drawing and counting rings. A synthetic overlapping 11th corner should retain its risky frame and leave the ring count at 10.

I traced the staged code and reverse-checked the diff against the snapshot. I did not rerun the tests or browser checks.

- Verdict: changes required

## Handoff, round 2

- Tree: `696ff64d565e52539bcc720057ee30831aa38590`; snapshot: `/tmp/bsc-review/crash-map-layers-menu-r2/`
- CLM-01 fixed: `drawMarks()` keeps the last width class (`mkSmall`). When a redraw crosses the 500 px line, it calls `legend()`, which rewrites the key's "Also show" and the Layers menu with the new cap. It does nothing on the first draw or on a checkbox change, so the box's restored focus is kept.
- CLM-02 fixed: `ringed()` is the set of stand-out corners ringed now (capped at the city view). Both the ring drawing and the panel count use it, so a risky corner beyond the cap keeps its frame and gets neither a ring nor a count.
- Test: `test_the_layers_menu_by_the_tabs_and_the_crashes_panel_lead_to_the_other_layers` now covers both. It resizes to 390 px at one zoom and checks that the menu and key say "top 10 of 25". It then makes the 11th stand-out corner risky with both layers on, and checks there are 10 rings and that the panel says 10.
- Checks: `make lint`, `make typecheck`, `pytest tests/test_movement_page.py tests/test_map_terms.py tests/test_report.py` (361 passed).

## Verdict, crash-map-layers-menu-1, round 2

- Reviewer: bsc-reviewer-2

**CLM-01 and CLM-02 resolved.** Crossing the width threshold on redraw refreshes both cap labels. Ring drawing and the panel count now use the same capped selection, so the overlapping 11th corner keeps its risky frame without an extra ring. The staged regression test checks both cases and the diff reverse-checks against the snapshot. I relied on the implementer's reported test run.

- Verdict: accepted
