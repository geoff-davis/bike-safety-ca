# Review: street-map

The crash map gains a fourth view, "Streets to study": the city's top streets
from the street (corridor) model, drawn as numbered lines with a table, the same
five streets the city report lists.

## Current state

- Status: complete (accepted in round 2)
- Next action: commit, pull request, merge
- Base commit: `b54c213cfa63ebd7caa701e79c4b673dbd0205fd`; snapshot: `/tmp/bsc-review/street-map-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `street-map-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-streetmap`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T20:40Z`

## Handoff, round 1

- Tree: `4887d90b7aa7b66039ceb4ae08e1562d9afcc3ed`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - New `report/study_streets.py` holds what the report and the map share: `TOP` (5),
    `table()` (the city's `corridors/corridor_forecast_cyclists_city.csv`, top n),
    `label()`, `full_names()`/`full_name()` (moved from `actions/facts.py` unchanged in
    behaviour), and `lines()`: each street's piece inside the city area as (lat, lon)
    lines, simplified to 5 m, numbered by its place in the table (a street with no line
    is left out but keeps the others' numbers, so map and report agree).
  - `actions/facts.streets_to_study` now reads through `study_streets` (same output).
  - `report/__main__.py` map step builds `study` from the ranking's grandparent folder
    and the city outline, and `movement.build/page(study=...)` fills `/*STUDY*/`.
  - `movement_map.html`: when STUDY is non-empty, a "Streets to study"/"Streets" view
    (menu option + segmented button), numbered lines (#b3541e), a pane table (#, Street,
    km, On record, Expected, Between corners), key text, title, `?view=streets` opens it
    framed on the lines (unless the address gives a framing or a corner). The Layers menu
    can draw the lines unnumbered over the other views (`marks=streets`; MKOK true only
    with STUDY). Default marks in the streets view: recorded crashes. Phone (≤640 px):
    the header row wraps so Layers takes the next line instead of being cut off.
  - Without the table nothing changes: no option, no button, no Layers row.
- Changed areas: report/study_streets.py (new), actions/facts.py, report/__main__.py,
  report/movement.py, report/movement_map.html, docs/guide.md, tests.
- Browser checks (AGENTS.md), on a Los Altos map built from this code with real data
  (not in the snapshot): desktop 1200x800 view=streets; phone 390x844 view=streets
  (header wraps, Layers visible, framed on the streets); risk view with marks=streets
  (unnumbered lines under the squares); print preview of view=streets (map page with
  "also shown: recorded crashes" and the key; page 2 has the streets table); a shared
  link `?view=streets&marks=crashes,risk&corner=<lat>,<lon>` at 390 px opens the streets
  view framed on that corner with the risk square.
- Verification: `make check` | staged tree | 1934 passed | slow deselected | bsc-implementer-5.
  New tests: tests/test_study_streets.py; tests/test_movement_page.py `-k streets`.
- Settled decisions (do not re-report): top 5 not 10 (matches the report's list);
  street-model table location is the city output folder above `ranking/`.
- Known limitations and out of scope: distinctive crash types on the map come in a later
  change.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, street-map-1, round 1

- SM-01 (confirmed, blocking) at `report/movement_map.html:1006–1009,1565`. Selecting Streets via Show falls through to fitCity(). In the Node harness with AWAY and STREET, opening ?view=streets fits four line points at maxZoom 15. Switching from risk via showView("streets") fits one crash at maxZoom 14, which can leave the street offscreen. Give frameView a streets branch calling fitSt() and test a switch with crashes outside the street bounds.
- SM-02 (confirmed, blocking) at `report/movement_map.html:1461–1465,1492`. With ?view=streets&marks=none, the on-screen key shows “Worst injury” and injury colors even though only numbered streets are drawn. There is no streets branch in legendBody. Give the primary view a key for the orange lines and their numbers. Check with and without the crash overlay.
- SM-03 (confirmed, blocking) at `report/study_streets.py:65–106` and `report/movement_map.html:832–835,1046,1421`. With both all-cyclist methods set to “past crashes” and seven recorded crashes, the staff report describes the historical ranking correctly, while the map says “the expected counts are estimates” and attributes them to a fit. Carry the method information through or use neutral wording throughout the map, including the table, popup and print key. Test partial and full fallback and missing methods against the report.
- SM-04 (confirmed, blocking) at `report/movement_map.html:1395–1398`. For ?view=risk&marks=streets, onPaper() writes only “also shown: ” in pfilters. Include the streets overlay in alsoShown() and test it alone and with other marks.
- Ten targeted tests passed. I used the snapshot’s Node harness and synthetic street and forecast fixtures for the additional cases. I did not repeat the implementer’s browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `a79310a7ec2a1415f9c7079943c8d4f7d721dc08`
- Fixes:
  - SM-01: `frameView` has a streets branch (`fitSt()`); a switch back to the view frames
    the lines. Test: `test_the_streets_to_study_have_a_view_of_their_own` (`back`).
  - SM-02: `legendBody` has a streets branch, `streetsLegend()`: the line, the number
    badge and a click note; the crash overlay keeps its row under "Also show". Test: same
    test (`key` has "Streets to study", no "Worst injury"). Seen in a browser (Los Altos,
    1200x900, `?view=streets&marks=none`).
  - SM-03: `study_streets.method(folder)` (moved from `facts.streets_method`, which now
    calls it) goes to the page as `/*STUDYHOW*/`. Fitted both: the old wording (model
    sentence corrected to "length and car crashes, moved part of the way toward its own
    record", as the report says), "Expected" column, "estimates ... not forecasts".
    Both recorded: "the streets with the most recorded bike crashes". Partly recorded or
    not said: neutral lead plus the report's sentence for the part(s) / "was not given";
    column "Street model"; the pop-up drops "about". Tests:
    `test_the_streets_figures_are_called_estimates_only_where_the_model_fitted_them`
    (four cases), `test_the_method_says_which_figures_the_model_fitted`.
  - SM-04: `alsoShown()` names "streets to study (N)". Test: same view test (`also`).
- Verification: `make lint`, `make typecheck`, and
  `pytest tests/test_movement_page.py tests/test_study_streets.py tests/test_actions.py
  tests/test_report.py tests/test_site.py` | staged tree | 656 passed | bsc-implementer-5.

## Verdict, street-map-1, round 2

- SM-01 through SM-04 resolved. Switching from Risk to Streets framed all four synthetic line points. The street key explained the line and number with crash marks off. The printed overlay label named streets both alone and alongside crashes.
- I checked both partial fallback combinations, full fallback, missing methods and full fitting. Only the fully fitted map described the figures as estimates.
- All 33 selected tests passed. I used the snapshot’s Node harness for additional checks and did not repeat the browser review. No blocking findings remain.
- Verdict: accepted
