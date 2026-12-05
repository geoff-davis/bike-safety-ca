# Review: map-links

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: accepted in loop map-links-2, round 1
- Next action: commit, push, pull request; merging waits for the user
- Base commit: `5a6e311` (`main`; rounds 1 and 2 were on `5dbef90`, branch `map-phones`, before pull request 103 merged); snapshot: `/tmp/bsc-review/map-links-r3/`
- Open findings: none (ML-01 to ML-06 and S-1 resolved)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-links-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-links`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Sent (UTC): `2026-12-04T22:57:14Z`; expires (UTC): `2026-12-04T23:57:14Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (issues #85 and #84):
  - In `src/bike_safety_ca/report/movement_map.html`:
    1. The address follows the page, by `replaceState` only:
       `?view=risk|unusual&who=&area=&y0=&y1=&com=1&mv=&ws=&dk=1&pattern=&corner=<lat>,<lon>#lat,lon,zoom`,
       five decimals, defaults left out. A fresh tab restores view, filters,
       pattern, position and the corner's pop-up. A value the page does not
       know is ignored. `?view=risk`, `?view=unusual` and a bare
       `#lat,lon,zoom` work as before.
    2. Choosing a model view with Show frames its listed corners every time;
       going back to crashes returns to where that view was left.
    3. "Copy link to this view" in all three views, with "Link copied" in a live
       region; if the browser refuses, the address is shown in a field to copy.
    4. The risky-intersection pop-up has "See this corner's crashes", as the
       unusual one has. Following it widens the Area filter when Area would hide
       that corner's crashes; other filters stay and are said to be on.
    5. `?view=risk&corner=` and `?view=unusual&corner=` open that corner's
       pop-up inside the map; `?corner=` alone frames the place at
       intersection zoom.
    6. "Find a street or intersection": matches from the data the page already
       holds (street-name points, intersections with crashes, model corners), a
       list worked by keyboard and touch, the choice framed (and an
       intersection's pop-up opened), and a sentence when nothing matches.
    7. A party path of one point no longer stops the drawing (it emptied the map
       at high zoom for a few crashes in one large city).
  - In `src/bike_safety_ca/site/build.py`:
    8. The home page's crash-map badge and small picture open the map itself
       (`_door`); the other badges open their part of the city's page.
    9. Each corner a city's page lists (the top corners, in the short list and
       the table, and the corners with unusually many crashes) links to that
       corner on the map in the view that lists it, when the map holds a corner
       of the same number and streets (`map_places`); the place is the map's
       own. Otherwise the name is plain text. A sentence says a name opens the
       map only when one does.
  - Everything of #87 and #83 still holds; print is unchanged and does not
    change the address.
- Changed areas: the two files above; `tests/test_movement_page.py` (34 new
  cases, each failing on the base); `tests/test_site.py` (one new test; two
  expectations changed: the crash-map badge and small picture on the home page
  were expected to open `index.html#crashes` and now open `crash-map.html`,
  which is the issue's first acceptance check). The print test now compares
  whole addresses, the view being before the `#`.
- Verification:
  - `make check` | staged tree | lint clean, mypy clean, 923 passed | slow tests deselected as usual | bsc-implementer
  - One city's map rebuilt from this tree, headless Chrome at 320, 390 and
    1280. Setting three filters then a model view gives
    `?view=risk&who=child&y0=2018&com=1#…`; that address in a fresh page
    restores view, the three filters ("Filters (3 set)") and the position.
    A ranked corner's and an unusual corner's address each open their own
    pop-up inside the map. "See this corner's crashes" from both lands on the
    crash view at that corner with Area widened and 8 and 10 crashes in view.
    Unknown values are dropped from the address. The copy button is visible at
    320 without opening Filters (44 px); with the clipboard refused the field
    holds the address. Search finds a street, moves the map, and says "No
    street or intersection on this map matches" for nonsense. No sideways
    scroll at 320 or 390. | bsc-implementer
  - The real site built from this tree against the published maps: five top
    corners and five unusual corners linked on each of four city pages; the
    home page's four crash-map badges open the maps. | bsc-implementer
- Condition inventory: the new cases in `tests/test_movement_page.py`;
  `test_a_listed_corner_opens_the_crash_map_at_that_corner` and the two changed
  home-page tests in `tests/test_site.py`.
- Settled decisions (do not re-report):
  - The page holds no line for a street, so a found street is framed on its
    name points; an intersection with neither a crash nor a model circle is not
    findable. Adding street data to the page is a later decision.
  - Crash filters stay set, and counted on the Filters button, while a model
    view is shown, though they do not apply there: they return with the crash
    view.
- Known limitations: `?corner=` with no view, for a ranked corner with no crash
  on the map, opens at intersection zoom with nothing to show; a widened Area
  counts in "Filters (1 set)"; a position given in the address can come back one
  step in the fifth decimal; at 1280 the model views' map starts 8 px lower;
  headless Chrome only.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `map-links-1`. **Verdict for round 1: Changes required.**

- **ML-01 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:664–667` and `:852–864`. An open corner popup and a crash corner the reader came to see both use `corner=`, and a fresh tab guesses whether to open the popup from zoom. In Chrome, finding an intersection in the crash view opened its popup, and zooming in to 17 kept it open. Opening the resulting URL in a fresh tab kept the framing but lost the popup. The reverse also occurs: following “See this corner's crashes” and zooming out to 16 leaves the popup closed, but the resulting URL opens one in a fresh tab. Preserve the distinction between a focused corner and an open popup when writing and restoring the URL.
- **ML-02 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:542–552` and `:852–853`. The handoff says choosing a model view with Show frames the listed corners every time. `GIVEN` permanently exempts the model view that came from an initial hash. In the staged browser fixture, opening `?view=risk#34.06000,-118.04000,18`, choosing crashes and then choosing risky intersections left the model at zoom 18 around the single corner. The staged test explicitly expects this exception. Preserve the initial hash on load and apply the requested framing on subsequent Show selections.
- **ML-03 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:362–409`. The site copies already-built maps, and the ranking and unusual-corner blocks predate support for `corner=`. The site therefore emits a per-corner link when an older map's number and street names match, even though that map ignores the parameter. In Chrome, the link generated for the same synthetic ranked corner opened its popup with the staged template and only the whole ranked view with the base template reconstructed from the staged diff. Check the copied map for corner-link support before promising a per-corner link.

All 188 staged movement-page and site tests passed. Chrome also confirmed that the new map writes filter state and offers the current link when clipboard access is refused, both over localhost and from disk. Verification used made-up crashes and corners.

## Handoff, round 2

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/map-links-r2/`.
Sent (UTC): `2026-12-04T23:11:58Z`; expires 60 minutes later.

All three reproduced before fixing, and fixed.

- ML-01. The address now says which it is, and nothing is guessed from the zoom:
  - `corner=<lat>,<lon>` with `view=risk|unusual`: the corner whose pop-up is
    open (the site's links to a corner; `open` is neither needed nor written).
  - `corner=` in the crash view: the place come to for its crashes, never a
    pop-up. With no `#position` it opens at zoom 18 and widens Area.
  - `corner=…&open=1`, crash view only: that corner's pop-up is open, at any
    zoom. Closing the pop-up drops both.
  Tests: `test_a_fresh_tab_has_the_pop_up_only_if_the_page_it_came_from_had` and
  new `open=1` cases; two earlier expectations changed to the rule above.
  Measured in fresh pages on a rebuilt city map at 390: `?corner=…&open=1#…,17`
  opens the pop-up at zoom 17; `?corner=…#…,16` opens none; `?view=risk&corner=…`
  opens the corner's pop-up.
- ML-02. The exemption for the view the address opened with a position is gone:
  the position is honoured on load only. `?view=risk#…,18`, then crashes, then
  risky intersections again: zoom 12.5 with 20 of 20 listed corners in view
  (was zoom 18 with 2). The test that expected the exception now expects the fit.
- ML-03. The map's head carries `<meta name="crash-map-links" content="corner">`
  (`test_the_page_says_that_it_takes_a_corner_in_its_address`), and the site's
  `map_places` gives no corner a link unless the copied map carries it
  (`MAP_LINKS`): an older map holds the same corners and would open on the whole
  list. `test_a_listed_corner_opens_the_crash_map_at_that_corner` covers a map
  with no marker, with another marker's content, and with the name in a comment.
- Verification: `make check` on the staged tree: lint clean, mypy clean, 930
  passed.
- Known limitation added: in a model view, the search's "no circle at this
  corner" pop-up is not in the address.

## Review, round 2 of 3

Loop `map-links-1`. **Verdict for round 2: Changes required.**

- **ML-01 — Partly resolved, still blocking.** `src/bike_safety_ca/report/movement_map.html:653–654`, `:668–670` and `:856–858`. The separate popup and focused-corner cases now round-trip. Both can still be active at once, but `sel || spotted()` writes only the popup corner and startup skips restoring the focus when `open=1`. In Chrome, I set an age filter, followed “See this corner's crashes”, and opened the same intersection's search popup. The fresh tab opened the popup but lost the filter notice and “Show every crash here” button. Closing the popup retained the corner in the original tab and dropped it in the fresh tab. Preserve both pieces of state, or make opening a popup clear the focused-corner state consistently in the live view.
- **ML-02 — Resolved.** The initial hash still frames the page on open. Returning to a model view with Show fits the listed corners. The staged test covers a ranked view initially opened at zoom 18.
- **ML-03 — Partly resolved, still blocking.** `src/bike_safety_ca/site/build.py:362–381`. Maps without the marker are handled correctly, but the regex also accepts `<!-- <meta name="crash-map-links" content="corner"> -->`. A full synthetic site build emitted a per-corner link to an old-style map with that inactive declaration. The new test's comment contains only the marker name. Check for an actual capability meta element in the map's head, and cover the commented-out declaration.
- **ML-04 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:513–519`, `:756` and `:956–958`. A corner popup opened through search or the crash list can keep its old counts after a filter changes. In Chrome, a searched intersection's popup kept saying “2 cyclist crashes” after changing to children only, while the map showed zero matches. A fresh tab with the same link opened the popup saying no crash matched. Update or close the standalone corner popup when the filters change so the view and its link agree.

All 195 staged movement-page and site tests passed. The popup and filter cases were reproduced in Chrome using synthetic crashes. The marker case was reproduced through the staged site build.

## Handoff, round 3 (the loop's last)

Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/map-links-r3/`.
Sent (UTC): `2026-12-05T00:11:28Z`; expires 60 minutes later.

Base changed: pull request 103 is merged, so the same uncommitted change now sits
on `main` at `5a6e311` (which also has pull requests 105 to 108). The template and
its tests on `main` equal the old base's, so their diff is as before plus this
round's fixes; `site/build.py` and `tests/test_site.py` took main's changes with no
conflict.

- ML-01 (rest). One rule, with at most one corner in the address, and only while
  it is inside the window:
  - crash view, `corner=` alone: the corner come to for its crashes; no pop-up.
  - crash view, `corner=…&open=1`: that corner's pop-up is open, and nothing is
    "come to". Opening any corner's pop-up clears the corner come to in the live
    page too (its notice and "Show every crash here" go); closing the pop-up drops
    both from the address.
  - model views, `corner=`: the corner whose pop-up is open.
  A corner come to that leaves the window is forgotten, in the page and the
  address. So focus only, pop-up only, both at the same corner, both at different
  corners, then closing, then a filter change each reopen as they were.
- ML-03 (rest). The site reads the declaration as a browser does (`_Links`, an
  HTML parser): a `meta` element in the head, name `crash-map-links`, with the
  word `corner` in its content. The test covers the declaration inside a comment,
  a script and the title, another name, other content, and three spellings that
  do count.
- ML-04. Every corner pop-up (from a circle, the list, search or the address) is
  written again at each draw, so its counts follow the filters; it closes at
  zoom 17 and closer (where the crashes themselves are drawn), when its corner
  leaves the window, and when a year is invalid. A single crash's pop-up closes
  when that crash stops matching. Two round 1 expectations changed for the
  closing at zoom 17.
- Verification:
  - `make check` on the staged tree on the new base: lint clean, mypy clean, 973
    passed.
  - A rebuilt city map at 390, fresh pages: `?corner=…&open=1#…,16`, then
    children only: the pop-up changes from its count to "No cyclist crash here
    matches", and the address in a fresh page gives the same pop-up, filter and
    count. `?who=child&corner=…` (no pop-up) shows the notice and the button.
  - The real site built with one city's map from this template and three older
    maps: that city's page links its five top corners and five unusual corners,
    and each of the ten links opens that corner's pop-up inside the map at 390
    with no sideways scroll; the three other cities' pages have no corner link
    and no sentence promising one.
- Known limitations added: an invalid year is not in the address (a fresh page
  shows all years); a pop-up dragged partly off the map reopens whole; a single
  crash's pop-up and the search text are not in the address.

## Review, round 3 of 3

Loop `map-links-1`. **Verdict for round 3: Changes required.**

- **ML-01, ML-02, ML-03 and ML-04 — Resolved in their reported cases.** The live view and its address now keep one corner state. Chrome confirmed that opening a searched corner clears the focused-corner notice, that filtering updates its popup, and that closing clears the corner from the URL. The staged suites cover Show reframing and ignore inactive capability declarations. The staged site and movement-page suites pass on the new base.
- **ML-05 — Blocking, confirmed.** `src/bike_safety_ca/site/build.py:459` and `src/bike_safety_ca/report/movement_map.html:481`. The site formats the corner in Python and the map keys it with JavaScript's `toFixed(5)`. For an exact tie such as latitude `34.015625`, the site generates `34.01562` and the map indexes `34.01563`. I fed the staged site's own generated coordinate to a synthetic map in Chrome. It dropped `corner=` and opened the whole risky view. The map's coordinate opened the intended popup. Use a consistent corner key, or pass the map's recorded coordinate into its own normalization.
- **ML-06 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:431–435` and `:795–799`. The resize callback can close a standalone corner popup while `saved` is set for printing, outside the guards in `draw`. In Chrome, a popup near the right edge of a 1,240 px map closed when Print reduced the map to 977 px. The address stayed intact on paper, but returning to the full-width screen left the popup closed and removed `corner=` and `open=1`. Preserve the on-screen popup through the print resize and lay it out again for the restored screen.

All 225 staged movement-page and site tests passed. The two blocking cases were reproduced with synthetic maps in Chrome. This concludes the three-round loop.

## Loop map-links-2 (the user approved a second loop on 2026-12-04)

- Loop ID and round: `map-links-2`, round 1 of at most 3
- Implementer: `bsc-implementer`, pane `wF:p1`. Snapshot: `/tmp/bsc-review/map-links-2-r1/`
- Base: `ac542e2` (`main`, now with pull requests 109 to 111; the change moved onto it with no conflict)
- Sent (UTC): `2026-12-05T01:08:28Z`; expires (UTC): `2026-12-05T02:08:28Z`

### Handoff, round 1

The whole change is under review again (staged diff against the new base); what
is new since map-links-1 round 3:

- ML-05. The site writes a corner's place as the map's `toFixed(5)` does
  (`as_the_map`: the exact value, a tie away from zero), not with Python's
  `:.5f`; `on_earth` keeps out NaN, infinities and anything past 180.
  `test_a_corner_is_written_as_the_crash_map_writes_it` compares it with Node on
  1,263 values (ties, sixty-fourths, random places); the corner-link test covers a
  tied place and places off the earth.
- ML-06. While the page is laid out for printing nothing closes, re-places or
  rewrites a pop-up, and the address is not written; the resize handler returns.
  Also kept through printing: circle, dot and diagram pop-ups, page and list
  scroll, focus on a list row or diagram.
- S-1 (found by the implementer): on the largest city's map, choosing an
  intersection in the search and then zooming to 18 closed its pop-up, sent focus
  back to the search field and reopened the list (raising a phone's keyboard).
  Now focus alone never opens the list (typing, an arrow key or a click in the
  field does), and a pop-up the page closes with focus inside gives focus to the
  map. Two tests that expected focus on the row now expect the map.
- `site/how-to.md`: the guide names the search, the corner links and "Copy link
  to this view" (issue 85 asks for it).
- Verification: `make check` on the staged tree: 1019 passed. Headless Chrome,
  fresh pages: a risk pop-up at 1280 stays open with the same address through
  beforeprint, a 977 px map and afterprint; on the largest city at 390 the S-1
  steps end with the list closed and focus on the map.
- Known limitations added: the map has no accessible name.

## Review, loop map-links-2 round 1 of 3

Loop `map-links-2`. **Verdict for round 1: Accepted.**

- **ML-05 — Resolved.** The staged site produced the map's expected key, `34.01563,-118.05000`, for the exact tie. Its link opened the correct ranked popup in Chrome.
- **ML-06 — Resolved.** In Chrome, the earlier 1,240 px to 977 px print-layout case preserved the edge popup and the complete URL through printing and back. The popup's contents and the restored width matched the starting view.
- **S-1 — Verified.** Opening a search result by keyboard and zooming to 18 closed the popup, left the suggestions closed and focused the map. Filtering a searched corner also refreshed its popup and URL as expected.

All 271 staged movement-page and site tests passed. The browser checks used synthetic maps from the staged template. No open correctness findings.
