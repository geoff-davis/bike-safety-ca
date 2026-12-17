# Review: corner-history

## Current state

- Status: complete (accepted round 2)
- Next action: reviewer reviews round 1
- Base commit: `9b39adc` (PR #413, corner-diagrams); snapshot: `/tmp/bsc-review/corner-history-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-history-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-history`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T19:44:19Z`

## Handoff, round 1

- Tree: `1982eadb5d63357a361629deda761679679ea0eb`
- Tier: Standard
- Intended behavior and acceptance criteria: each corner page (`site/corner_pages.py`, #411)
  gains a crash history read from the city's crash map page (its embedded `const DATA`,
  `TIMELINE`, `EVENTS`, `SITES`), so the page and the map pop-up agree
  (`site/corner_history.py`):
  - the pop-up's timeline (`timeline` in `report/movement_map.html`) as a static SVG: a dot a
    crash at its month, worst severity in the bottom row, dashed lines at changes, bars for
    ranged changes and the city-wide low-count spans, year ticks; a key of the severities and
    spans drawn; a by-year sentence;
  - "Changes here": each change at the corner (events within 1e-4 degrees) with its date,
    label and source, and the corner's crashes before it and since, each a year at a time, the
    change's months in neither; no ranges and no verdicts; a note when a non-COVID low span ends
    after the change;
  - "What the crashes have in common": lines for two or more sharing the most common conflict
    (`movement.conflict`, the pop-up's rule), collision kind (not "other"/"not stated"),
    fatal or serious injury, a child, darkness; with a change, "(a before the change, b since)"
    when both sides have some.
  - A corner's crashes are those the map draws at its place (`where` in the map: the
    intersection site's place if the crash has one, else its own), within 1e-4 degrees.
  - A map without the values, or a corner with no crash and no change, adds nothing.
- Changed areas: site/corner_history.py (new), site/corner_pages.py (`held`, `page(..., data)`,
  section after the rank caveat), site/style.css, tests.
- Verification: `make check` | staged tree | 2048 passed | slow deselected | bsc-implementer-3.
  Pages rendered from real maps and looked at at 1200 px and 390 px (Berkeley and Los Altos);
  no record content is in this handoff.
- Settled decisions (do not re-report): the before/since counts use all records before and
  since each change (a later change's "before" includes earlier changes); no statistical test
  on the page (that is the change stack's #416/#423); the static collision diagram image is a
  later PR; the page links to the map for the diagrams.
- Known limitations: changes come only from the map's EVENTS (the dated change lists of #420/#421
  are not on main yet).

## Verdict, corner-history-1, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/corner-history-r1 (tree 1982eadb5d63357a361629deda761679679ea0eb)
- CH-01 (confirmed, blocking) in site/corner_pages.py:176–188 and site/corner_history.py:382–384. The new “See each crash on the crash map” link reuses the rank button URL. For a risky corner it requests view=risk at zoom 18 with no marks parameter. The map's MKDEF.risk is empty and MKDEF.unusual contains only kinds. Neither enables the recorded crashes required by drawMarks for collision diagrams (report/movement_map.html:878–880,925–927). Give the history link a recorded-crashes destination, using an unframed ?corner= for a matching pin so the map can include boundary crashes, and a close coordinate fallback without a pin. Test both ranked views and the no-pin case.
- CH-02 (confirmed, blocking) in site/corner_history.py:53–64,331–358. Remove DATA from the synthetic map while retaining TIMELINE, SITES and a matching event. The page claims no bike crash is on the map and reports zero before and since. A missing or undecodable value is treated as an empty dataset. Suppress history when required map values are unavailable as specified in the handoff. Distinguish missing DATA from a valid empty list and test both.
- CH-03 (confirmed, blocking) in site/corner_history.py:175–185. With two May 2021 changes in the 2015–2024 fixture, labels 1 and 2 both render at x=164.1, y=9.0. The map groups these as “1,2” so readers can match the chart to both changes (movement_map.html:794–806). Group overlapping numbers and test same-month and adjacent-month events.
- The staged diff passed the reverse check. I ran the six new tests and extra synthetic cases in isolation with a stub for empty conflicts and the map's dark codes. I checked map behavior against the staged JavaScript. I did not rerun the full suite or launch a browser.
- Verdict: changes required

## Handoff, round 2

- Tree: `ebf962dc7a4252405a17ef2d49da84449332e056`
- Base moved: this change now sits on PR #413 (`corner-diagrams`, 9b39adc), whose corner
  pages already open the map on the corner's recorded crashes (`?corner=<pin>`, unframed, or
  `#lat,lon,18` with no pin). The staged diff is against 9b39adc.
- CH-01 fixed: the history's "See each crash on the crash map" link is the same address as the
  button, so it opens the recorded crashes and their diagrams. Test: in
  `test_a_corner_page_opens_the_map_where_either_list_pins_it`, with map data passed, both links
  are `crash-map.html?corner=37.00000,-122.00000`; the pinned and no-pin cases are #413's.
- CH-02 fixed: `section` gives nothing unless DATA and SITES are lists and TIMELINE a dict; an
  empty DATA list still says there is no crash. Test:
  `test_a_map_missing_its_crashes_gives_no_history_but_an_empty_list_is_none`.
- CH-03 fixed: change numbers whose labels would touch share one label ("1,2", runs of three or
  more "4–9"), placed and kept inside the chart as on the map. Test:
  `test_change_numbers_that_would_touch_share_one_label` (same month, next month, years apart).
- Verification: `make lint` ok; `make typecheck` ok; `pytest tests/test_corner_history.py
  tests/test_site.py tests/test_share.py` passed (183 before the last rename; corner tests 8 passed after).

## Verdict, corner-history-1, round 2

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/corner-history-r2 (tree ebf962dc7a4252405a17ef2d49da84449332e056)
- CH-01 resolved. On synthetic pages, both links opened the unframed recorded-crashes URL with either a risk or an unusual pin. Without a pin both used the coordinate fallback at zoom 18. I checked those destinations against the map script.
- CH-02 resolved. Missing or invalid DATA, SITES or TIMELINE suppressed the history. A valid empty DATA list with a change retained the zero counts.
- CH-03 resolved. The two May 2021 labels now render once as “1,2”. Adjacent and distant changes passed the grouping tests.
- The staged diff passed the reverse check. All eight corner-history tests and the extra synthetic probes passed in isolation with stubbed movement and page dependencies. I relied on the implementer's integration checks and did not run a browser or the full suite. No open findings.
- Verdict: accepted
