# Review: report-map

## Current state

- Status: complete
- Next action: commit and open the pull request (no merge without Geoff's word)
- Base commit: `6355218fa475853c1650198ca1cb6d3421ed967b`; snapshot: `/tmp/bsc-review/report-map-r2/`
- Open findings: none (RM-01 fixed and confirmed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-map-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-map`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T19:15Z`

## Handoff, round 1

- Tree: `eb0056642fbbdee848850d4977fa6cf660cb90ba`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff, 2026-12-19):
  - The map at the top of each city report (the "band" map, also the findings
    deck's cover picture) numbers only the report's own places, by the report's
    place numbers. Every corner of a corridor carries the corridor's number.
  - Places to watch keep their own light-purple circle and are labelled W1, W2, ...
    by their number in the report's "Places to watch" list.
  - The site's other stand-out corners are drawn as circles with no number.
  - Changed corners still watched keep their dashed grey ring (no number).
  - The figure caption is the key and names only the marks present: numbered
    places; W-labels only when there are places to watch; "a circle with no number"
    only when the city has more stand-out corners than the report shows; the dashed
    ring only when the report has changed corners still watched.
  - The briefing's places-to-watch line now says plainly how the list is ordered
    ("Those with a serious or fatal crash come first; the full report says how the
    rest are ordered."). The full and residents' reports already state the order
    (`watch_order`).
  - The published crash map is unchanged: the new code runs only when
    `window.REPORT_MARKS` is set, which only the hidden copy `small_map` photographs
    has.
- Changed areas and affected producers and consumers:
  - `report/movement_map.html`: `REPORTED` (labels from `window.REPORT_MARKS`,
    matched to `UNUSUAL.c` within 1e-5 degrees, since the report rounds to 6 places
    and the map to 5); `renumber` uses it in place of the first `UCAP` corners; the
    green "kept its place" ticks are not drawn in a report's picture (the caption
    does not name them; the report gives each place's change note).
  - `site/build.py`: `small_map(..., extra="")` adds markup to the copy's head after
    `MAP_ALONE`; `report_marks(held)` makes the script; the band map uses
    `?view=unusual&marks=changed` (drops the crash-kind diamonds the view opens with,
    which the caption never named) and `extra=report_marks(held)`. A crash map made
    before this template (no `REPORT_MARKS` in its text) gets no band map, with a
    printed line, rather than a site-numbered picture under the report's key.
  - `site/city_report.py`: `band_key(facts)` as the caption; briefing watch line.
  - Consumers: staff report, briefing, findings deck cover (same picture).
- Pattern inventory: one band-map call site in `city_report_page`; other
  `small_map` calls (place pictures, deck diagrams, home and city maps) unchanged.
  `renumber` is the one place the stand-out view numbers corners.
- Verification:
  - `make check` | staged tree above | pass (2306 passed) | none | bsc-implementer-3
  - New tests: `tests/test_site.py::test_the_report_map_numbers_only_the_reports_places`,
    `::test_the_map_numbers_a_reports_places_by_its_numbers` (runs the map's
    `REPORTED` line in node with made-up corners: matched within 1e-5, labels, a
    mark with no corner ignored, null without marks),
    `::test_a_city_report_stops_when_a_listed_corner_has_no_picture` (band call's
    view and extra; no band map from an old map), `tests/test_actions.py::
    test_the_band_maps_key_says_only_the_marks_it_has`, and a line in
    `test_the_briefing_fills_two_pages_where_it_can`.
  - Real build (Los Altos and Oakland, output kept outside the repository, deleted
    after): band pictures show 1-2 and W1-W5 in Los Altos with the other 3
    stand-outs unnumbered and the dashed ring; 1-25 in Oakland (corridors 3 and 6
    on each of their three corners), the other stand-outs unnumbered, no ticks, no
    diamonds. Briefings still print on 2 pages with the band map kept.
  - Browser check of the site's crash map with the new template (no
    `REPORT_MARKS`): at 390 px the stand-out view numbers the site's list 1-10 as
    before; print preview of the stand-out view unchanged (numbers, key, changed
    ring); opened from a shared crash link (`?crash=<key>`) the crashes view opens
    as before.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | `REPORT_MARKS` absent -> site numbering | node test `run("undefined")` | caught | |
  | mark within 1e-5 of a corner | node test (34.000004 vs 34.0) | caught | |
  | mark with no stand-out corner | node test (35.0, -119.0) | caught (ignored) | |
  | watch count 0 / 1 / many in key | `test_the_band_maps_key_says_only_the_marks_it_has` | caught | |
  | other stand-outs present / none | same | caught | |
  | changed still watched present / none | same | caught | |
  | old map without hook -> no band map | `test_a_city_report_stops_when_...` | caught | |
  | ticks hidden in report picture | real build picture | not in a unit test | visual only |

- Settled decisions (do not re-report):
  - The map's numbers are the report's place numbers, not the site's consecutive
    numbers (Geoff's brief). The reports show no site rank anywhere, so no
    site-number change is needed in their text.
  - Places to watch keep main's order and selection (serious first, then route
    use, at most 5).
  - The new map only takes effect once each city's crash map is rebuilt with this
    template; until then the guard leaves the band map out.
- Known limitations and out of scope: a corridor's number appears once per corner,
  so three labels for one place; the deck cover has no caption (unchanged).

## Verdict, report-map-1, round 1

- Tree: eb0056642fbbdee848850d4977fa6cf660cb90ba
- The staged diff passed the reverse check. All 362 focused tests in test_actions.py, test_site.py and test_report_align.py passed, including the Chrome two-page print test run separately. I did not repeat the real-city builds.
- RM-01 (confirmed, blocking). In src/bike_safety_ca/site/city_report.py:478–494 and report/movement_map.html:1126, a place to watch that is also a changed corner still being watched gets a misleading key. I used `test_actions._city` with `rough_change.json` containing `_changed([37.01, -122.01], "watching", "watch_years")`. The two-crash Ash / Birch corner is W1 in facts.watch, so actions/facts.py:2179–2191 excludes it from changed_watching. corner_states.map_lists removes it from UNUSUAL.c and puts it in CHANGED, so REPORTED cannot label it. The picture has a dashed grey ring and no W1, while the caption says “W1 is the place to watch” and omits the ring.
- Apply the unnumbered changed-ring rule consistently to this overlap. Derive the caption from marks actually drawn, preserving the report numbers of other W labels even if one is skipped. Count the overlapping corner only once when determining whether any other unnumbered circles exist. Cover both a sole watched W1 and a mixed list with W1 absent and W2 present.
- Verdict: changes required

## Handoff, round 2

- Tree: `ff60d3d7bd5c64ecbc5a21c993da72adfbd9e64b`
- RM-01 fixed:
  - `city_report.ringed(w)`: a place to watch whose `change_note.state` is
    `watching` (the crash map draws it in `CHANGED` as a dashed ring, off
    `UNUSUAL.c`).
  - `build.report_marks` gives such a place no W mark; the others keep their own
    report numbers (W2 stays W2 when W1 is a ring).
  - `band_key` names only the W labels drawn: "W1 is the place to watch." / "W1 to
    Wn are the places to watch." when all are drawn, else "W2 is a place to watch." /
    "W2 and W3 are places to watch."; the dashed-ring line counts these rings too,
    and adds "Place to watch 1 is one." (or "Places to watch 1 and 3 are among
    them."); the overlapping corner is counted once when deciding whether other
    unnumbered circles exist.
- Tests: `tests/test_actions.py::test_the_band_maps_key_says_only_the_marks_it_has`
  (sole watched W1; mixed list with W1 a ring and W2 labelled; counts),
  `::test_a_changed_place_to_watch_stays_a_place_to_watch_with_a_note` (your probe:
  facts from `_city` with `rough_change.json` marking the place to watch
  `watching`: no "W1" in `report_marks`, key has the ring and "Place to watch 1 is
  one."), `tests/test_site.py::test_the_report_map_numbers_only_the_reports_places`
  (W1 ring skipped, W2 kept).
- Checks: `make lint` pass, `make typecheck` pass, `pytest tests/test_site.py
  tests/test_actions.py` 339 passed.

## Verdict, report-map-1, round 2

- Tree: ff60d3d7bd5c64ecbc5a21c993da72adfbd9e64b
- RM-01 resolved. I reran the synthetic Ash / Birch overlap and added a second place to watch. In both cases the map and caption agreed on one dashed ring, no W1 and no extra unnumbered circle. In the mixed case the second place retained W2 in both the marks and caption.
- The staged diff passed the reverse check. All 362 focused tests passed across actions, site and report_align, including the separate Chrome two-page print test. I did not repeat the real-city builds or browser comparisons.
- No blocking findings remain.
- Verdict: accepted
