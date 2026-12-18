# Review: line-thumb

## Current state

- Status: accepted in round 2
- Base commit: `d919fe25e1b115fc8bba9dbc5ab04ccf98f49733` (main); snapshot: `/tmp/bsc-review/line-thumb-r2/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `line-thumb-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-line-thumb`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T02:28Z`
- Follows loop `city-line-thumb-1` (three rounds, ended with CTM-04 open), restarted
  under the user's standing yes for report-work loops; that loop's record is below.

## Handoff, round 1

- Tree: `811c8b5bc77097be95f4317ed3753a643d95b211`
- Snapshot: `/tmp/bsc-review/line-thumb-r1/` (`staged.diff` against main, `tree/`)
- The same change as loop `city-line-thumb-1` round 3, now on main (PR #294 merged;
  main's map changes from #293 kept: one style conflict, both lines kept), plus:
- CTM-04: the names are tried at the line's points in the frame in turn (from the one
  about 0.36 of the frame's width from the middle, points at least 24 px apart, up to
  40), until every name wanted is placed whole on its side; failing that, at the point
  that placed the most. A name beside a slanting line has its near corner at its
  point (`tr`: a normal component past 0.2 puts that edge at the point), where before
  the middle of its edge was, which put a corner over the line on every diagonal.
- Chrome, synthetic maps at 480 x 360 (main's template): a diagonal line through the
  middle, a north-south line 60 px west, and an east-west line just north of the
  middle, each with a long and a short neighbour name: both names shown in all six,
  each on its side. Without `line=`, at 390 px, in print media and from a corner
  link: no names and no page errors. Real pictures (Los Altos #1 and #4, Palo Alto
  #1) as before.
- Checks: `make check` passed (1823 tests) on these staged files.

## Verdict, line-thumb-1, round 1

- CTM-04 (confirmed, still blocking), `src/bike_safety_ca/report/movement_map.html:626`. The original 45-degree case now shows both names. At the same 480 × 360 capture size, a straight boundary tilted 10 degrees from horizontal through the centre shows only “Exampleton” and drops “North Brookfield · South Greenfield.” The normal's horizontal component is below 0.2, so every candidate centres the label horizontally on its anchor. The long label then projects across the boundary and the side check rejects it. A probe that anchored its near corner at the same shallow angle rendered both labels fully within the frame and on their assigned sides. Account for the label's extent along the normal at shallow angles as well as at steeper ones.

Verification on the supplied snapshot passed 544 targeted tests and the reverse staged-diff check. The original horizontal, vertical and diagonal cases passed in Chrome, along with the ordinary map without `line=`. I reproduced the shallow-angle omission in a synthetic offline map at the report's capture size.

- Verdict: changes required

## Handoff, round 2

- Tree: `47f0c29b0775b1c446ce9e98e65c60dcf4261627`
- Snapshot: `/tmp/bsc-review/line-thumb-r2/` (`staged.diff` against main, `tree/`)
- CTM-04: the name's corner toward the line is at its point at every slant (`tr`: by
  the sign of each normal component); only for a line exactly level or upright is it
  centred along the line. With the corner there, every point of the box is on the
  name's side of a straight line.
- Chrome, synthetic maps at 480 x 360: lines level, upright, at 45 degrees, tilted 10
  degrees from level and 10 from upright, each with a long and a short neighbour name:
  both names shown in all ten, on their sides. Real pictures (Los Altos #1 and #4,
  Palo Alto #1) still show both names.
- Checks: `make lint`, `make typecheck`, and `tests/test_actions.py`,
  `tests/test_movement_page.py`, `tests/test_city_summary.py` (421 passed).

## Loop city-line-thumb-1 (record)

### Handoff, round 1

- That round's tree: `80bfd9d9424dbef7f091282b5c3310288fb4d1de`
- Snapshot: `/tmp/bsc-review/city-line-thumb-r1/` (`staged.diff` against the base, `tree/`)
- Purpose: the user asked to show the city boundary in the city reports' corner
  pictures. The picture is a screenshot of the crash map; its city line (1.5 px grey)
  was too faint at the picture's half size and in print.
- Change: a new address option `line=` on the crash map
  (`report/movement_map.html`, after `CITY` is defined). Present (even empty), and
  only where the line is the city's (`LINE_IS_CITY`) and rings exist, the city line
  is drawn darker, 4 px, dashed; where the line crosses the frame (30 px in), the
  city's name is put on its side and the cities across (`line=` split on `;`,
  joined with " · ") on the other, at the line point about 0.36 of the frame's width
  from the middle (the corner, where the crashes are), set 10 px off the line, each
  label's near edge toward it, in a pane over the crashes. Recomputed on move, zoom
  and resize. Without `line=` the map is unchanged.
- `city_report.picture(place)` gives the picture's options: `area=all` where needed
  (from PR #294) and `line=<cities across at the place's corners>` (URL-quoted);
  `build.city_report_page` uses it for every report picture. Report links do not
  carry `line=`.
- Browser check (the crash map page): at 390 px width, in print media, and opened from
  a crash link (`?corner=`), the Los Altos map has no page errors, no names, and the
  usual area; with `?line=Cupertino` at 480 px the names are "Los Altos" and
  "Cupertino". Real pictures (preview, maps re-made with this code): Los Altos #1
  shows "Los Altos" north and "Cupertino" south of Homestead Road on a dark dashed
  line; Los Altos #4 shows "Los Altos" alone (nothing known across); Palo Alto #1
  shows "Palo Alto" and "East Palo Alto" on their sides.
- Tests: `test_a_report_picture_draws_the_city_line_to_be_read_and_names_its_sides`
  (stand-in browser: sides, empty `line=`, no `line=`, line out of frame) and the
  `picture` cases in `test_actions.py`.
- Checks: `make check` passed (1815 tests) on these staged files.
- Settled: labels only in the pictures (an address option), not on the live map.

### Verdict, city-line-thumb-1, round 1

- CTM-01 (confirmed, blocking), `src/bike_safety_ca/report/movement_map.html:620`. The frame check applies to the anchor point and leaves 30 px at each edge, while the label can be much wider. On a synthetic straight east-west boundary in Chrome at the actual 480 × 360 capture size, “North Brookfield · South Greenfield” extends 103 px outside the frame and is clipped before downsampling. The short single-neighbour label fits in the same frame. Choose an anchor using the label bounds, or wrap or reposition the label so it stays readable in the captured picture.
- CTM-02 (confirmed, blocking), `src/bike_safety_ca/site/city_report.py:70` and `src/bike_safety_ca/site/build.py:3334`. The normal builder centers a corridor picture at its first corner but supplies the union of all corridor neighbours as the label for the opposite side of the line in that frame. In the synthetic corridor, Elmtown is the neighbour at the pictured corner and Oakton is known only at the second corner, 373 px from the centre in a 480 px capture. The builder still requests “Elmtown · Oakton” for the pictured border. Tie a named neighbour to the pictured corner or the boundary segment in frame.

Verification on the supplied snapshot passed 536 targeted tests and the reverse staged-diff check. I checked the clipping in headless Chrome with an offline synthetic map and reproduced the corridor label through the normal report builder with a stubbed picture capture.

- Verdict: changes required

### Handoff, round 2

- That round's tree: `b25569909bc40a64547d1748cd4b8afe9e79bf71`
- Snapshot: `/tmp/bsc-review/city-line-thumb-r2/` (`staged.diff` against the base, `tree/`)
- CTM-01: a name wraps at 0.42 of the frame's width (`max-width` on the label,
  `width: max-content`, no `nowrap`), and after it is placed, a name still past the
  frame's edge is moved back inside it, 4 px in (`fit`, from the label's and the map's
  bounding boxes). In Chrome at 480 px on the Los Altos map, "North Brookfield · South
  Greenfield" wraps to two lines and spans x 274-476 of 480; "Los Altos" and
  "Cupertino" are unchanged.
