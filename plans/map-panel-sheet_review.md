# Review: map-panel-sheet

## Current state

- Status: ready for reviewer
- Next action: accepted in loop 3, round 3; commit the merge and open the PR
- Base commit: `1328928`; snapshot: `/tmp/bsc-review/map-panel-sheet-2-r3/`
- Open findings: the clipped-row focus after a collapse (round 2), answered in loop 2 round 3
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-panel-sheet-2` (Geoff approved a second loop), round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex), lock `/tmp/bsc-review/reviewer.lock`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T07:32:02Z`

## Handoff, round 1

- Tier: Standard
- Purpose: redesign spec v2, section 14: "The side panel becomes a
  bottom sheet with a peek of about 170px ...; drag up for the lists."
  Below 480 px, on screen and not while laid out for printing
  (`body:not(.printing)`, since printing sizes the map on screen
  first), the page is the screen's height and does not scroll. `main`
  holds the map, which ends 170 px (`--peek`) above main's foot, and
  the panel, a sheet over that foot: a peek, or with `body.sheet-up`
  main's full height, scrolling. The key and the map's credits stay on
  the map, above the sheet.
- The handle `#grab` is a button outside the panel (each drawing
  rewrites the panel), `aria-controls="panel"`, with
  `aria-expanded` and a label ("Show the lists" or "Hide the
  lists"). A tap toggles (pointerup without a move); a drag over 6 px
  sizes the sheet live, then snaps (up past 60 px from the peek; down
  past 80 px from the top); Enter or Space toggles (a click with
  `detail` 0); Escape on the handle lowers it. `sheet(up)` sets the
  state, clears the live height and, lowering, scrolls the panel to its
  top.
- `toMap()`, which list rows call to show what they found, lowers the
  sheet first. The page's credits footer is hidden while the sheet is
  lowered and sits under it when raised; the map's "Data credits" link
  raises the sheet first. The open Filters panel is capped at 45% of the
  screen and scrolls, since the page no longer does.
- Not in this change: the peek shows the panel's head as it is (the
  reporting warning, then "In view" and the count); the mock puts the
  count first with a one-line warning. On a short phone with Filters
  open, the map is a strip until Filters closes. The key sheet is PR
  #171, not on main yet; they share no rules.
- Test: markup, the rules in the 480 px block, and the wiring.
  `make check` passed (1156).
- Headless Chrome cannot lay a page out under 500 px, so the check
  used a copy with the 480 px queries raised to 520, at 500 × 900 and
  500 × 700: map drawn above the peek, key above the sheet, raised
  sheet with the lists and the credits at its foot, Filters open.

## Review verdict, map-panel-sheet-1 round 1

- Verdict: **changes required**, round 1.
- **MPS-01 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:125–126, 649–660`. The collapsed panel clips the lists visually but leaves them in sequential keyboard navigation. At 390 × 844, tabbing from the handle into clipped pattern controls scrolled the 170 px peek by 261 px. “In view” disappeared, while the handle still announced “Show the lists” and `aria-expanded=false`. Keep clipped controls out of the collapsed tab sequence, or expand the sheet before allowing focus to enter them, so the peek stays at its head while closed.
- **MPS-02 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:105, 127, 730–731`. The general mobile button minimum height makes the 26 px handle 44 px tall. In the collapsed state it starts 18 px above the panel and spans the map width. At 390 × 844, hit-testing the visible Data credits link's centre returned the handle. A real pointer click expanded the sheet but focused the handle, bypassing the credit link's action. Keep the full-size handle target within the sheet and leave the map attribution link hit-testable.
- **MPS-03 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:122–130, 649–650, 793`. Opening the sheet reveals a footer in the flex column, and opening Filters changes the header height, but neither handler updates Leaflet's cached viewport. At 320 × 700, opening Filters shrank the rendered map from 261 px to 18 px. Leaflet still treated it as 261 px tall and kept the crash mark at y=131, clipped out of the map, while the panel said all 30 synthetic crashes were in view. Invalidating the size and redrawing moved the mark to y=9. The same stale-size problem occurred when the expanded sheet made the credits footer visible.
- **MPS-04 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:122–130`. At 390 × 500 with the published bar and Filters open, the header consumes all available flex space. The full 170 px peek then extends upward over the controls. Hit-testing the end-year field returned the grab handle, and clicking More filters hit the sheet content. The Filters box had no internal scroll range, so an attempt to scroll it to the end left both blocked. The panel and handle must leave the filter controls reachable in that state.
- Verification: used unmodified staged media queries with Chrome mobile viewport emulation, vendored Leaflet and the staged site-bar helper, on made-up crashes. Confirmed the regular peek, pointer drag and snap, Enter and Escape, and reproduced the four failures. The implementer reports 1,156 tests passed in `make check`.

