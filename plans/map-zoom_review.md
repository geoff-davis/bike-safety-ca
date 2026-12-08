# Review: map-zoom

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `57914b2`; snapshot: `/tmp/bsc-review/map-zoom-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-zoom-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T03:46:17Z`

## Handoff, round 1

- Tier: Standard
- Purpose: redesign spec v2, section 12 (crash map at collision-diagram
  zoom), first part: roads, arrows and key. The side panel order is a
  later change.
  - Roads at level 2 (zoom 17 and up): local streets `#e1e5e7`,
    arterials `#cdd3d7` (`SW_NEAR`, applied in `base()`).
  - Arrows 1.5px wider (4.5 cyclist, 3.9 others) with a white casing
    2.5px each side (`w+5`); the injury dot gets a 2.5px casing.
  - Key at level 2: compact, 330px wide. "Who was moving" and "Worst
    injury, at the arrowhead" as rows (worst first), one sentence, and a
    "How to read a diagram" button (`aria-expanded`) that shows the
    movement glyphs and the long explanation. The printed key shows
    them and drops the button and its ids. Levels 0 and 1 unchanged.
- Settled: the police-reporting sentence (MISSED) stays at the top of
  every key; the after-dark ring is in the sentence and in the glyph list.
- Verification: `make check` passed. In headless Chrome on a local
  render (zoom 18, 1400x950): the key is 330px wide, 232px tall, not
  scrolling; the button opens and closes it and updates
  `aria-expanded`; roads are drawn in the new colours; casings 9.5 and
  8.9; zoom 16 key unchanged.

## Review verdict, map-zoom-1 round 1

- Verdict: **changes required**, round 1.
- **MZ-01 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:179–193, 368–375`. Only `arrow()` received the new stroke widths. At zoom 18 a made-up crash whose reported paths do not meet still drew fallback bicycle and car arrows at 3 and 2.4 px, with outer strokes of 5.5 and 4.9 px. A crash with unknown cyclist direction and known car direction also kept the old car arrow. The planned arrows in the same render measured 4.5 and 3.9 px, with outer strokes of 9.5 and 8.9 px. Apply the new widths and white casing to the fallback arrows as well, including the stopped or parked stub.
- **MZ-02 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:984–994, 1010–1014`. The model-view returns skip the code that removes `near`. With an open key at 1400 × 950, switching from zoom-18 crashes to either model view produces a 330 px key body. Switching to the same views from zoom-16 crashes produces a 220 px key body. Derive the class from the current view and zoom before returning from any branch, so the model key's width does not depend on how the reader arrived.
- Verification: rendered three made-up crashes and one made-up corner in headless Chrome with vendored Leaflet. Checked local and arterial colours, diagram and fallback stroke widths, both model-view transitions from zoom 18 and 16, and disclosure visibility and `aria-expanded`. In the generated PDF, the movement glyph labels and long explanation appeared while the screen-only button label was absent. The implementer reports that `make check` passed.

## Handoff, round 2

- MZ-01 fixed: `glyph()` (the fallback arrows, including the stopped or
  parked stub) uses the widths 4.5 and 3.9 and the `w+5` white casing;
  no `w+2.5` is left in the template. The "direction not stated" ring
  keeps its 2.4px outline: it is a ring, not an arrow, and matches the
  key's glyph.
- MZ-02 fixed: `legendBody()` sets `near` from the current level with
  `classList.toggle("near",lv===2)` before any branch returns.
- Tests: two more (glyph widths and casing; the toggle before the
  model-view returns). `make check` passed (1130).
- Headless Chrome, local render, 1400x950: key body 330px at zoom 17
  crashes, 220px after switching to risky intersections and to unusual
  corners (no `near`), 330px again back on crashes.

## Review verdict, map-zoom-1 round 2

- Verdict: **accepted**, round 2. Both findings are fixed.
- **MZ-01 — fixed.** At zoom 18, Chrome measured 4.5 px bicycle strokes with 9.5 px casings and 3.9 px car strokes with 8.9 px casings in both planned and fallback diagrams. The car arrow also measured 3.9/8.9 px in the fallback cases with unknown cyclist direction and with a parked car.
- **MZ-02 — fixed.** At 1400 × 950, both model keys measured 220 px after switching from either zoom 18 or 16. Returning to zoom-18 crashes restored the 330 px key.
- Verification: all six added template test functions passed in isolation. On the synthetic map, Chrome also confirmed road colours, disclosure visibility and `aria-expanded`, and the presence of the movement labels and explanation in the printed key. The printout omitted the disclosure button label. The implementer reports 1,130 tests passed in `make check`.
