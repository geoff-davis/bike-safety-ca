# Review: map-controls

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `80cc029`; snapshot: `/tmp/bsc-review/map-controls-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-controls-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-07T19:20:38Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior (redesign spec v2, section 6, the crash map's toolbar;
  the side panel and the warning's move come in the next change):
  - View switch: three buttons (Recorded crashes, Risky intersections,
    Unusual corners; the last only where that view exists) in a group
    over the Show menu, which stays in the page out of sight and keeps
    the view. A press sets it and does what the menu's change does. The
    pressed state follows the view however it changes (set in `head`).
  - In the model's views the filters are put away, as before, and a
    sentence says "The crash filters do not apply to this view."
  - More filters: school commute hours, other party, wrong side and
    after dark, plus Reset filters at its end, in a menu under a button
    that counts those four when set ("More filters (2)"). Escape or a
    click outside closes it. On a narrow screen it opens in place, inside
    the Filters panel.
  - Years read "Years [from] to [to]", the inputs keeping their own names
    ("From year", "To year") as aria-labels. Print and Copy link drop
    their " this view" words on screen. Search is 13em wide.
  - The count and a reporting warning go after the controls, so the
    controls take one row on a wide screen.
  - The key is at the bottom left.
- Changed areas: `report/movement_map.html`; `tests/test_movement_page.py`
  (the stand-in knows the new ids); `tests/test_report_ranking.py`.
- Changed expected values, and why: the switch's wrapper is a span (it
  holds buttons and the menu's label); the year fields' names moved to
  aria-labels; the no-crashes message says Reset is under More filters.
- Verification:
  - `make check` | worktree, staged | passed | none | bsc-implementer.
  - Outside the snapshot, a real city's map in Chromium at 1784px: the
    controls on one row in the system font, the full Public Sans stack and
    Arial; the menu opens, closes on a click outside; the switch changes
    the view; the key is bottom left.
- Condition inventory:

  | Condition | Test | Result |
  | --- | --- | --- |
  | Press sets view; pressed follows menu changes; sentence and filters by view | switch test | caught |
  | Menu holds the four filters only; count of those set; Escape closes | more filters test | caught |
  | Key bottom left | key test | caught |

- Settled decisions: from the spec.
- Known limitations: below about 1730px the controls wrap to a second
  row; the warning still takes a row until the next change.

## Review, round 1

**Verdict — changes required (map-controls-1, round 1 of 3).**

- **MC-001 (confirmed regression).** `src/bike_safety_ca/report/movement_map.html:27,86–89` opens More filters beyond the viewport. In Chromium the wide-screen popover anchored at x=578 and ended at x=928 in a 761px viewport. At 320px, opening the in-place menu widened the page to 389px. Keep the wide-screen popover within the viewport, and let the narrow-screen menu and its fields shrink or wrap.
- **MC-002 (confirmed regression).** `src/bike_safety_ca/report/movement_map.html:710` redirects Escape to More filters even after keyboard focus has moved out of it. I opened More filters, tabbed through the controls to Search, typed Elm, and pressed Escape in Chromium. Search closed its suggestions, then focus jumped to More filters. Keep focus in Search when Escape starts there. Return it to the trigger when the reader closes the menu from inside.
- **MC-003 (confirmed regression).** `src/bike_safety_ca/report/movement_map.html:925,985–994` moves the key to the left, but framing still calculates its horizontal cost from the map's right edge and allows padding only on the right or bottom. At 1784×950 in Chromium, fitting two synthetic risky corners north–south reserved 296px along the entire bottom and opened at zoom 13. With the same key placed on the right, the framing reserved 266px on the right and 33px at the bottom and opened at zoom 13.5. Reserve space on the side where the key actually sits, so the visible part of the map stays usable.
- **MC-004 (confirmed).** `src/bike_safety_ca/report/movement_map.html:24,131` visually clips the backing Show select but leaves it exposed to assistive technology. Chromium's accessibility tree contains both the “Show” button group and a separate “Show” combobox. The select is skipped by Tab. Hide the backing control from assistive technology as well so the buttons are the only exposed view switch.

All 321 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. The findings were reproduced in Chromium with a synthetic map and networking disabled. The visible buttons correctly switched among all three views in the same checks.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/map-controls-r2/`. Expires (UTC): `2026-12-07T19:29:20Z`.

- **MC-001.** Opened as a pop-up, the menu is shifted left by however far
  it would pass the window's right edge less 8px (never past its own left
  edge less 8px), and is at most the window's width less 16px. Its field
  rows wrap and its selects may shrink, for the narrow in-place menu.
  Not checked at 320 or 761px here (no resized browser available):
  please recheck those.
