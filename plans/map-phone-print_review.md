# Review: map-phone-print

## Current state

- Status: ready for reviewer
- Next action: accepted in round 1; commit and open the PR
- Base commit: `d76947f`; snapshot: `/tmp/bsc-review/map-phone-print-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-phone-print-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer`
  (Claude), pane `wF:p1`, worktree `../bike-safety-ca-phprint`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 60 minutes after the request is sent

## Handoff, round 1

- Tier: Small
- Intended behavior: printing the crash map from the phone layout gives
  the same first sheet as from a desktop. Before: a pale box over the
  sheet's top-left (the city line's fade), dots above the map's frame
  and the scale bar under the foot.
- Cause: Leaflet sets `position:relative` on the map only when it
  starts `static`. In the phone layout `#map` starts `absolute`
  (the bottom sheet's CSS), so Leaflet sets nothing; on paper the phone
  rules are off (`@media screen`, `:not(.printing)`), `#map` was
  `static`, and its panes and controls were placed against `main`.
  A probe at `beforeprint` showed no inline position and computed
  `static`. The same would happen on screen when a phone page is
  turned wider than 480 px.
- Change: the base `#map` rule gets `position:relative`. The phone
  rule (`body:not(.printing) #map{position:absolute;...}`) is more
  specific and still wins on a phone; on a desktop Leaflet's inline
  `relative` was already there.
- Changed areas: `movement_map.html` (one CSS rule);
  `tests/test_movement_page.py` (a pinned-string test with the
  reason; the page can't hold a CSS comment, as `/*` marks its
  placeholders).
- Verification: `make check` | staged | 1164 passed | slow skipped |
  bsc-implementer. Headless Chrome PDFs of a local Los Altos render:
  a copy with the phone breakpoint at 520 px, window 500 x 844 (Chrome's
  narrowest): page 1 now matches the desktop sheet, scale in the map's
  corner. Desktop 1400 x 900: city view 4 pages, Risky 2, unchanged.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review verdict, map-phone-print-1 round 1

**Accepted.** No blocking findings.

Native Chrome PDFs from synthetic records used the actual phone breakpoint. At 390 px (city zoom) and 320 px (diagram zoom), the map started and returned to absolute positioning on screen. During printing and after widening to 900 px, the map became relative, and both the Leaflet layers and controls stayed anchored to it. The scale printed at the same vertical positions as the desktop control, with the key, five patterns and footer on page 1 and sources opening page 2. A comparison fixture with the prior CSS reproduced the lost anchor and misplaced scale. The implementer reported `make check` passing.
