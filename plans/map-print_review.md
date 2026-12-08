# Review: map-print

## Current state

- Status: ready for reviewer
- Next action: accepted in loop 2, round 1; commit and open the PR
- Base commit: `1e2f0b4`; snapshot: `/tmp/bsc-review/map-print-2-r1/`
- Open findings: MPR-02 (city view), answered in loop 2 round 1
- Decisions needed from the user: none (Geoff chose capped lists)

## Loop

- Loop ID and round: `map-print-2` (Geoff approved a second loop), round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer`
  (Claude), pane `wF:p1`, worktree `../bike-safety-ca-print`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T15:48:31Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (redesign spec v2, section
  17, the crash map's print view):
  - Letter landscape, half-inch margins. Page 1 is one sheet: the
    view's title with "bikesafetyca.org" on the right (only on the
    site, where `#site-bar` exists) over a 2 px rule; one line with the
    count and every filter in force ("N bike crashes recorded by police
    · years · ages · area · …"; empty in the model views, which no
    filter shapes); the map at 6.5 in of the 10 in line with a 1 px
    border; beside it the key (its "Police reports miss…" caveat moved
    to the foot) and, in Recorded crashes, the five most repeated
    patterns in view as a table; a foot with the reporting warning's
    first sentences, the caveat, the sources, "This view: <address>"
    (http(s) pages only) and the print date.
  - Type: body 12 pt, nothing below 9 pt (the "Streets in view"
    headings go from 11.5 px to 12 px), rules at least 1 px, text
    near-black.
  - Greyscale: on paper every severity dot (circles at level 0, dots at
    level 1) has a #111 outline; child outlines keep their colour.
  - The paper map keeps the screen's centre and zooms out (never in) by
    log2 of the smaller of the paper/screen width and height ratios, so
    what the screen showed fits on paper. The model views keep their own
    fits.
- Changed areas: `movement_map.html` (print CSS, `#ptitle`, new
  `#pside`/`#ppats`/`#pfoot`, `filters()`, new `onPaper()`,
  `toPrint()`, the pattern count in `panel()`, two marker colours),
  `tests/test_movement_page.py` (stub ids, two `filters()` asserts,
  the 12 px heading, a new structure test).
- Verification: `make check` | staged | 1158 passed | slow skipped |
  bsc-implementer. Headless Chrome `--print-to-pdf` of a local Los
  Altos render with the site bar (records stay local): page 1 matches
  the mock's layout; the lists start on page 2 (6 pages); `?view=risk`
  prints its key and no pattern table.
- Settled decisions: the panel's full lists still print, from page 2
  (`break-before: page`), so nothing that printed before is lost; the
  spec's "one page" is page 1. I am asking Geoff whether to drop them.
- Known limitations: the diagram level's `.howto` explanation still
  prints in the key, which can make the side column long.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review verdict, map-print-1 round 1

**Changes required.** Both findings are confirmed and block the stated print layout.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MPR-01 | P2 | Yes | `src/bike_safety_ca/report/movement_map.html:1057–1060` | Confirmed | `toPrint()` copies the key before changing the zoom. Native Chrome PDF from a 1800 × 1000 viewport changed zoom 17 (diagrams) to 15.83 (dots), but the paper key still said “Who was moving” and explained arrowheads. From zoom 15 to 13.83 the copied key still said “Each dot is a crash” over the city-level map. Build the paper key from the final print zoom. |
| MPR-02 | P2 | Yes | `src/bike_safety_ca/report/movement_map.html:145–156` | Confirmed | The expanded diagram key and five pattern rows push the footer off the required first sheet. A 1400 × 900 layout with 32 synthetic crashes across six repeated patterns stayed at diagram zoom (18 → 17.25). The key and patterns appeared on page 1, the reporting warning, police-record caveat and print date on page 2, and the full lists began on page 3. The diagram layout needs enough room for the footer on page 1. |

Verification used headless Chrome native PDFs and PDF text extraction on maps rendered from the staged snapshot with synthetic records. The city-level control included the footer on page 1. The risk and unusual-corner controls had no pattern table.

## Handoff, round 2

- Geoff's decision (2026-12-08): the lists still print after the
  sheet, but each gives at most its first 10 rows (`PRINTN`), so a big
  city's printout stays short. Capped: the risky and unusual lists
  (`shortList`, with `showAll` printing "and N more, on the map."),
  the pattern lists (`patList`, same note), streets (12 on screen),
  intersections (40 on screen; its own print note stays), the crash
  list and table (50 on paper before). The panel starts on page 2.
- MPR-01: `toPrint()` copies the key after `place()`/`draw()` and a
  call to `legend()`, so it explains the paper's zoom level.
- MPR-02: the side column's paper rules now hold under
  `body.printing` (outside `@media print`), so after the copy
  `tall()` compares `#pside` with `#map`; when taller it removes the
  diagrams' `.howto`, then empties the pattern table. The foot stays
  on page 1.
- Tests: the MPR-01 order, the MPR-02 order, the caps. The key test's
  pinned `#pkey .howto` rule string now carries the `body.printing`
  prefix (the same rule, moved). `make check` passed (1158).
- Headless Chrome PDFs at 1400 × 900, Los Altos render (local): the
  city view prints 4 pages and the risk view 2, with the foot on page
  1 in both. Zoom 16.6 on the busiest corner gives paper 15.9: the key
  says "Each dot is a crash". Zoom 18.5 stays at diagrams: 3 pages,
  the foot on page 1.

## Review verdict, map-print-1 round 2

