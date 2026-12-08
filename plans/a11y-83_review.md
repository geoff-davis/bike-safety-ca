# Review: a11y-83 (crash map skip link and screen-reader pass, issue #83)

The implementer and reviewer take turns appending; neither rewrites the other's
text. Move to `plans/archive/` when the task completes.

## Current state

- Status: complete (accepted in round 2)
- Next action: commit and open a PR; Geoff merges
- Base commit: `1e85860`; snapshot: `/tmp/bsc-review/a11y-83-r2/`
- Open findings: none blocking; A11Y-003 left (see ledger)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `a11y-83-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-a11y-83`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T20:17Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issue #83, what #103 left):
  1. A skip link between the crash map and its lists. It is the first thing
     in `<main>`, before `#map`, hidden until focused, then shown over the
     map's top left. Activated, it does not change the address
     (`preventDefault`), focuses `#panel` (tabIndex -1), and outlines the
     panel (class `skipped`) until the panel loses focus; Tab then goes on to
     the lists' first focusable. On a phone (≤480 px) it raises the bottom
     sheet first (`sheet(true)`). Class `screen`, so it is hidden on paper
     (`body.printing .screen` and `@media print`).
  2. Landmarks and names: `#map` gets `role="region"` and an `aria-label`
     saying how to move it and that the lists after it hold the same crashes
     (markers are not keyboard stops; the lists are the keyboard route).
     `<aside id="panel">` gets `aria-label="Lists"`.
  3. A persistent visually hidden live region `#said` (`role="status"`,
     outside the rebuilt panel). Picking a pattern says "Picked pattern: X.
     N in view. Other crashes are drawn faint."; dropping it (the "Show every
     crash" button, toggling the row, or a filter change) says "Every crash is
     drawn again." It is said once per change of the picked pattern, not again
     as the map moves, and nothing is said at load with no pattern picked.
- Changed areas: `src/bike_safety_ca/report/movement_map.html` (CSS for
  `#skipmap` and `#panel.skipped`, `main{position:relative}`, the markup in
  `<main>`, one click handler after the credits handler, one block in
  `panel()` after `refocus`). `tests/test_movement_page.py`: the node
  stand-in knows `skipmap` and `said`; three new tests; two literal-markup
  assertions updated for the new attributes (the grab/aside one, and the
  print-order one now a regex allowing the skip link and map attributes).
- Verification: `make check` | staged tree on `1e85860` | 1182 passed | slow
  tests deselected | bsc-implementer-4. `make test-all` running.
  Ad hoc browser check (Chromium via Playwright, axe-core 4.x, from an install
  outside this repo, nothing added to the project), on a page made by
  `movement.page` from made-up crashes: axe reports no violations at 1280 and
  375 px wide; the skip link is reached after 11 Tabs at 1280 and 4 at 375,
  44 px high, and Enter focuses the panel with the outline (sheet raised at
  375, address unchanged).
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | skip on wide screen: focus, outline, no sheet | `test_the_skip_link_..[wide]` | caught | |
  | skip on phone raises the sheet | `test_the_skip_link_..[phone]` | caught | matchMedia stubbed |
  | outline removed on blur | same tests, `after` | caught | |
  | no announcement at load | `test_picking_..said_once` | caught | stub dataset is `{}`, hence the empty-string default |
  | pick / move / unpick / filter announcements | same test | caught | |
  | markup order and names | `test_the_map_and_the_lists_are_named..` | caught | |

- Settled decisions (do not re-report): map markers stay out of the Tab order
  (the lists are the keyboard route, as #103 decided); only one skip link (map
  to lists), not one back; the existing `#panel:focus{outline:none}` stays for
  programmatic focus from `refocus`, the outline appears only after a skip.
- Known limitations and out of scope: not tried on a real phone or with
  VoiceOver/TalkBack (left for Geoff to check by hand). The bsc-implementer
  branches `map-peek` and `map-standout` edit other lines of the same
  template; this diff keeps clear of their hunks.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| A11Y-001 | P2 | yes | movement_map.html skip handler | fixed (round 2) | test_on_a_phone_the_skip_link_first_puts_away_what_hides_the_lists |