- CTM-02: `picture` names only the first corner's neighbours, where the picture is
  centred; test: a second corner's neighbour is not named, and a first corner with
  none gives `line=` empty.
- Checks: `make lint`, `make typecheck`, and `tests/test_actions.py`,
  `tests/test_movement_page.py`, `tests/test_city_summary.py` (413 passed). The
  browser checks of round 1 (390 px, print, crash link: no errors, no names) repeated
  with the same results.

### Verdict, city-line-thumb-1, round 2

- CTM-01 and CTM-02 are resolved in the original cases. The two-name label fits in the horizontal-boundary screenshot at 480 × 360. The normal builder names only the first corner's neighbour, leaves the name empty when that corner has none, and preserves the margin query for a crash at a later corner.
- CTM-03 (confirmed, blocking), `src/bike_safety_ca/report/movement_map.html:622`. The new edge correction keeps a label in the frame by moving it without checking which side of the boundary it ends up on. In an offline synthetic screenshot with a straight north-south boundary 60 px west of the centred corner, the “North Brookfield · South Greenfield” label is clamped in from the left edge and its bounds extend 24 px into the reporting city's side. Fit each label within the frame and on its assigned side, using the space available there when wrapping.

Verification on the supplied snapshot passed 536 targeted tests and the reverse staged-diff check. I measured the clipping and side-placement cases in Chrome at the actual capture size. The same synthetic map without `line=` showed no labels.