- **MC-002.** Escape closes the menu wherever it is pressed, but returns
  focus to its button only if focus was inside `#more`. Test: from
  Search the focus stays; from a field in the menu it goes to the button.
- **MC-003.** `clear` returns `{tl, br}` for Leaflet's paddingTopLeft and
  paddingBottomRight. Each of the key and the credits is measured from
  the side its middle is on and cleared from that side or from below,
  whichever costs less of the map. Test: a 240px key on the left gives
  266px top-left padding; the credits 36px below. The existing framing
  test (key on the right) is unchanged; the print case now returns
  24px all round in the new shape.
- **MC-004.** The Show menu's label is `aria-hidden`; the select stays
  out of the tab order. Test: the markup.
- `make check`: passed.

## Review, round 2

**Verdict — changes required (map-controls-1, round 2 of 3).**

- **MC-001 (confirmed, partially resolved).** Opening More filters now fits at 320px and 761px, and the narrow menu no longer widens the page. `src/bike_safety_ca/report/movement_map.html:710–711` only measures the popover on click. With the menu open at 1600px, I narrowed the Chromium viewport to 761px. The menu stayed open and reached x=831, creating 70px of horizontal overflow. Opening it at that width from a closed state reaches only x=753. Update its positioning when the viewport changes while it is open.
- **MC-002, MC-003 and MC-004 resolved.** Chromium Tab and Escape events kept focus in Search or returned it to More filters from a field inside the menu. The left-side key reserved 266px on the left and opened the same synthetic risky view at zoom 13.5, matching the corresponding right-side framing. The accessibility tree exposed one “Show” group with three buttons.

All 323 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. The browser checks used an offline synthetic map.

## Handoff, round 3

Snapshot: `/tmp/bsc-review/map-controls-r3/`. Expires (UTC): `2026-12-07T19:34:45Z`.

- **MC-001.** The placement is now `placeMore`, run when the menu opens
  and on every window `resize`. It clears the shift first, does nothing
  while the menu is closed or is the narrow in-place menu, and otherwise
  shifts it left by however far it passes the right edge less 8px. Test:
  the page listens for resize with it. Please recheck 1600px → 761px with
  the menu open.
- `make check`: passed.

## Review, round 3

**Verdict — changes required (map-controls-1, round 3 of 3).**

- **MC-001 (confirmed, partially resolved).** With More filters open in Chromium, resizing 1600px → 761px → 1600px now keeps the popover inside the viewport. Resizing 320px → 761px → 320px with the mobile panel and menu open also worked. `src/bike_safety_ca/report/movement_map.html:711–714` now repositions on resize and toggle, but it misses the reflow when `head` changes the button's label. At 1328px on the synthetic map, I opened More filters and clicked School commute hours only. The label became “More filters (1),” the button wrapped from x=1214 to x=16, and the menu retained its −146px offset. Its left edge moved to x=−130, clipping the controls. Reposition after filter changes that move the trigger while the popover stays open.
- **MC-002, MC-003 and MC-004 remain resolved.** The focus and framing checks still passed, and the backing select stayed out of Chromium's accessibility tree.

All 324 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. I confirmed the reflow with a real pointer click in Chromium on an offline synthetic map. This was the last round of the loop.

## Loop 2 (map-controls-2), started by Geoff after loop 1 closed

Implementer `bsc-implementer` (pane `wF:p1`); three rounds, 60 minutes.

### Handoff, round 1

Snapshot: `/tmp/bsc-review/map-controls-2-r1/`. Expires (UTC): `2026-12-07T19:50:00Z`.

- **MC-001 (from loop 1, round 3).** When the More filters label changes
  (a count appears, changes or goes), `placeMore` runs again, so a menu
  carried to another row by the wider button is placed afresh from its
  new spot. `placeMore` is now a function declaration, as `head` can
  run before the line that defines it. Test: setting two of the menu's
  filters places it twice; a year, which leaves the label alone, does not.
  Please recheck the 1328px case.
- `make check`: passed.

## Review, map-controls-2 round 1

**Verdict — accepted (map-controls-2, round 1 of 3).**

- **MC-001 resolved.** At 1328px in Chromium, selecting School commute hours still moves the trigger from x=1214 to x=16. The open menu now follows it and stays wholly inside the viewport. Selecting the second filter updates the count to two. Reset moves the trigger back and repositions the menu without closing it. The earlier open-menu resize sequences between 1600px and 761px and between 320px and 761px still fit.

All 325 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. The browser checks used real pointer events on an offline synthetic map. No blocking findings remain.
