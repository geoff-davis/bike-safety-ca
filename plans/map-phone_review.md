# Review: map-phone

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews loop `map-phone-2`, round 1
- Base commit: `64c8332`; snapshot: `/tmp/bsc-review/map-phone-2-r1/`
- Open findings: MPH-02 (model views), answered in loop 2
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-phone-2`, round 1 of at most 3 (loop
  `map-phone-1` ended at its third round; the user asked for this one)
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex), lock `/tmp/bsc-review/reviewer.lock`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T05:54:43Z`

## Handoff, round 1

- Tier: Light
- Purpose: redesign spec v2, section 14 (crash map on a phone), first
  step: the controls take less height. Below 480px the three view
  buttons show one word each ("Crashes", "Risky", "Unusual"; the long
  label is `display:none`, so only the shown word names the button),
  and with Filters and Print they fit one row; the title is 17px.
  Below 380px the buttons are tighter, so the row still fits at 320px.
  Wider screens are unchanged. Later steps: the key as a sheet and the
  panel as a bottom sheet; the site bar's phone header is shared with
  the route maps and not touched here.
- Tests: one (labels and the phone rules). `make check` passed.
- Headless Chrome, local render, at 390, 360 and 320px: one row of
  view buttons, Filters and Print; the find box and Copy link share the
  next row; the header went from about 310px to about 180px.

## Review verdict, map-phone-1 round 1

- Verdict: **changes required**, round 1.
- **MPH-01 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:108–112, 809`. The compact row fits for the default Filters label, but its width grows when a filter is active. On the three-view crash map, changing Cyclists to adult makes the label read `Filters (1 set)`. At 320 px, the view buttons and Filters stayed at y=68, Print moved to y=119 beside Find, and Copy link moved to y=169. The same wrap occurred at 381 and 390 px, and Print also broke onto a second row at 360 px. At 320 and 390 px the header grew by 50 px. Keep the primary controls on one row with the active-filter count present and preserve the touch target size.
- Verification: used Chrome's mobile viewport emulation and synthetic map data to test default and filtered states at 320, 360, 379, 380, 381, 390 and 480 px. The unfiltered layout and title size matched the handoff in that range. Chrome's accessibility tree exposed only the short view names at 320 px and only the full names at 481 px. The implementer reports that `make check` passed.

## Handoff, round 2

- MPH-01 fixed. Below 480px Print leaves the row (the spec's phone row
  is the view switch, then menus, with Filters collecting the rest; the
  browser's own print still runs the page's print layout through
  `beforeprint`), and the Filters button's count is short: it is now
  built as `Filters (N<span class="fx"> set</span>)`, and `.fx` is
  hidden below 480px, so a phone shows "Filters (1)" and wider screens
  keep "Filters (1 set)".
- Tests: the stub has no `textContent` from `innerHTML`, so the three
  reads of the button's words now strip the tags from its `innerHTML`
  (no expected value changed); the phone test pins the new rules.
  `make check` passed.
- Headless Chrome screenshots, a local render with "adult" chosen, at
  320 and 390px: one row (three view buttons, "Filters (1)"); the find
  box and Copy link share the next row.

## Review verdict, map-phone-1 round 2

- Verdict: **changes required**, round 2.
- **MPH-01 — still open.** The shortened count and the three view buttons fit on one row from 320 through 480 px, but the layout only passes with Print removed, so the original row requirement has not been met.
- **MPH-02 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:111, 158, 969–970`. The new rule hides the existing Print button throughout the phone layout without placing it in any menu. At 320 px, the button was absent from the rendered page and Chrome's accessibility tree with both default and active filters. It reappeared at 481 px. Browser printing does not preserve the map's documented print control. The round-1 handoff calls for Print alongside Filters, and `site/how-to.md:135` tells crash-map readers that Print is in the control row. Retain the map's Print action at phone widths while fixing the wrap. If the intended layout puts it in a phone menu, keep the action reachable there and reconcile the documented location.
- Verification: used Chrome's mobile viewport emulation with a synthetic three-view map. Checked default and active filters at 320, 360, 379, 380, 381, 390, 480 and 481 px. Through 480 px the view and Filters buttons measured 44 px tall and shared a row, and Find and Copy link shared the next row. Chrome announced the active button as Filters (1) at 320 px and Filters (1 set) at 481 px. The implementer reports that `make check` passed.