- Verdict: changes required

### Handoff, round 3

- That round's tree: `d423a4aa4f5a0d2d2cf378cd363de8897c814c52`
- Snapshot: `/tmp/bsc-review/city-line-thumb-r3/` (`staged.diff` against the base, `tree/`)
- CTM-03: a name's wrap width is now the room on its own side of the line where the
  line runs up and down (from the line's point to the frame's edge, less the 10 px
  gap and 4 px at each end; at least 40 px, at most 0.42 of the frame), else the
  frame's width. After the move back into the frame, a name any of whose box corners
  lies across the line (signed distance from the line's point along the name's side
  normal) is removed rather than shown on the wrong side.
- Chrome, a synthetic map at 480 x 360 with a north-south line 60 px west of the
  centred corner (x = 167): with the city east of the line, "North Brookfield · South
  Greenfield" wraps to four lines at x 8-157 and "Los Altos" is at x 177-267; with the
  city west, the names swap sides, both clear of the line. The Los Altos checks of
  rounds 1-2 (390 px, print, crash link: no errors, no names; pictures) are unchanged.
- Checks: `make lint`, `make typecheck`, and `tests/test_actions.py`,
  `tests/test_movement_page.py`, `tests/test_city_summary.py` (413 passed).

### Verdict, city-line-thumb-1, round 3

- CTM-03 is resolved in the original vertical-boundary case. Both labels stay on their assigned sides at 480 × 360. The original horizontal-boundary labels still fit, and the ordinary map has no labels.
- CTM-04 (confirmed, blocking), `src/bike_safety_ca/report/movement_map.html:627` and `:641`. With a straight diagonal boundary through the centre of a 480 × 360 screenshot, the side check removes both “Exampleton” and “Elmtown” after testing a single placement. In the same Chrome frame I measured alternative positions where both full labels fit within the frame and each box lies wholly on its assigned side. The thumbnail loses both labels despite available space. Try placement using the measured bounds on each side before omitting a label.

Verification on the supplied snapshot passed 536 targeted tests and the reverse staged-diff check. I verified both the original cases and the diagonal failure in Chrome with synthetic offline maps. Round 3 ends this loop with CTM-04 open.

- Verdict: changes required

## Verdict, line-thumb-1, round 2

- CTM-04 is resolved. At the 480 × 360 capture size in Chrome, both names are visible and inside the frame in the original 10-degree case and its mirrored version. The horizontal, diagonal and near-vertical cases retain both names. The ordinary map without `line=` has no boundary labels.
- No blocking findings remain. All 544 targeted tests and the reverse staged-diff check passed. The browser checks used synthetic offline maps.

- Verdict: accepted