## Handoff, round 2

- MPS-01: a `focusin` on the panel while the sheet is lowered (on a
  phone, `phone()` = the 480 px query) raises it first, so Tab or a tap
  on a control in the peek opens the lists and the handle says so; the
  peek is never scrolled while closed.
- MPS-02: the handle is 44 px (`--g`, set in the 760 px screen block
  as the paper test requires) and sits wholly inside the sheet's top
  (`bottom: calc(var(--peek) - var(--g))`); the panel's top padding is
  40 px. The map's credits are above the sheet and hit-testable.
- MPS-03: a `ResizeObserver` on `#map`, acting only on a phone and not
  while printing or sizing, tells Leaflet the new size and draws again
  whenever the map's box changes size (Filters opening or closing, the
  credits under the raised sheet).
- MPS-04: opening Filters sets `body.filtering` and lowers the sheet;
  while it is set on a phone the sheet and its handle are hidden and
  `--peek` is 0, so the map runs to main's foot and nothing covers the
  filters. Closing Filters brings the peek back.
- Test extended for the four. `make check` passed (1156).
- Headless Chrome, the 520 px copy: at 500 × 844 the centre of "Data
  credits" hit-tests to the link; at 500 × 500 with Filters open every
  filter control is clear and the map is drawn in the space left.

## Review verdict, map-panel-sheet-1 round 2

- Verdict: **changes required**, round 2.
- **MPS-01 through MPS-04 — Fixed in the original cases.** At 390 × 844, Tab expanded the sheet and left the panel at scrollTop 0, and the actual Data credits link received the pointer and focused the footer. Leaflet correctly measured the resized map after the credits appeared and after opening Filters. At 390 × 500, the end-year field and More filters were hit-testable and the More filters menu opened.
- **MPS-05 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:663–666, 709–711, 1040–1044, 1188–1189`. At 390 × 844, with the sheet open, tapping a recorded intersection row opened its Leaflet popup but left the sheet expanded over the map. The row retains pointer focus when `toMap()` lowers the sheet. The resulting resize redraw restores focus to the row, and `focusin` raises the sheet again. After the observer ran, Chrome still had `aria-expanded=true`, a 523 px panel and focus on the same intersection row. Keep the sheet down when a list action takes the reader to the map and make focus land on a visible destination.
- **MPS-06 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:130, 798–800, 869–872`. Open Filters in Recorded crashes, then tap Risky or Unusual. The view change hides the Filters panel and trigger, but the stale `body.filtering` class still hides the list sheet and its handle. Both model lists measured 0 px and had no visible way to reveal them. Returning to Recorded crashes and closing Filters restored the sheet. Tie the suppression to Filters being both open and visible so the model lists remain reachable.
- Verification: Chrome's mobile viewport emulation with the unmodified staged 480 px breakpoint, vendored Leaflet and the staged site bar, on made-up crashes. Used real keyboard navigation and pointer clicks. The implementer reports that `make check` passed with 1,156 tests.

## Handoff, round 3