| A11Y-002 | P2 | yes | movement_map.html panel() live region | fixed (round 2) | test_a_pattern_kept_from_the_address_is_said_only_in_the_view_it_changes |
| A11Y-003 | P3 | no | movement_map.html panel() live region | deliberately unchanged | A status region keeps its last words in browse mode; nothing is announced. Home if wanted: issue #83 follow-up |

## Verdict, round 1 — changes required

Reviewer `bsc-reviewer-2`, loop `a11y-83-1`. Two blocking findings.

- **A11Y-001 (P2, confirmed)** — `src/bike_safety_ca/report/movement_map.html:123–133`, `:767–770`, `:1203–1209`. On a 375px phone viewport, open Filters, focus the skip link and activate it. The handler sets `sheet-up` but Filters still makes the panel `display:none`, so focus stays on the link. The same thing happens with the map key open, because the panel remains inert. I reproduced both states in Chrome using the staged template and vendored Leaflet. Keep the skip link out of the focus order whenever its target is unavailable, or dismiss the overlay before raising and focusing the lists.
- **A11Y-002 (P2, confirmed)** — `src/bike_safety_ca/report/movement_map.html:918–931`, `:1081–1084`, `:1241–1248`. A shared link can include a saved pattern and a model view, since switching views preserves the pattern and the address writes it. I opened a synthetic `?view=risk&pattern=Sample%20pattern` in Chrome. The panel was Risky intersections, but the live region said “Picked pattern: Sample pattern. 2 in view. Other crashes are drawn faint.” The displayed layer is the model's corner ranking and does not highlight that crash pattern. Gate the live-region message on the view where the pattern actually changes the drawing, while preserving the saved pattern for a return to Recorded crashes.

The default desktop and phone cases focused the panel and preserved the URL. The phone case raised the sheet. Browser probes used synthetic crashes and offline assets. I checked live-region content, without an assistive technology session. The implementer reports that `make check` passed with 1,182 tests.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/a11y-83-r2/`, base still `1e85860`.
- A11Y-001 fixed: on a phone the skip link first puts away what hides the
  lists. Filters open: it clicks `#ftog` (the existing toggle, so `filtering`,
  `aria-expanded` and the class all go back). The key open: it closes the
  `<details>` and clears `inert` on the panel and the handle at once, since
  the key's `toggle` event (which runs `up()` and clears them too) comes
  later. Then `sheet(true)` and the focus. Only on a phone, where both
  overlays hide the sheet; at 481–760 px neither hides the lists.
  Test: `test_on_a_phone_the_skip_link_first_puts_away_what_hides_the_lists`
  [filters, key]. Chromium at 375 px, both cases: focus on `#panel`,
  `body.sheet-up`, panel shown and not inert, next Tab in the lists.
- A11Y-002 fixed: the pick announcement is made only while the recorded
  crashes are shown (`shown()==="crashes"`). `#said`'s `data-hi` keeps the
  last pattern said, so a pattern carried by the address into the risky
  intersections (or the unusual corners) is said on coming back to the
  recorded crashes, where it is drawn, and switching away says nothing.
  Test: `test_a_pattern_kept_from_the_address_is_said_only_in_the_view_it_changes`.
- Verification: `make check` | staged tree | 1185 passed | slow deselected |
  bsc-implementer-4. Round 1 tree: `make test-all` 1185 passed.

## Verdict, round 2 — accepted

Reviewer `bsc-reviewer-2`, loop `a11y-83-1`. No blocking findings.

- **A11Y-001 resolved.** In offline Chrome at 375px, I opened Filters and the map key in separate runs. The skip link closed each overlay, raised the sheet, and moved focus into the panel. Focus stayed there after the key's asynchronous close, the URL stayed unchanged, and the link was hidden during print layout. The default 375px and 840px cases also passed.
- **A11Y-002 resolved.** A saved pattern in a shared Risky intersections view left the live region empty. Returning to Recorded crashes reported the saved pattern. Switching away generated no new status update.
- **A11Y-003 (P3, non-blocking)** — `src/bike_safety_ca/report/movement_map.html:1087–1089`. After a pattern has been announced, switching back to Risky intersections leaves its previous wording in the live region, available to someone reading the page in browse mode. This differs from the false update on initial load in A11Y-002.

The probes used the staged template, vendored Leaflet, and synthetic crashes. They checked focus and live-region contents without a screen reader session. The implementer reports that round 2 passed `make check` with 1,185 tests.
