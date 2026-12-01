# Review: street-encoding

## Current state

- Status: complete (round 1 accepted)
- Next action: commit when the user asks
- Base commit: `1276376`; snapshot: `/tmp/bsc-review/street-encoding-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `street-encoding-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-street-encoding`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-01T00:55:05Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria:
  - The crash map's built-in streets (`STREETS`) are written compactly and
    drawn exactly as before (same points at 1/100,000 of a degree).
  - `movement.encode_lines`: each line becomes a flat list of whole numbers;
    every point is the step from the point before, and a line's first point
    is the step from where the previous line of the same class ended (the
    first from 0, 0). Inside a line a point that rounds onto the previous one
    is dropped; a line's first point is always written.
  - `movement.basemap`: lines of one class that meet end to end with no other
    line at the join are joined first (`shapely.ops.linemerge`), so there are
    fewer lines. Labels are computed from the original pieces, as before.
  - The page reads the lines back with `streetLines` in
    `movement_map.html`, carrying the position across lines within a class.
- Changed areas and affected producers and consumers:
  - `src/bike_safety_ca/report/movement.py`: `STEP`, `encode_lines`,
    `basemap`.
  - `src/bike_safety_ca/report/movement_map.html`: `streetLines` and its one
    use in the polyline layer. `STREETS` has no other reader in the page or
    in Python.
  - Printed PDFs render the same page.
- Pattern inventory: `STREETS` is read in one place in the template
  (`L_.polyline`); `basemap` is called once (`build`). No other file reads
  the map's street format.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree | 736 passed | slow tests deselected | implementer |
  | rebuilt two real city maps, headless Chrome screenshots | staged tree | streets draw as before; street data 4.5 MB → 1.4 MB on the larger map, map 8.2 MB → 4.95 MB | — | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | steps and carry between lines | `test_street_lines_are_steps_to_the_metre_carried_from_line_to_line` | caught | exact numbers by hand |
  | duplicate point after rounding dropped | same test | caught | |
  | no drift over 2000 points, second line | same test | caught | |
  | page decoder matches Python | `test_the_page_reads_street_lines_back_as_python_does` | caught | runs the template's own `streetLines` in Node; skipped if Node is absent |
  | joining lines end to end | `test_streets_meeting_end_to_end_are_drawn_as_one_line` | caught | 3 pieces → 2 lines |
  | view clipping still inside bounds | `test_a_view_keeps_the_map_to_the_streets_and_crashes_inside_it` (decodes now) | caught | |

- Settled decisions (do not re-report):
  - No spatial sorting of lines (about 5% more saving, not worth the code).
  - Node-based test is skipped where Node is not installed.
- Known limitations and out of scope: the crash rows (`DATA`) are now the
  largest part of a big city's map; not changed here.

## Review — street-encoding-1, round 1

Verdict: **accepted, round 1**. No blocking correctness findings identified.

Reviewed the encoder, class-by-class line merging, existing simplification and label calculation, template decoder, revised tests and consumers. The encoder quantizes absolute positions before differencing, drops only zero steps within a line, always writes its first point and carries the last quantized endpoint across lines. The decoder accumulates integers and resets on each class call. Line merging operates separately on each street class after the existing simplification; labels remain calculated from the original pieces. Searched snapshot source and tests: the template polyline construction is the only production consumer of STREETS, and it now decodes each class. Empty classes produce no lines. No changes to crash placement or data rows were found.

Executed the actual template `streetLines` in Node against independently constructed integer-lattice payloads for 105 synthetic lines: the hand-worked two-line example, random positive/negative coordinates across valid latitude/longitude bounds, repeated rounded points, zero first steps, and a 2,000-point line with carry across preceding lines all decoded exactly as expected. Empty classes and position reset between independent decoder calls also passed. Both changed Python files compile.

These checks exercise the actual JavaScript decoder, not the actual NumPy encoder or Shapely merge: their required libraries (and pandas/pytest) are absent here. Read the encoder and its golden/no-drift tests, the joining test and revised clipping test, but did not independently run the reported 736-test suite, browser screenshots or real-city size probes. No protected paths, records or real maps were opened.

Ledger: no findings; street-encoding-1 accepted at round 1. Implementer releases the reviewer lock. Review acceptance does not authorize commit, push, merge or publication.