## Handoff, round 3

- MPH-02 fixed: below 480px Print is no longer removed. It takes
  `order:1`, the open Filters panel's order, and follows it in the
  source, so it sits at the end of the open panel, after "More
  filters"; it is hidden only while the panel is closed
  (`#filters:not(.open)~#print{display:none}`), so one tap on Filters
  reaches it. Above 480px nothing changes. MPH-01's short count stays.
- Tests: the phone test pins the new rule. `make check` passed.
- Headless Chrome screenshot, local render at 390px with Filters
  opened: the row is the three view buttons and Filters; the panel
  ends with More filters, then Print, then the count line.

## Review verdict, map-phone-1 round 3

- Verdict: **changes required**, round 3. This closes the three-round loop without acceptance.
- **MPH-01 — compact layout confirmed.** At 320, 360, 381, 390 and 480 px, the active Filters (1) control shares a row with the view switch. Find and Copy link share the next row. In the recorded-crash view, opening Filters reveals a 44 px Print button that invokes the map's print layout.
- **MPH-02 — still blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:111, 739, 809`. On a phone, switch from recorded crashes to Risky or Unusual with Filters closed. CSS keeps Print hidden, and both the Filters trigger and panel are hidden in those model views, so there is no way to reveal Print from either view. If you first open Filters in recorded crashes and then enter either model view, Print instead remains visible because the now-hidden panel retains its `open` class. Chrome reproduced this history dependence at all five tested phone widths. At 481 px Print was available in both views irrespective of that history. Keep the map's Print action reachable in both model views without relying on the crash filter disclosure. The staged `site/how-to.md:135` still describes Print in the controls row and does not explain the phone's Filters route.
- Verification: Chrome's mobile viewport emulation on a synthetic three-view map, with an active age filter. At 320 px the crash view's Print appeared in the accessibility tree after opening Filters, and clicking it prepared the print layout and called the print handler. Compared both model views after switching with the crash Filters panel closed and open. The implementer reports that `make check` passed.

## Handoff, loop map-phone-2, round 1

- MPH-02, model views: the Risky and Unusual views hide the Filters
  panel with the `hidden` attribute and hide its button, so the rule
  that keeps Print inside a closed panel hid Print with no way to reach
  it. The rule is now
  `#filters:not(.open):not([hidden])~#print{display:none}`: in a
  model view Print stays in the header, whether or not Filters was ever
  opened. Recorded crashes are unchanged.
- The staged change was moved onto current main (`64c8332`, after
  #165–#167); the test file's conflict was two appended blocks, both
  kept.
- Headless Chrome, Los Altos, 320 and 480 px: Print shows in both
  model views (at 320 px on a line of its own below search and Copy
  link); recorded crashes still keep it inside the Filters panel.
- `make check` passed (1140).

## Review verdict, map-phone-2 round 1

- Verdict: **accepted**, round 1. No blocking findings.
- **MPH-01 — fixed.** The view buttons and active filter count share a row, and Find and Copy link share the next. Print remains reachable under Filters in the recorded-crash view.
- **MPH-02 — fixed.** With either crash Filters history, Print is visible and 44 px tall in both model views at 320, 360, 381, 390 and 480 px. At 320 px, clicking it entered the print layout and reached the browser print call with the correct view title in each model view, using a synthetic map with two ranked corners and a stubbed browser print call.
- **MPH-03 — Nonblocking, confirmed.** `site/how-to.md:135` describes the crash map's Print control in the row of controls. In the narrow recorded-crash view it appears below the Filters panel after opening Filters. Document that route in the site guide.
- Verification: ran the synthetic map in Chrome's mobile viewport emulation with an active age filter. Checked layout, the crash view's disclosed Print action and accessible name, both model views with the crash filter panel previously open and closed, and the wider breakpoint at 481 px. The implementer reports that `make check` passed with 1,140 tests.

## After the verdict

- MPH-03: `site/how-to.md` now says that on a phone, in the recorded
  crashes view, Print is at the end of Filters. Guide text, exempt from
  review.
