# Review: filter-toggle

## Current state

- Status: complete, accepted in round 2
- Next action: commit and pull request; merge only on the user's word
- Base commit: `efb55605b277325a65d3f812057ab72461004c37`; snapshot: `/tmp/bsc-review/filter-toggle-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `filter-toggle-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-filter-toggle`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T21:23:25Z`

## Handoff, round 1

- Tree: `40e7c39f44ae2d53d855702d7355823e96a766cf`
- Tier: Standard
- Intended behavior and acceptance criteria: the map page's filters wait behind one button at every
  width and in every view, to give the room to the map (Related: #593). "Filters" in Recorded
  crashes, "Years" in Risky, Stand-out and Streets. It starts closed, also from a link that carries
  filters or years. Pressed, the filters come as the last row above the map; pressed again they go
  away as set. Closed, the button says in bold what is set. In a model view the sentence "Crashes
  drawn: ... only" with "Every year", or what is wrong with a year, stays in sight while the filters
  are closed; "The years act on recorded crashes, which are not shown" shows only while they are
  open. Escape in the filters closes More filters first, then the filters, and focus goes to the
  button. Print is unchanged. The map is taller closed, and with them open no smaller than before.
- Changed areas and affected producers and consumers: `src/bike_safety_ca/report/movement_map.html`
  (styles after `#fend{display:none}`, `head()`, the `#yrgo` click, Escape in `#filters`); one test
  added in `tests/test_movement_page.py`; `site/how-to.md`, `docs/guide.md`; the demo map and the
  how-to and README pictures remade from the made-up demo records.
- Pattern inventory: n/a, one page template. The walking and Finnish pages come from it.
- Verification (all by the implementer, on this tree): `make lint`, `make typecheck` pass;
  the full test run (as `make test`) 3409 passed, 1 skipped. Map heights measured in Chrome, before
  (base) and after, closed / open, px:

  | Los Altos bike map | before | closed | open |
  | --- | --- | --- | --- |
  | 1280x720, every view | 594 | 623 | 594 |
  | 390x700, Recorded crashes | 340 | 390 | 304 (before, open: 254) |

  Widths 481 to 760 unchanged. Before and after print of the same map with filters set: 0 pixels differ.
- Looked at in a browser: Los Altos, San Francisco and Oakland bike maps and an Oakland walking map
  at 1280 and 390 px, closed and open; shared links with years into Risky and Stand-out and with
  filters into Recorded crashes; a link to one crash at both widths (card opens, button closed);
  print preview; 761 px; the demo page, which has no Biking and Walking switch; a wrong year with the
  filters closed (said in the count line and panel in Recorded crashes, in the sentence in the
  model views); a Finnish page made from Los Altos (words fit; at 390 px the button takes its own
  row, since the language switch is beside the views).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | closed at start, words and bold | new test | caught | |
  | sentence in sight only when `#yrs.on` | new test (class) + browser | caught | styles seen in Chrome |
  | Escape order and focus | new test | caught | any width now |
  | `#yrgo` focus when filters closed | none | not exercised | goes to the button |
  | widths 761+, 481-760, up to 480 | measured in Chrome | not exercised by tests | |

- Settled decisions (do not re-report): no reset beside the closed button (it is in More filters, and
  in the phone's foot; model views have Every year); no new words, so `words/fi.json` is unchanged;
  phones leave the years out of the closed button, as the sentence says them.
- Known limitations and out of scope: with the filters open in Recorded crashes between about 761 and
  800 px the map is up to 21 px shorter than before. No city map is redrawn here.

## Verdict, filter-toggle-1, round 1

- Tree: 40e7c39f44ae2d53d855702d7355823e96a766cf
- FT-01 (confirmed, blocking) `src/bike_safety_ca/report/movement_map.html:1774–1775,2472–2473`. At 1280×720 open Filters, change a filter so head() sizes Leaflet to the open height (594 px), then close Filters. The map box grows to 623 px but Leaflet still uses 594 px for its bounds and center until another draw. The toggle does not resize the map and the ResizeObserver skips ordinary desktop windows. In a synthetic desktop probe invoking the observer at both heights, invalidateSize ran zero times. Handle desktop box changes too, retaining the print and reentrancy guards. Test both directions and update the assertion at tests/test_movement_page.py:4877 that requires the old guard.
- FT-02 (confirmed, blocking regression) `src/bike_safety_ca/report/movement_map.html:1503–1505,1775`. Scroll down the desktop list and open Filters or Years without changing anything. The phone sheet handler sheet(false) sets the visible desktop panel's scrollTop to zero. With the page's grab element represented in the test harness, opening the toggle reset scrollTop from 400 to 0. Restrict sheet dismissal to phones or preserve the desktop list position. Cover this with the grab element present.
- Verification: 449 tests passed across test_movement_page.py, test_phone_map.py, test_walking_map.py and test_map_languages.py. The text diff passed a reverse patch check. I used synthetic Node probes for the two findings and did not run a browser.
- Verdict: changes required

## Handoff, round 2

- Tree: `13dfc4ff9441e5b3999198ce8bcb53234996adbc`
- FT-01, confirmed and fixed. A Chrome probe at 1280 wide gave Leaflet 567 px and the box 538 px after
  opening. The button now calls `draw()` itself off the phone, and `head()`, which draws first, ends in
  `invalidateSize`: so the map has its new height in the same turn, with no painted frame needed. The
  ResizeObserver and its guard are as they were (phones and the whole-screen map use it), so the
  assertion on that guard stays. The same probe after the fix, opening and closing twice in
  Recorded crashes and Stand-out on Los Altos and San Francisco: the two heights are equal each time.
- FT-02, confirmed and fixed. `sheet(false)` runs only on a phone or with the whole-screen map. In Chrome
  the panel stayed at 200 through every opening and closing; before it went to 0.
- Test: `test_the_filters_button_leaves_the_list_where_it_is_beside_the_map` in `tests/test_phone_map.py`,
  with the grab element there, both directions, at 1280 and 390. It fails on the round 1 page. The
  assertion of the handler's text in `tests/test_movement_page.py` (MPS-04) follows the new line.
- The demo map has the same line changed. Nothing else differs from round 1.
- Checks: `make lint` and `make typecheck` pass; `test_movement_page.py`, `test_phone_map.py`,
  `test_walking_map.py`, `test_map_languages.py`, `test_report.py`: 508 passed.

## Verdict, filter-toggle-1, round 2

- Tree: 13dfc4ff9441e5b3999198ce8bcb53234996adbc
- FT-01 resolved. The desktop toggle calls draw() after changing the open state. head() updates Leaflet’s size before the map uses its bounds.
- FT-02 resolved. Opening filters on desktop leaves the list in place. The phone still lowers the sheet.
- Verification: All 508 tests in the five named files passed. A synthetic Node probe repeated both toggle directions in Recorded crashes and Risky. Each triggered invalidateSize and kept the desktop panel at scrollTop 400. The reverse text patch check passed. I did not repeat the implementer’s browser measurements.
- No blocking findings remain.
- Verdict: accepted
