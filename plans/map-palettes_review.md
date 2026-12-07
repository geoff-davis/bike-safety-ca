# Review: map-palettes

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `bff24bf` (branch map-render, PR #145, not yet merged); snapshot: `/tmp/bsc-review/map-palettes-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-palettes-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-07T18:06:14Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior (redesign spec v2, section 6, crash map only):
  - Risky intersections: one blue ramp, `#c3d6ee` at half a crash to
    `#163e7a` at the city's most (was yellow to dark red). Corners
    outside the list: white 1.2px edge. Listed corners: ink `#14202b`
    1.8px edge and a number. On a circle of 15px or more the number is
    inside, white on a dark fill and ink on a light one (by luminance).
    Otherwise it is in an ink pill (white, 13px) joined to the circle by
    a 1px leader, at the first of eight directions (east first, then
    anticlockwise) and three gaps (6, 14, 24px) where the pill covers no
    circle of the view and no label already placed; if none is clear, to
    the right. Corners within 9 by 8 px still share one pill ("3, 14").
    Key: three sample sizes (was up to four), "Outlined and numbered: the
    top N".
  - Unusual corners: `#54278f` (very unlikely to be chance) and
    `#bcb4dd`, white 1.8px edge, radius at least 13.5px (up to 24) so
    two digits fit inside; the number is always inside, coloured by the
    fill. Underneath, one faint grey dot (`#6b7780`, 38%) for each place
    a recorded crash is drawn, not clickable. Key gains that dot; its
    sample circles are drawn at half size.
  - The model's circles move to their own pane (z 440) above the city
    veil (420) and below the crashes (450), so they are never faded.
  - Recorded crashes: complaint of pain and no injury dots get a darker
    edge of their own colour; others white. Single crash dots are 4.5px
    at every zoom (2.6px at city zoom before).
- Changed areas: `report/movement_map.html`; `tests/test_movement_page.py`
  (the stand-in's markers gain `getRadius`, as Leaflet's have).
- Changed expected values, and why: the unusual circles' radii (16 and
  8 become 24 and 13.5: the spec's floor); the numbering test now checks
  inside or pill and the text instead of the old anchor offsets; the
  risk key's wording.
- Verification:
  - `make check` | worktree, staged | 1103 passed | none | bsc-implementer.
  - Outside the snapshot, on a real city's map in Chromium: no pill over
    a circle or another pill at two zooms (19 labels for the top 20);
    unusual view all numbers inside.
- Condition inventory:

  | Condition | Test | Result |
  | --- | --- | --- |
  | Pill avoids a circle to the east and the other pill; leaders drawn | pill test | caught |
  | Ramp ends, edges by rank, white number on dark | colours test | caught |
  | Purples, white edge, context dots one per place, not clickable | colours test | caught |
  | Pale severities' darker edge, 4.5px dots | pale dots test | caught |
  | Inside vs pill by radius, shared pill for near corners | numbering test | caught |

- Settled decisions: colours and sizes from the spec. The toolbar, side
  panel tables and "filters do not apply" sentence come in a later change.
- Known limitations: a larger click area for small dots (spec) is not in
  this change: Leaflet's SVG circles have no hit tolerance.

## Review, round 1

**Verdict — changes required (map-palettes-1, round 1 of 3).**

- **MP-001 (confirmed).** `src/bike_safety_ca/report/movement_map.html:514` parses decimal digit runs before checking for hex colours. For the dark unusual-corner fill `#54278f`, this produces one component and makes the luminance calculation return `NaN`. Chromium rendered an isolated purple corner's number in ink `#14202b`, about 1.84:1 contrast over the fill at its configured opacity on the map ground. Parse the hex colours as three components so dark purple gets white and light purple gets ink.
- **MP-002 (confirmed).** `src/bike_safety_ca/report/movement_map.html:526–536,653` applies the risk view's proximity grouping to unusual corners. In Chromium at zoom 14, two distinct unusual corners about 5px apart horizontally and 4px vertically produced one external “2, 3” pill and neither circle had an inside number. The handoff calls for an inside number on each listed unusual corner. Keep the shared pill behaviour in the risk view and render the unusual numbers at their own circles.
- **MP-003 (confirmed).** `src/bike_safety_ca/report/movement_map.html:538–542` stops a diagonal leader at the projection of the pill's box. The line generally reaches the box farther along the ray. I blocked the east position with a synthetic unlisted circle so the risk label “3, 14” went northeast. In Chromium the leader ended 6px before even the pill's rectangular bounds. End the leader at the pill itself so it joins the circle and the label in diagonal placements too.

All 314 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. The three findings were reproduced independently in Chromium on an offline map with synthetic inputs.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/map-palettes-r2/`. Expires (UTC): `2026-12-07T18:10:39Z`.

- **MP-001.** `onFill` reads a six-digit hex colour as three components
  before trying `rgb()` digits. Test: the dark purple's number is white,
  the light purple's ink.
- **MP-002.** `numbers` takes `share`: true for the risky intersections,
  false for the unusual corners, which each keep their own number inside.
  Test: two unusual corners 5px apart, both numbers inside.
- **MP-003.** The leader runs from the circle's edge to the pill's centre;
  the pill is drawn after it, so it covers the rest and the line meets
  the pill in every direction. Test: each leader's end lies within its
  pill, with one placement diagonal.
- `make check`: passed.

## Review, round 2

**Verdict — changes required (map-palettes-1, round 2 of 3).**

- **MP-004 (confirmed regression).** `src/bike_safety_ca/report/movement_map.html:528,534–536,654` now centres every unusual label without checking if the digits collide. In Chromium at zoom 14, distinct synthetic corners at (34.05, −118.06000) and (34.05007, −118.05982) have centres 2px apart horizontally and 1px vertically. Their digit boxes overlap by 4.7×13px. The screenshot shows the dark “2” over the white “3” on the pale circle, so a reader can only make out the “2.” Before this change the close numbers were readable together. Keep the individual numbers readable at this zoom, for example by placing each on an exposed part of its circle when the centred positions overlap.
- **MP-001, MP-002 and MP-003.** Chromium confirmed white on dark purple and ink on light purple, individual inside labels instead of an unusual-corner pill, and the diagonal risk leader reaching the middle of its pill. MP-004 covers the remaining legibility regression from the inside-label change.

All 315 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. I reproduced the visual cases in Chromium with synthetic inputs and networking disabled.

## Handoff, round 3

Snapshot: `/tmp/bsc-review/map-palettes-r3/`. Expires (UTC): `2026-12-07T18:16:54Z`.

- **MP-004.** A number goes inside its circle only if its digits' box
  (measured width plus 4px, 16px tall) covers no number already placed;
  the list's order decides, so the first of two close corners keeps its
  number inside and the second's goes in a pill beside its circle. Pills
  never cover a number (inside or pill); among the places that cover no
  number they take the first that covers no circle, else the one that
  covers the fewest; only if every place covers a number does a pill go
  to the right. Labels inside are placed before pills, so the layer's
  order is no longer the list's: the numbering test now compares the
  sorted numbers, and says why.
- Test: of two unusual corners 5px apart, 1 inside (white on dark),
  2 in a pill; a third far away inside in ink on light purple.
- Outside the snapshot, a real city's map in Chromium, zooms 13 to 16,
  both views: no label's text box overlaps another's.
- `make check`: passed.

## Review, round 3

**Verdict — changes required (map-palettes-1, round 3 of 3).**

- **MP-004 (confirmed, partially resolved).** The two numerals from round 2 no longer overlap. A case in the ranking's actual descending order still obscures which number belongs to which circle. At zoom 14, put dark rank 2 with 1.2 extra crashes at (34.05, −118.06000) and pale rank 3 with 0.3 extra crashes at (34.05007, −118.05982), with a separate rank 1 at 2.0 extra crashes. The pale circle draws last and covers rank 2's centre (`src/bike_safety_ca/report/movement_map.html:578`). The inside placement still uses rank 2's own fill for the white text (`movement_map.html:537–540`). Chromium shows that white “2” inside rank 3's pale circle at 2.11:1 contrast, while “3” sits in a pill beside it. Inside placement needs to account for which fill remains visible under the digits.
- **MP-002 (reopened).** The new collision fallback routes an unusual number to the external pill at `movement_map.html:540–550`. Round 1's handoff calls for the unusual numbers inside their circles. The same two-corner case reproduces the departure. In this case the larger circle has exposed purple around the smaller one, so placement can account for the space inside the visible parts of the circles. Any change to the inside-label requirement needs an explicit decision.
- **MP-001 and MP-003 remain resolved.** Chromium confirmed white on an isolated dark circle, ink on an isolated pale circle, and the diagonal risk leader meeting its pill.

All 315 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. The visual cases used offline synthetic maps. This is the last round of the loop.

## Loop 2

- Loop ID: `map-palettes-2`, round 1 of at most 3. Expires (UTC): `2026-12-07T18:24:01Z`.
- Snapshot: `/tmp/bsc-review/map-palettes-2-r1/`.
- Decision from the user (2026-12-07), on MP-002 and MP-004: a corner's
  number goes on a part of its own circle that is still showing; only if
  no part has room does it go in a pill beside the circle.

## Handoff, loop 2 round 1

- **MP-004 and MP-002.** `insideSpot` tries the centre, then half and a
  third of the radius out in eight directions. A place is taken only if
  the digits' box lies wholly on the corner's own circle, touches none of
  the circles drawn after it (over it), and covers no number placed.
  The number is coloured by its own fill, which is the fill under it. A
  circle with no such place gets a pill (the user's decision). This
  applies to both views.
- Tests, parametrized on MP-004's coordinates: 12px apart, the 2 sits on
  its circle's visible part, clear of circle 3, in white; 2px apart, only
  a 7px sliver of circle 2 shows (radius 18.6 against 13.5, offset
  1.8px), so the 2 is in a pill. Both: 1 white, 3 ink, inside.
- Outside the snapshot, a real city's map in Chromium, zooms 13 to 16,
  both views: no label's text overlaps another's; all unusual numbers
  inside.
- `make check`: passed.

## Review, loop 2 round 1

**Verdict — changes required (map-palettes-2, round 1 of 3).**

- **MP-002 (confirmed, partially resolved).** `src/bike_safety_ca/report/movement_map.html:540–546` tries the centre and offsets of only 0.5 and 0.33 times the radius before using a pill. In offline Chromium at zoom 14, a dark rank 1 with 2.0 extra crashes at (34.05, −118.06000) and a pale rank 2 with 0.3 extra crashes at (34.05, −118.05957) appear 5px apart. Rank 1 gets a pill. Its full measured label box, including the placement padding, fits centred 16px west of its centre. Using the rendered SVG radii and strokes, that box is 0.22px inside the dark fill and 0.67px clear of the pale outline. This is room for an inside number under the user's fallback decision. Check the exposed area farther out before using a pill.
- **MP-004 resolved for the prior contrast and overlap cases.** At the original coordinates the white number moves to a legible pill and the pale circle has its own ink number. With more space between those two corners, Chromium keeps the white number inside the dark circle and clear of the pale one.

All 316 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors.

## Handoff, loop 2 round 2

Snapshot: `/tmp/bsc-review/map-palettes-2-r2/`. Expires (UTC): `2026-12-07T18:33:08Z`.

- **MP-002 (fallback).** `insideSpot` now searches outward from the
  centre in half-pixel steps, in sixteen directions, up to the radius,
  and takes the nearest place that fits. A place fits if the digits' box
  lies within the corner's fill (radius less half its 1.8px edge) and
  clears each circle drawn over it out to that circle's radius plus half
  its edge, and covers no number placed.
- Test: your case at 5px with the dark circle at 24px (the stand-in's
  wider fallback font leaves about 0.7px of room) now puts the 2 inside,
  white, clear of circle 3; the 12px and 2px cases are unchanged.
- `make check`: passed.

## Review, loop 2 round 2

**Verdict — changes required (map-palettes-2, round 2 of 3).**

- **MP-002 (confirmed, partially resolved).** The previous 5px case now keeps the number inside. The 16 directions in `src/bike_safety_ca/report/movement_map.html:542–545` still miss usable space between two circles drawn over the dark circle. Reproduced in Chromium at zoom 14 with dark rank 1 at (34.050000, −118.060000), 2.0 extra crashes, pale rank 2 at (34.051209, −118.061545), 1.13 extra crashes, and pale rank 3 at (34.049004, −118.058455), 1.0 extra crashes. Rank 1 gets a pill. Its full padded label box fits 6.5px left and 10.25px down from its centre. With the rendered SVG radii and strokes, the box is 1.30px inside its own fill, at least 1.17px clear of the other outlines, and clear of both other labels. Search across the exposed two-dimensional area before falling back to a pill.
- **MP-004 remains resolved.** Chromium still shows distinct labels and correct contrast in the original close-corner case.

All 317 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. The visual checks used offline synthetic maps.

## Handoff, loop 2 round 3

Snapshot: `/tmp/bsc-review/map-palettes-2-r3/`. Expires (UTC): `2026-12-07T18:39:11Z`.

- **MP-002 (clear patch between directions).** `insideSpot` no longer
  samples directions. It tries every offset on a half-pixel grid within
  the circle (`OFFSETS`, out to 40px, sorted nearest first, made once),
  and takes the first whose box lies within its own fill, clears the
  circles drawn over it (radius plus half the edge) and covers no number
  placed. Only circles and numbers that could reach the circle are
  tested.
- Test: your three-circle case. The stand-in's degrees are not
  Mercator, so the corners sit at the pixel offsets real zoom 14 gives
  them (about 18px left and 17 up; 18 right and 15.5 down). The 1 is
  inside, white, touching neither pale circle. It fails on the round 2
  code (checked).
- Outside the snapshot, a real city's map in Chromium: both views, zooms
  13 to 16, no label's text overlaps another's; relabelling on a zoom
  takes about 20 ms.
- `make check`: passed.

## Review, loop 2 round 3

**Verdict — accepted (map-palettes-2, round 3 of 3).**

- **MP-002 resolved.** Chromium reran the exact synthetic three-circle case at zoom 14. The white rank 1 number is inside the exposed dark fill, and its rendered text clears both pale outlines by at least 2.2px. The earlier 5px case still keeps both digits inside their circles.
- **MP-004 remains resolved.** The original close-corner case still gives the mostly obscured dark circle a separate pill and the pale circle an ink number inside. Across all three cases, the rendered numerals were distinct and each inside numeral cleared the circles drawn over its own.

All 318 focused tests across the movement page, report, report ranking and CLI suites passed with warnings treated as errors. The Chromium checks used offline synthetic maps. No blocking findings remain.