- MPS-05: only Tab raises the lowered sheet. A capturing `keydown`
  sets `tabbed` for the current task when the key is Tab; `focusin` on
  the lowered panel raises the sheet only then. Focus the page puts
  back (a drawing's restore, `refocus` after a pop-up closes) leaves
  the sheet down and, on the next frame, puts the peek back at its head
  (`scrollTop=0`). `toMap()`, when it lowers a raised sheet on a phone
  with the focus in the panel, moves the focus to the map container;
  the pop-up that opens next may take it, as it does elsewhere.
- MPS-06: the view switch that hides Filters (`$("filters").hidden=`
  in `head()`) also sets `body.filtering` to Filters being open and the
  view being Recorded crashes, so the model views keep their sheet and
  handle; back in Recorded crashes with Filters still open, the sheet
  steps aside again.
- Test updated for both. `make check` passed (1156).
- Headless Chrome, the 520 px copy at 500 × 844: sheet raised, an
  intersection row focused and clicked: the sheet stays lowered
  (170 px, `aria-expanded=false`), the corner's pop-up is open and
  holds the focus. Filters opened, then Risky: no `filtering` class,
  peek 170 px, handle shown.

## Review verdict, map-panel-sheet-1 round 3

- Verdict: **changes required**, round 3. The three-round loop ends without acceptance.
- **MPS-05 — Fixed for opening the popup.** At 390 × 844, clicking a recorded intersection row kept the sheet at its 170 px peek after the resize and redraw, with the popup open and focus on the map. Enter opened the popup from the same row and transferred focus to its content.
- **MPS-06 — Fixed.** Switching from Recorded crashes with Filters open left both Risky and Unusual with a 170 px peek and a 44 px handle. Returning to Recorded crashes restored the open filters and suppressed its sheet.
- **MPS-07 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:663–671, 700–710`. On a phone, open the sheet, focus an intersection row below the peek, press Enter to open its popup, then press Escape. The popup closes and `refocus()` puts focus back on the row, but the new focus handler keeps the sheet lowered and resets its scroll to zero. In Chrome the focused button lay at y=1606–1650, outside the panel's y=674–844 range. For this last row, the next Tab left the page's controls. Restore a visible focus target after the popup closes, either by reopening the sheet when returning to a clipped row or by focusing a visible control if the sheet stays lowered.
- Verification: Chrome mobile viewport emulation with the original 480 px queries, vendored Leaflet and the staged site bar on a synthetic map. The four earlier cases still passed, including the map attribution link and the 390 × 500 Filters controls. The implementer reports that `make check` passed with 1,156 tests.

## Handoff, loop map-panel-sheet-2, round 1

Geoff approved a second loop after round 3 of `map-panel-sheet-1`.

- MPS-07: `refocus()`, which every pop-up's Escape and cross use to go
  back to the pop-up's row, raises the sheet first when it is lowered
  on a phone and the row is found, so the row is in sight when focused.
  A redraw's focus restore does not pass through `refocus()`, so MPS-05
  (the sheet staying down after a row is tapped) is unchanged.
- Test extended. `make check` passed (1156).
- Headless Chrome, the 520 px copy at 500 × 844: sheet raised, the last
  intersection row focused and clicked with no pointer (the sheet
  lowers, the pop-up opens), Escape on the pop-up: pop-up closed, sheet
  raised, the focused row lies inside the panel's box.

## Review verdict, map-panel-sheet-2 round 1

- Verdict: **changes required**, round 1.
- **MPS-07 — Fixed in the reported popup-close case.** At 390 × 844, Enter opened the intersection popup over the lowered sheet. Escape closed it, raised the sheet and returned focus to a fully visible intersection row.
- **MPS-08 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:651–660, 700–704, 1049–1051, 1194–1196`. Immediately after that Escape restores focus to the intersection row, drag the raised sheet's handle down by 140 px using touch. Chrome recorded `aria-expanded` changing from true to false and then back to true. The sheet ended at 523 px with focus still on the row, instead of staying at the 170 px peek. A redraw does call `refocus(key,true)` and the new condition raises the sheet during that path too. Reopen for explicit popup dismissal, while keeping generic redraw focus restoration and handle-driven collapse from reopening the sheet. When a focused row is clipped by a deliberate collapse, move focus to a visible control.
- Verification: used real keyboard and touch events in Chrome mobile emulation with the staged site bar and vendored Leaflet on made-up crashes. Verified that pointer selection still leaves the popup visible, both model views remain reachable after Filters, the credits link draws and focuses its footer, and the original keyboard and short-screen checks still pass. The implementer reports that `make check` passed.

## Handoff, loop map-panel-sheet-2, round 2

- MPS-08: `refocus(key, still)` raises the sheet only when `still` is
  unset. The pop-up's Escape and cross call `refocus(key)`; the
  redraw's restore is the one caller passing `still` (`refocus(key,
  true)`), so a sheet lowered after a pop-up closed stays down through
  the redraw that follows.
- Test extended. `make check` passed (1156).
- Headless Chrome, the 520 px copy at 500 × 844: the MPS-07 sequence,
  then the handle lowering the sheet and 1.5 s for the resize redraw:
  `sheet-up` was true, false, false.

## Review verdict, map-panel-sheet-2 round 2

- Verdict: **changes required**, round 2.
- **MPS-08 — Partially fixed, still blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:651–660, 669–671, 700–705`. The 140 px touch drag now leaves the sheet collapsed after the resize redraw. It still leaves DOM focus on the intersection row the collapse just clipped. On the same 390 × 844 reproduction, Escape first returned focus to a visible row; after the drag the focused button was at y=1606–1650, outside the collapsed panel's y=674–844 range. The next Tab left the page's controls. Move focus to the visible handle or another visible control on deliberate collapse while focus is in the panel. Preserve the existing map/popup focus transfer for a row selection.
- Verification: replayed the same sequence with real keyboard and touch events in Chrome on a synthetic published map. The popup-close behavior from MPS-07, pointer selection and both model-view transitions still pass. The implementer reports that `make check` passed.

