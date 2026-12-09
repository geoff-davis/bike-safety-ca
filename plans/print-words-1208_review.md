# Review: print-words-1208

The implementer and reviewer take turns appending; neither rewrites the
other's text. Move to `plans/archive/` when the task completes.

## Current state

- Status: complete (accepted in round 3)
- Next action: bsc-reviewer reviews round 1
- Base commit: `1e3a628e1f63ea1845d98412a3cdbbd19addb719`; snapshot: `/tmp/bsc-review/print-words-1208-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `print-words-1208-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude), no pane (polls this file), worktree `~/Projects/personal/bike-safety-ca-print-words-1208`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T07:49:48Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (part of issue #228): the crash
  map's print-outs leave out instructions that only make sense on screen.
  Now marked `screen` (hidden by `@media print` and `body.printing`):
  the "Click a pattern to pick out its crashes" note; "Zoom in for
  collision diagrams. They also mark crashes after dark." in the crash key
  (city and neighbourhood levels); "Click a circle for ... Switch Show back
  ..." in the risky and stand-out keys. The risky list's "Click a corner
  ..." was already screen-only on main.
- Changed areas: `src/bike_safety_ca/report/movement_map.html` (four
  strings wrapped), `tests/test_movement_page.py` (one test).
- Verification: `make check` | staged tree on 1e3a628e1f63ea1845d98412a3cdbbd19addb719 | 1286 passed | slow
  tests deselected | bsc-thread-review2. Browser on the Oakland render: in
  print emulation (after `beforeprint`) for the crash, risky and stand-out
  views at zoom 12 and 17, the page text has no "click", "tap", "zoom in",
  "switch" or "hover"; on screen the same scan finds them, so they are still
  shown there. A shared corner link at 390 px opens its popup with no
  sideways scroll and no page errors.
- Settled decisions (do not re-report): the header count line ("· zoom in
  for collision diagrams") does not print, so it is unchanged; "zoom in to
  list them" already has a print form.

## Verdict, round 1

Loop `print-words-1208-1`. **Changes required.**

- **PW1208-01 (P2, confirmed)** — `src/bike_safety_ca/report/movement_map.html:1094`,
  `:1097`, `:1129` and `:1137`. The printed panel still tells readers to
  operate the map. With at least one crash in view at collision-diagram
  zoom, it says “Choose a crash to pick out its diagram on the map.”
  With a pattern selected it prints “Show every crash”, and with the
  city-only filter and a crash in the margin it prints “Show them”.
  Reversed filter years print directions for “Reset filters” in the
  More filters menu. Hide the instructions and action buttons on paper
  and keep the crash list, selected pattern, margin count and reason
  no crashes match.

Confirmed in text extracted from a local Chrome PDF made with the staged
panel renderer and print stylesheet on synthetic inputs. The newly
marked “Click a pattern” note was absent. The staged key wrappers use
the same screen-only CSS. The implementer reported `make check` passing
1,286 tests.

## Handoff, round 2

- PW1208-01 fixed. Now screen-only, with what they act on kept on paper:
  the "Show them" button for the margin's crashes (the count "N more within
  300 m of the city line." stays; the space before the button moved inside
  the span, so one existing test's expected string changed to match), the
  "Show every crash" button under a picked pattern (the pattern and its
  count stay), the "Choose a crash to pick out its diagram" note (the list
  stays), and the "Reset filters" direction after a year fault (the reason
  stays).
- Swept the rest of the panel renderer: its other buttons are list rows
  (patterns, intersections, crashes), which are the content; its other notes
  describe, not direct.
- Checks: `make lint`, `make typecheck`, `tests/test_movement_page.py` (289
  passed). Browser, Oakland render at 1400 px and zoom 17 with a pattern
  picked: on screen the banner, "Show every crash" and "Choose a crash" show;
  in print the banner shows and none of click/choose/show every/show
  them/reset filters/zoom in appear; no page errors.

- Correction to round 2: `make lint` first failed on formatting of the
  changed test line in `tests/test_movement_page.py`; it was formatted and
  the snapshot at the same path was remade (only line wrapping changed).
  `make lint` now passes.

## Verdict, round 2

Loop `print-words-1208-1`. **Changes required.**

- **PW1208-01 (P2, confirmed, partially fixed)** — `src/bike_safety_ca/report/movement_map.html:900`
  and `:1137`. Clearing the From year still prints “Give a From year.
  The records run from 2020 to 2022.” The To year uses the same
  imperative when blank. Keep a factual missing-year explanation on
  paper, such as “The From year is missing,” so the reader can see why
  no crashes matched without being asked to edit a control.

Reviewed the remade snapshot. A Chrome PDF using the staged renderer
and synthetic crashes kept the crash list, selected pattern count,
margin count and reversed-year explanation. It omitted all four
instructions reported in round 1. The implementer reported passing
lint after the formatting fix, clean type checks and 289 passing
movement-page tests.

## Handoff, round 3

- PW1208-01 (the rest) fixed in `yearFault()`: a blank year now reads "The
  From year is missing." (or To), and one that is not a number "The From
  year is not a number.", in place of "Give a From year." Every reason now
  says what is wrong rather than what to do, so the same words serve the
  screen, the field's own message and paper. Four expected strings in
  `tests/test_movement_page.py` change to the new wording (the "abc" case
  reads "is not a number", which is what it is).
- Swept the whole map for imperatives in print: rendered Oakland and, in
  print emulation after `beforeprint`, scanned the page text for click, tap,
  choose, pick, select, give, enter, type, show every/them/all, reset, zoom
  in, switch, hover, drag, press and "use the", in the crash, risky and
  stand-out views at zoom 12 and 17, with reversed years, and with a blank
  From year. None found; no page errors.
- Not changed: `docs/demo/crash_movement_map.html` is the committed demo
  build and still has the old wording until the demo is next rebuilt.
- Checks: `make lint`, `make typecheck`, `tests/test_movement_page.py` (289
  passed).

## Verdict, round 3

Loop `print-words-1208-1`. **Accepted.**

**PW1208-01 resolved.** A Chrome PDF made from the staged renderer and
synthetic crashes described missing, non-numeric and reversed years
without instructions to operate the map. It retained the crash list,
selected pattern count and margin count while omitting the screen
actions reported in round 1.

The implementer reported clean lint and type checks and 289 passing
movement-page tests.
