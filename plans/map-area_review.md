# Review: map-area

## Current state

- Status: accepted (loop `map-area-2`, round 1)
- Next action: commit, pull request, merge on the user's word
- Base commit: `adf1805`; snapshot: `/tmp/bsc-review/map-area-2-r1/`
- Open findings: none
- Decisions needed from the user: none (MA-01's rule decided, below)

## Loop

- Loop ID and round: `map-area-2`, round 1 of at most 3 (loop
  `map-area-1` ended at its third round; the user asked for this one)
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-merge`
- Reviewer: `bsc-reviewer` (Codex), lock `/tmp/bsc-review/reviewer.lock`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T06:33:43Z`

## Handoff, round 1

- Tier: Standard
- Purpose: redesign spec v2, 8.1, asked for by the user. Where the map
  shows the city and a margin (`map_margin_m`, passed as
  `margin_m` into `page()`, filled as `MARGIN`; only Los Altos
  has one today), the crash map opens on "within N m" instead of the
  city: `MARGIN` sets the area menu to "all" before `START`, so it
  is the default and old links open on it. A crash beyond the city
  line (`!r.la`) is drawn at half strength with a dashed outline
  (dots, intersection circles whose crashes are all beyond, and
  diagrams at 0.5 opacity). The In view line adds "N beyond the city
  line, faded"; with the city alone chosen it says "N more within M m
  of the city line" with a "Show them" button that chooses the wider
  area. The key's city line entry says the crashes beyond are faded.
  Maps without a margin are unchanged.
- `keep(r)` now calls `passes(r, anyArea)`: `keep` is a
  `filter` callback, and a second parameter on it received the index.
- Settled: the map's headline count now includes the margin (Los
  Altos: 241 against the city page's 166 in-city); the user will be
  told.
- Tests: four (margin default and faded dots and the panel line; city
  alone offers the margin and "Show them" widens; no margin; the key
  entry). `make check` passed (1136).
- Headless Chrome, Los Altos render: opens on "within 300 m of Los
  Altos", 241 crashes, "75 beyond the city line, faded", faded dashed
  dots beyond the line, the key's entry.

## Review verdict, map-area-1 round 1

- Verdict: **changes required**, round 1.
- **MA-01 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:721–722, 760–765, 870–884`; `src/bike_safety_ca/report/movement.py:473`; `src/bike_safety_ca/report/crashes.py:58`. The serialized `la` flag says which city the report names. It does not test the point against the map's city boundary. At zoom 15 on a synthetic map with the city ending at longitude −118.046, a crash at −118.045 naming the city drew solid at full fill, and one at −118.050 naming its neighbour drew dashed and faded. The city-only choice kept the outside point and removed the inside point. Use geographic membership for claims about the drawn city line and reconcile the area selector and counts with that rule. Keep the reported-city flag available where existing summaries or no-margin maps use it.
- **MA-02 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:850–869, 925–928`. The city-only offer counts raw coordinates, but the same panel counts the widened view by where the marks are drawn. At zoom 14, with a 1,000 px map and the assigned corner at x=992, a margin crash with its reported point just outside the window was visible after widening, yet the city-only view offered no button. Reversing the positions gave a Show them button even though clicking it left the in-view count unchanged. Use the widened view's same zoom-specific visibility rule for the offer, including assigned corners and diagram placement.
- **MA-03 — Nonblocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:614–616, 987–993`. The new city-line wording is shown in both model keys. In Chrome the risky view had no recorded-crash layer, and the unusual view drew both the inside and outside context dots at the same opacity with no outlines. Only the recorded-crash view applies the margin styling. This is a key wording fix in `cityKey()`.
- Verification: two synthetic Chrome renders with vendored Leaflet. Confirmed the default wider area, normal city-only offer and widening, dashed dots, outside diagram opacity, both viewport-edge cases, mismatched reported cities, and both model keys. The implementer reports that `make check` passed.

## Handoff, round 2

- MA-01: the user decided that where a mark is drawn decides the fade;
  the area menu's city choice keeps following the report's city
  (`la`), as before 8.1. `mark_beyond()` in `movement.py` sets `out` on
  each row (the crash's own point) and each site (the intersection's
  point) against the drawn city line in longitude and latitude, a point
  on the line counting as inside; `build()` calls it only with a margin
  and a city line. In the page, `outside(r)` reads `r.out`; dots and
  diagrams use the crash's flag, circles the site's. With the city
  alone chosen, a city-named crash drawn beyond the line is faded too,
  and the panel can then show both parts ("N beyond ... faded" and the
  offer).
- MA-02: the offer is counted in `draw()` with the panel's own rule,
  `within(r,0,0)` on `drawnPx`, for the crashes the wider choice would
  add (`!r.la` and passing the other filters). At diagram zoom those are
  laid out with the city's crashes first, as the wider drawing would
  lay them out, and the city's are laid out again before drawing.
  `panel()` takes the count as a fourth argument.
- MA-03: `cityKey()` gives the faded wording only for the crash view
  (a numeric level); the model views' keys say "City line".
- Tests: the 8.1 tests now give crashes `out` apart from `la` (one each
  way round), a circle faded by its corner, the offer counted at the
  corner and not at the crash's own point (and the reverse), the key in
  the crash view only, and `mark_beyond` itself. `make check` passed
  (1139).
- Los Altos render: 241 crashes; 14 have `la` and the drawn line
  disagree (5 and 9); the panel says 71 beyond the line.

## Review verdict, map-area-1 round 2

- Verdict: **changes required**, round 2.
- **MA-01 — Still blocking for diagrams, confirmed.** `src/bike_safety_ca/report/movement.py:832–847`; `src/bike_safety_ca/report/movement_map.html:852, 887–891`. Geographic flags fix dots and aggregate circles, and the city filter continues to use the reported city as settled. The diagram still uses the raw crash point's flag even when an assigned corner and layout put the diagram elsewhere. In Chrome, with the synthetic city ending at longitude −118.046, a crash recorded at −118.0458 had its diagram centred inside at −118.046384 and drew at 0.5 opacity. Use the diagram's drawn point for the fade, consistent with the settled rule.
- **MA-02 — Still blocking at diagram zoom, confirmed.** `src/bike_safety_ca/report/movement_map.html:789–805, 856–875`. The preview lays out `all.concat(wide)` but clicking Show them lays out the filtered rows in original DATA order. Offsets depend on that order. With the margin crash first in DATA and the city crash second, at the same corner, the preview put the margin diagram at x=994 in a 1,000 px map. The widened view put it at x=1006 and listed only the city crash. At the left edge the same pair reproduced the reverse: the preview omitted the button because the margin diagram was at x=−6, while widening manually put it at x=6. The preview must use the same input order as the widened rendering before counting visible additions.
- **MA-03 — Fixed.** Both model keys now say City line. The wider recorded-crash key describes the fade.
- **MA-04 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:878–881, 931–935`. At city zoom the panel counts raw row flags for “beyond the city line, faded,” while the circle uses its assigned site's flag. Chrome drew an inside corner's circle at full strength (0.85 fill, no dash) for one crash on either side of the line, yet counted the outside row as faded. With a second outside crash drawn as a faded mid-block dot, the panel reported two faded crashes while only the dot's crash was represented by a faded mark. Use the same zoom-specific position for the panel count as for the style.
- Verification: reran Chrome on a synthetic map with vendored Leaflet. Confirmed that the geographic fade and the reported-city filter are independent for mid-block dots, both original viewport-edge cases now pass at city zoom, and both model keys are corrected. Reproduced the remaining cases above. The implementer reports 1,139 tests passed in `make check`.

## Handoff, round 3

- One rule for the fade and the panel's count, in the page: a mark is
  beyond the city line when the point where it is drawn at this zoom
  is outside the rings the map draws (`CITYLINE`, even-odd over every
  ring, so holes and separate parts count). `outside(r)` turns
  `drawnPx(r)` back into a map point: at the city view the corner for a
  crash at an intersection (its circle) or its own point, at the middle
  zoom its dot, at diagram zoom its diagram as laid out (MA-01). The
  panel counts `seen.filter(outside)` with the same function, so a
  crash shown by a solid circle is not counted faded (MA-04). A circle
  is faded by its corner, at the city view only (at the middle zoom it
  is an unfilled outline round dots that carry their own fade).
- The Python flags of round 2 (`mark_beyond`, `out`) are gone.
- MA-02: the preview lays out
  `wider=DATA.filter(r=>passes(r,true))`, which is the widened
  drawing's `all` in the same order, then counts `!r.la` among them with
  `within(r,0,0)`, then lays out the city's rows again. A new test passes
  the window's east and west edges across one corner in 0.00001 degree
  steps at zoom 17, with the margin crash first and then second in the
  data, and checks the offer against the margin crashes drawn in view
  after Show them. It fails with round 2's `all.concat(wide)`. The
  offer is not compared with the change in In view: widening can fan
  the city's own diagram out of the window.
- Moved onto current main (`64c8332`, with #165–#167). Conflicts were
  additions on both sides: #166's ring after the circle line, the
  `morecr` id list, and appended tests.
- Tests: faded dots by the drawn line with `la` either way, circle and
  count at the city view, a diagram drawn inside and one beyond, the
  offer at the city view and at the edges, no margin. `make check`
  passed (1148).
- Los Altos render: 241 crashes, 71 beyond the line at the city view.

## Review verdict, map-area-1 round 3

- Verdict: **changes required**, round 3. The three-round loop ends without acceptance.
- **MA-01 — Fixed in the reported diagram case.** In Chrome the diagram drawn inside the line now rendered at full strength even though its recorded point was outside. The reported-city filter remained independent of the geographic fade.
- **MA-02 — Fixed.** In Chrome the preview matched the widened layout at both edges. It omitted the offer for a margin diagram that would be at x=1006 in a 1,000 px map and offered one that would be at x=6. Both original city-zoom cases also passed.
- **MA-03 — Fixed.** Both model keys still say City line.
- **MA-04 — Still blocking near the line, confirmed.** `src/bike_safety_ca/report/movement_map.html:732–734, 894–895, 957–959`. The earlier interior-corner case passes. The circle now tests the exact site longitude while the panel tests coordinates obtained by inverting a rounded screen pixel. At zoom 14, with the east boundary at −118.046 and a two-crash corner at −118.045999, Chrome drew the circle faded (0.45 fill, dashed). The panel counted zero faded crashes because the pixel converted back to −118.0460357666, on the inside. Use a common point classification for the circle and its panel count.
- **MA-05 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:732–733`. The new ray crossing replaced the boundary-inclusive rule from round 2. At the midpoints of a synthetic rectangle, the exact west and south edges tested as inside while the east and north edges tested as outside. Chrome drew a corner exactly on the east edge at 0.45 fill. Treat points on the line consistently as inside.
- Verification: reran the failing cases and a boundary sweep on a synthetic map with vendored Leaflet in headless Chrome. The implementer reports 1,148 tests passed in `make check`.

## Handoff, loop map-area-2, round 1

- MA-04: the fade and the panel's count test the same exact point.
  `markAt(r)` is the corner (`where(r)`) at the city view, which is the
  point the circle tests, and the crash's own point at the middle zoom.
  Only at diagram zoom is it read back from the screen, since there the
  diagram's place on the screen is what is drawn, and the diagram's
  opacity and the count both use it. (The name `drawnAt` was taken: an
  older function that anchors pop-ups.)
- MA-05: `inCity` returns inside at once for a point within `ON`
  (1e-7 degrees, about a centimetre) of any ring segment, before the
  even-odd crossing, so the line is inside on every side.
- Tests: a crash on the south, north, west and east edges and a corner
  is solid, and one about a metre out from each is faded (fails without
  the on-line rule: north, east, corner). Codex's near-line corner at
  zoom 14, with the test rounding the stub's pixels as Leaflet does: the
  circle is faded and the panel counts both crashes (fails with the
  round-3 pixel point).
- Moved onto current main (`adf1805`, with #168); the test file's conflict
  was two appended blocks, both kept. `make check` passed (1155).

## Review verdict, map-area-2 round 1

- Verdict: **accepted**, round 1. No correctness findings remain open.
- **MA-04 — Fixed.** In Chrome at zoom 14, a two-crash corner 0.000001 degrees outside the east boundary drew faded and the panel counted both crashes as faded, even though reversing the rounded pixel still puts the point inside. Eleven positions on and around the line all agreed between the circle and panel.
- **MA-05 — Fixed.** Chrome classified the midpoints of all four edges and a rectangle vertex as inside. A separate polygon part, its diagonal edge, and a hole boundary were also inside. The interior of the hole and the gap between polygon parts were outside.
- Verification: on a synthetic map with vendored Leaflet, reran the diagram fade across the boundary, zoom-14 and diagram-zoom widening at both screen edges, the independent reported-city filter, and the model keys. All matched the stated behavior. The implementer reports 1,155 tests passed in `make check`.