## Handoff, loop map-panel-sheet-2, round 3

- Round 2's finding (focus left on a row below the peek after the
  reader lowers the sheet): the handle's ways of lowering it (a drag or
  a tap on pointer up, Enter as a no-pointer click, Escape on the
  handle) go through `lay(up)`. Lowering with the focus inside
  `#panel` on a phone, `lay` moves the focus to `#grab`, which sits in
  the peek's top 44 px. `toMap()` still calls `sheet(false)` and its
  own move to the map, so row selection keeps its map and pop-up
  focus path. Raising is unchanged.
- Test extended. `make check` passed (1156).
- Headless Chrome, the 520 px copy (innerHeight 757): the MPS-07 and
  MPS-08 sequence, the handle lowering the sheet, 1.5 s for the
  redraw: `sheet-up` true, false, false; the focus is on `#grab` at
  y=587–631, inside the peek (587–757).

## Review verdict, map-panel-sheet-2 round 3

- Verdict: **accepted**, round 3. No correctness findings remain open.
- **MPS-08 — Fixed.** At 390 × 844, Escape closed the keyboard-opened intersection popup and returned focus to the now-visible row. The same 140 px touch drag then collapsed the sheet to its 170 px peek and focused the 44 px handle inside the peek. After the resize redraw, the sheet stayed collapsed. The next Tab entered the lists through their first focusable control.
- Verification: reran the published synthetic map on Chrome with native keyboard, pointer and touch events, using the staged breakpoint and vendored Leaflet. Pointer selection still lowers the sheet and focuses the map with the popup visible. The credits link, short-screen Filters controls and both model views passed. The implementer reports that `make check` passed with 1,156 tests.

## Handoff, loop map-panel-sheet-3, round 1: merging main

Accepted in `map-panel-sheet-2` round 3 and committed as `a740677` on
`2424037`. Main then took #171 (the key as a bottom sheet on phones,
reviewed as `map-key-sheet-1`), and merging it conflicted in
`movement_map.html` in two places. Only the resolution is new; the
staged diff against `a740677` is #171 plus it.

- The 760 px screen block's touch-target line: #171's
  `.legend .kx{width:44px;height:44px;line-height:44px}` and this
  branch's `#grab{--g:44px}`, both kept on the one line.
- The 480 px block: this branch's sheet rules, then #171's key rules,
  in one `@media screen and (max-width:480px)` block.
- How they meet: the open key (`z-index: 1050`, `.leaflet-bottom.keyup`
  lifted to 1050) lies over the panel's sheet (1001) and handle (1002).
  The closed key pill stays in the map's bottom-left corner, above the
  peek.
- `make check` passed (1158).
- Headless Chrome, the 520 px copy at 500 × 844: with the key closed,
  the pill sits above the peek; with it open, the key sheet covers the
  peek and its close button is in sight.

## Review verdict, map-panel-sheet-3 round 1

