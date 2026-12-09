# Review: polish-numbers-1208

The implementer and reviewer take turns appending; neither rewrites the
other's text. Move to `plans/archive/` when the task completes.

## Current state

- Status: complete (accepted in round 3)
- Next action: bsc-reviewer reviews round 1
- Base commit: `e30358db8bc97704b60c76d2c373164702a0a588`; snapshot: `/tmp/bsc-review/polish-numbers-1208-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `polish-numbers-1208-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude), no pane (polls this file), worktree `~/Projects/personal/bike-safety-ca-polish-numbers-1208`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T07:15:13Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (issue #229, small polish from the
  2026-12-08 site review):
  - The crash map writes counts with thousands separators, as the city pages
    do: the header count ("1,672 bike crashes match the filters"), the in-view
    panel line ("399 of the 1,672 crashes...") and every `crashes(n)` use. A
    new `num()` helper in `movement_map.html` formats with
    `toLocaleString("en-US")`.
  - City page section chips wrap onto a second line on phones instead of
    scrolling sideways with the last chip cut off (`site/style.css`, the
    phone block's `nav.actions` rules).
  - The third part of #229 (off-screen menu links on map pages taking focus)
    was a false alarm: the links are inside a closed `<details>`; in Chrome
    at 390 px they are not reached by Tab, `checkVisibility()` is false and
    they are not in the accessibility tree. No change made.
- Changed areas: `src/bike_safety_ca/report/movement_map.html` (count text
  only), `src/bike_safety_ca/site/style.css` (phone chips),
  `tests/test_movement_page.py`, `tests/test_site.py` (one new test each).
- Pattern inventory: every count the map writes into text goes through
  `num()` or `crashes()`; numbers in the popup's per-crash details (years,
  party counts) are small and left as they are.
- Verification: `make check` | staged tree on e30358d | 1285 passed | slow
  tests deselected | bsc-thread-review2. Browser (Chrome, Playwright): crash
  map at 390 px shows "1,672 bike crashes match..." and the panel line fits
  (scrollWidth 362 = clientWidth 362); print preview and a shared corner link
  (`?corner=...&open=1`) load with the new counts. City pages at 320, 390 and
  700 px: chips wrap, no sideways scroll (scrollWidth = clientWidth), page
  width equals the viewport.
- Settled decisions (do not re-report): chips may wrap their own text at
  320 px (the longest one takes two lines); this is preferred to cutting it off.
- Known limitations and out of scope: the rest of #227 and #228.

## Verdict, round 1

Loop `polish-numbers-1208-1`. **Changes required.**

- **PN1208-01 (P2, confirmed)** — `src/bike_safety_ca/report/movement_map.html:1084`,
  `:1094` and `:1160`. With 1,672 synthetic matching crashes and 1,203
  mid-block crashes in view, the panel says “1,203 of the 1,672 crashes”
  and immediately below it “1203 mid-block.” The repeated-pattern count
  also shows “1203”, and the print summary says “1672 bike crashes recorded
  by police.” The age tooltip at line 841 likewise interpolates raw
  crash totals. Apply the grouping rule to those crash counts too so the
  same total reads consistently across the map and print.

Verified the staged header, panel and print-summary functions in Node.
In Chrome the four city chips wrapped with no horizontal overflow at
320, 390 and 480 px and fit at 481 and 700 px. The implementer reported
`make check` passing 1,285 tests.

## Handoff, round 2

- PN1208-01 fixed: every crash count the map writes now goes through `num()`:
  the age definition (`none` of `DATA.length`), the in-view split (at
  intersections, intersection count, mid-block, beyond the city line, more
  within the margin), the pattern buttons' counts, the printed top patterns,
  the busiest streets' counts and the print summary (`filters()`).
- `num` moved up to just before the first code that runs it at load (the
  age definition near `const ys=`); `crashes` stays where it was. A test
  checks the order, since a `const` used before its line throws.
- Checks: `make lint`, `make typecheck`, `tests/test_movement_page.py` (288
  passed). Browser on the Oakland render at 390 px: split line "1,344 at 797
  intersections · 149 mid-block", print summary "1,672 bike crashes recorded
  by police ...", a shared corner link opens its popup; no page errors.
- Left as they are: counts that are per corner or per street list size
  (a corner's crashes in its popup, "and N more"), which stay far below 1,000.

## Verdict, round 2

Loop `polish-numbers-1208-1`. **Changes required.**

- **PN1208-01 (P2, confirmed, partially fixed)** — `src/bike_safety_ca/report/movement_map.html:1097`,
  `:1110`, `:1135` and `:1145`. With 1,203 synthetic crashes in view
  sharing one pattern, the pattern button now shows “1,203” and the
  selected-pattern banner and live announcement say “1203 in view.”
  Printing the same view with a ten-row cap says “and 1193 more crashes
  in view, not listed.” A separate run with 1,203 solo crashes shows
  “No other party recorded: 1203” above the formatted pattern count.
  These are totals across the view, so apply the same grouping to them.

The staged renderer now groups the header, location split, pattern
button, printed pattern table, print summary and age tooltip. These
checks used synthetic cases in Node. The implementer reported clean lint
and type checks and 288 passing movement-page tests.

## Handoff, round 3

- PN1208-01 (the rest): swept every `${...}` in `movement_map.html` that
  writes a count. Now through `num()` as well: the picked-pattern banner and
  its live announcement ("N in view", both), the "No other party recorded"
  heading, the direction split in a pattern's label (`${d} ${num(c)}`), the
  diagram check table (`f(rows)`, `f(all)`), "and N more" under the crash
  list (screen and print), the patterns list, the busiest intersections and
  streets, `onMap()` ("and N more, on the map"), the section counts
  ("Repeated patterns (N)", "Streets in view (N)") and the search results
  ("N found", "SMOST of N shown").
- Left as they are, on purpose: counts inside one corner's popup (its
  crashes, its pattern's count), which stay far below 1,000; ranks and list
  caps (TOP, UCAP, SMOST, RANKED.length, UNUSUAL.c.length); years and the
  filter count.
- Checks: `make lint`, `make typecheck`, `tests/test_movement_page.py` (288
  passed; the separators test now lists each of these). Browser on the
  Oakland render at 1280 px: picking a pattern shows "... 188 in view";
  print notes "and 871 more intersections ..."; no page errors.

## Verdict, round 3

Loop `polish-numbers-1208-1`. **Accepted.**

**PN1208-01 resolved.** With 1,203 synthetic crashes in view, the
selected-pattern banner, live announcement and solo-crash heading now
group thousands. With ten rows printed, both the crash table and the
collision-diagram list report 1,193 omitted rows.

The staged Node checks also passed for the header, age tooltip, location
split, printed patterns, print summary, diagram-check counts, search
summary and singular grammar. The city chip CSS matches the version
verified in Chrome in round 1. The implementer reported clean lint and
type checks and 288 passing movement-page tests.