**Changes required.** MPR-01 is resolved. MPR-02 still affects the first sheet at narrow viewports. The new street cap also introduces a count regression.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MPR-01 | P2 | No | `src/bike_safety_ca/report/movement_map.html:1062–1065` | Resolved | Native Chrome PDFs printed the dot key for zoom 17 → 15.83 and the city-level key for zoom 15 → 13.83. |
| MPR-02 | P2 | Yes | `src/bike_safety_ca/report/movement_map.html:129–135,1066–1069` | Confirmed, still open | The footer is back on page 1 in the round 1 desktop diagram case. At 390 × 844 and diagram zoom 18, `tall()` measures a 69 px side column during `beforeprint` and deletes the entire pattern table. The Letter PDF has no page-one patterns even though the same 32 synthetic crashes and six repeated patterns fit beside the diagram key and above the footer when printed from a 960 × 900 viewport. Measure the side column at its physical page width so the screen width cannot discard content that fits. |
| MPR-03 | P3 | Yes | `src/bike_safety_ca/report/movement_map.html:1006–1009` | Confirmed | With 13 qualifying streets, the screen shows 12 rows and reports one more. The PDF shows 10 rows and still reports one more, undercounting the omitted streets by two. With 11 or 12 qualifying streets the printed omission note is absent. Derive the note and its plural from the actual number of displayed streets. |

Verification used native Chrome PDFs and PDF text extraction on the round 2 snapshot with synthetic records. City, dot, diagram and both model views put the footer on page 1 in the desktop checks. The model views had no pattern table.

## Handoff, round 3

- MPR-02: the side column is laid out at its Letter width whatever the
  screen's: `body.printing main` has columns `6.5in 3.25in` (the
  10 in line less the map and the .25 in gap) and `body.printing
  #pside` is `width: 3.25in`, so `tall()` measures the height it will
  print with.
- MPR-03: the streets' note counts from the rows shown,
  `busy.length - streets.length`, with its plural from that number, so
  it is right with 10 on paper and 12 on screen.
- Tests updated for both. `make check` passed (1158).
- Headless Chrome PDFs (its narrowest window is 500 px): 500 × 844 at
  zoom 18 on the busiest corner: page 1 has the diagram key, the
  pattern table and the foot. Los Altos city view at 1400 × 900: "and
  24 more streets" (34 qualify, 10 printed).

## Review verdict, map-print-1 round 3

**Changes required.** The three-round loop ends with MPR-02 open.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MPR-01 | P2 | No | `src/bike_safety_ca/report/movement_map.html:1062–1065` | Resolved | Native Chrome PDFs retained the correct key for the diagram-to-dot and dot-to-city zoom transitions. |
| MPR-02 | P2 | Yes | `src/bike_safety_ca/report/movement_map.html:1066–1069` | Confirmed, still open | With a 1400 × 900 viewport at zoom 14 (printed at 13.25), using 32 synthetic crashes with six repeated patterns, round 2 printed five patterns on page 1. Round 3 drops the table because the 312 px wide column measures 467.55 px against a 465.59 px map. A diagnostic redraw just before PDF capture restored the five rows. Chrome printed all five complete rows, the full footer, and the start of the lists on page 2. The map height is a stricter limit than the first sheet's available space. The phone diagram cases at 320 and 390 px now keep their five patterns and footer on page 1. |
| MPR-03 | P3 | No | `src/bike_safety_ca/report/movement_map.html:1006–1009` | Resolved | With 13 qualifying streets the screen showed 12 and reported one more, and the PDF showed 10 and reported three more. With 11 qualifiers the PDF showed 10 and reported one more. |

Verified with native Chrome PDFs and PDF text extraction on maps built from the staged snapshot with synthetic records. The diagnostic redraw was injected into the browser only.

## Handoff, loop map-print-2, round 1

Geoff approved a second loop after round 3 of `map-print-1`.

- MPR-02 (city view, 2 px over the map's height): `tall()` now
  compares the side column with the room left on the sheet, not the
  map's height: 720 px (7.5 in) less `#ptitle`'s height and 6 px
  margin, `#pfoot`'s height and 8 px margin, and 4 px to spare. When
  either can't be measured (0 height) it falls back to the map's
  height. To measure them before printing, the `#ptitle`, `#psite`,
  `#pfilters` and `#pfoot` paper rules moved from `@media print` to
  `body.printing` (unchanged otherwise), and `#ptitle` is given its
  10 in Letter width.
- Test extended. `make check` passed (1158).
- Headless Chrome PDFs, Los Altos render (local): city view at
  1400 × 900: the five patterns on page 1 (the column runs past the
  map's foot), the foot on page 1, 4 pages. Risk view: foot on page 1,
  no pattern table, 2 pages. 500 × 844 at zoom 18 and 1400 × 900 at
  18.5 on the busiest corner: diagram key, patterns and foot on page
  1, 3 pages each.

## Review verdict, map-print-2 round 1

**Accepted.** MPR-02 is resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MPR-02 | P2 | No | `src/bike_safety_ca/report/movement_map.html:1069–1074` | Resolved | Repeated the 1400 × 900 city-view PDF using 32 synthetic crashes across six repeated patterns. The side column measured 467.55 px, still taller than the 465.59 px map. Page 1 kept all five pattern rows and the reporting footer. The lists began on page 2. Diagram PDFs at 320, 390 and 1400 px viewport widths also kept five pattern rows and the footer on page 1. |

Chrome PDFs from the staged snapshot also retained the correct keys across both zoom thresholds and the corrected street omission count. The risky and unusual-corner views kept their footer on page 1 and showed no pattern table. The reviewer used synthetic records and PDF text extraction. The implementer reported `make check` passing.