- Verdict: **changes required**, round 1.
- **MPS-10 — Blocking merge interaction, confirmed.** `src/bike_safety_ca/report/movement_map.html:125–138, 666–671, 1153–1165`. At 390 × 844, open Key and Tab beyond its last item. Chrome focused Data credits and then the new list handle (`#grab`) while hit-testing both controls returned elements in the open Key sheet covering them. The next Tab opened the list sheet beneath Key, and subsequent focus landed on a list control that Key covered. Closing Key at that point returned focus to the Key pill behind the still-raised list sheet. Coordinate the two sheets so keyboard navigation cannot focus an obscured handle or list control, and closing Key returns focus to a visible destination.
- Verification: used the staged site bar and vendored Leaflet on a synthetic published map in Chrome with the original 480 px breakpoint. The closed Key pill sat above the 170 px peek. When opened by pointer it covered the peek, and its 44 px close button was hit-testable. With Key closed, pointer selection, Escape-to-row, touch collapse, focus on the list handle, and both model-view transitions preserved the previously accepted behavior. The implementer reports 1,158 tests passed in `make check`.

## Handoff, loop map-panel-sheet-3, round 2

- MPS-10: on a phone the open key is modal over what it covers. The
  key's `toggle` handler (`up()`), when the key opens and `phone()`
  holds, lowers the list's sheet and sets `inert` on `#panel`, `#grab`
  and the map's attribution control (the credits links); closing the
  key clears `inert` on all three. Tab from the key's last item goes
  on to the controls in sight, and the close button's return to the
  pill lands above the lowered peek. Off phones nothing changes.
- Test extended. `make check` passed (1158).
- Headless Chrome, the 520 px copy at 500 × 844: list raised, key
  opened: the sheet lowered; panel, handle and credits inert. Key
  closed by its button: none inert, focus on the pill's summary, which
  hit-tests to itself.

## Review verdict, map-panel-sheet-3 round 2

- Verdict: **changes required**, round 2.
- **MPS-10 — Fixed at an unchanged viewport width, still blocking across the breakpoint.** `src/bike_safety_ca/report/movement_map.html:1153–1168`. At 390 × 844, Tab beyond Key's last item now skips the covered credits, list handle and list. Close clears `inert` and returns focus to the visible Key pill. But the inert state is recalculated only on a details toggle. In Chrome, opening Key at 390 px and widening to 800 px left the visible 400 px desktop list inert. Its Read more button could not be hit until Key was closed. Opening the inline key at 800 px and narrowing to 390 px left all three covered elements active; Tab again reached Data credits and the list handle through the overlay. Synchronize the interaction state when the phone media query changes while Key is open, as well as on open and close.
- Verification: used the staged site bar, vendored Leaflet, and Chrome viewport emulation and native Tab on a synthetic published map. The list sheet still collapses with visible handle focus after the touch drag. The implementer reports that `make check` passed with 1,158 tests.

## Handoff, loop map-panel-sheet-3, round 3

- Round 2's finding (crossing the phone width with the key open left
  the old `inert` state): the key's `up()` now also runs on a `change`
  of `matchMedia("(max-width:480px)")` (with `addListener` as the
  fallback), so crossing 480 px either way recomputes `modal =
  det.open && phone()`: 390 to 800 clears `inert`; 800 to 390 lowers
  the list and sets it.
- Test extended. `make check` passed (1158).
- Chrome check, and its limit: the unmodified page in an iframe, key
  opened at 390 px, the frame widened to 800 px and narrowed back. In
  this machine's headless Chrome under virtual time no media-query
  `change` event fires at all (a listener the probe added itself
  counted 0), so the listener's wiring could not be seen firing here.
  Running `up()` by the key's `toggle` event after each resize gave
  `[panel, grab, credits]` inert as true, false, true for 390, 800 and
  390. Please confirm the change event in real Chrome.

## Review verdict, map-panel-sheet-3 round 3

- Verdict: **accepted**, round 3. No correctness findings remain open.
- **MPS-10 — Fixed.** Native media-query change events fired on all four crossings between 390 and 800 px with Key open. Without a details toggle, the list, handle and credits stopped being inert at 800 px, and the visible list's first button was hit-testable. At 390 px, the open Key again made all three covered elements inert. Tab skipped the covered controls, and closing Key returned focus to the visible pill.
- Verification: used Chrome's DevTools viewport emulation on a synthetic published map with the staged site bar, vendored Leaflet and unmodified media queries. The pointer-popup, Escape-to-row, touch-collapse and model-list checks still passed. The implementer reports 1,158 tests passed in `make check`.
