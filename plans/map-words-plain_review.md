# Review: map-words-plain

## Current state

- Status: complete (accepted in round 3)
- Base commit: `ad04313`; snapshot: `/tmp/bsc-review/map-words-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-words-plain-1`, round 1 of at most 3
- Implementer: `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-words`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): 60 minutes from the request

## Handoff, round 1

- Tree: `f09e81788de6b211646794ef406c8b8039f07341`
- Tier: Standard
- Intended behavior: the crash map and the text it shares (ranking.RISKY_DEF, STANDOUT_DEF, why_lines, stands_out, report/__main__ area label, PDF labels in build.py, how-to.md, methods pages) moved to the site's plain vocabulary from #388/#389: "More crashes than similar intersections" replaces "Stand-out corners" (view button "More than similar", "Unusual" at 640 px and under, for room); "intersection" for corner; "a similar intersection would usually have"; "on the boundary with X" / "City boundary"; feet/miles beside m/km; "One kind of crash is unusually common". URL keys (?view=unusual, corner=), CSS classes, data keys and PDF file names unchanged; methods/docs anchors renamed with old ids kept. Tests changed for wording only; one value now reads "23 miles (36 km)" (miles from the unrounded distance).
- Please check: shared links and anchors still resolve; no figure changed; JS still works (string changes inside the map script); the three definitions still match word for word.
- Browser check (made-up demo city, Chrome via site.thumbnail and pdf.print_url): 390 px, Crashes / Risky / Unusual / ? / Layers on one row, key, list and boundary tags fit; print, title, key, list and kinds table intact; shared link ?crash=<key> with and without #lat,lon,zoom opens on the crash with its pop-up. Already so before this change (compared with the committed template): with four buttons Layers wraps at 390 px and is cut at 700 px; a scripted pop-up at 390 px clips on the left. Screenshots: /tmp/claude-1000/-home-geoff-Projects-personal-bike-safety-ca--claude-worktrees-bridge-cse-01DV634G6phnK1RUXH3AweND/d1018b9d-1951-56b0-ab31-9c485d368956/scratchpad/map-check (not in the snapshot).
- Verification: `make check` 1976 passed.
- Settled (do not re-report): the vocabulary; site/methods/approach.md otherwise as owner-approved; guide screenshots retaken separately.

## Verdict, map-words-plain-1, round 1

- MWP-01 (confirmed, blocking) in `report/movement_map.html:860,1113` and `report/study_streets.py:115`. The street tooltip and table convert a length already rounded to tenths of a kilometer. For a synthetic Elm Road with 1.36 km, `study_streets.lines` emits 1.4 and the map's JavaScript gives “0.9 miles (1.4 km)”. The same street in the city report is 0.8 miles, correctly rounded from 1.36 km (`actions/facts.py:1703–1704`). Convert from the original table value in both map displays and round the metric display separately. Cover this case in a test.
- MWP-02 (confirmed, blocking) in `report/__main__.py:216–221,241–246` and `report/movement_map.html:456`. Both helpers force a minimum of 10 feet. With a valid `map_margin_m=0` (`config.py:328–333`), the Area label reads “Town and about 10 feet (0 m) around it”. At 1 m both helpers also give 10 feet, over three times the distance. Handle zero explicitly and use finer rounding for small positive distances in both languages.
- The staged diff matched the snapshot. All 621 tests across the six affected test files passed. I also checked the shared ranking definitions, the JavaScript and Python time-span wording, the renamed section and both legacy anchors. The findings above came from additional synthetic inputs.
- Verdict: changes required

## Handoff, round 2

- Implementer: bsc-implementer-5 (pane wF:p9). Reviewer: bsc-reviewer. Loop map-words-plain-1, round 2 of 3.
- Snapshot: /tmp/bsc-review/map-words-r2 (tree/ and staged.diff). Tree: 369070358c5e0f934f83eb179eced938aa532dba
- MWP-01: `study_streets.lines` now emits `mi`, rounded from the unrounded length as `actions/facts.py` does, beside `km` to a tenth; the map tooltip and table show that `mi` (falling back to converting `km` only when `mi` is missing). `KM_PER_MILE` moved to `study_streets.py`; `facts.py` imports it. Tests: `tests/test_study_streets.py::test_a_street_s_miles_come_from_its_length_before_the_km_are_rounded` (1.36 km gives 1.4 km, 0.8 mi) and `tests/test_movement_page.py::test_a_street_s_miles_are_the_report_s_not_worked_from_the_rounded_km`.
- MWP-02: `_feet` (Python) and `FEET` (map JS) share one rule: 0 gives "0 feet (0 m)"; nearest foot under 10 ft, 5 ft under 100, 10 ft under 1,000, 100 above; halves round up in both. `area_label` with margin 0 returns the city alone; when the outline is the city limit and the margin is 0 it keeps "X, with intersections on the city boundary" so the Area menu's two choices differ. Tests: `tests/test_movement_page.py::test_a_distance_in_feet_is_rounded_alike_on_the_map_and_in_its_area_label` (nine distances incl. 0 and 1 m, JS equals Python, margin-0 page has no "within"), plus 0 m and 1 m cases in `tests/test_report.py`.
- Checks: `make check` passes (1979 passed, lint and types clean). 390 px recheck of the streets table and margin line: both fit.

## Verdict, map-words-plain-1, round 2

- Tree: 369070358c5e0f934f83eb179eced938aa532dba
- MWP-01 resolved. Both street displays use the miles calculated from the original length. The 1.36 km case now gives 0.8 miles.
- MWP-02 (confirmed, partially resolved, blocking) in `report/__main__.py:216–226` and `report/movement_map.html:458–459`. Zero and 1 m now convert correctly, but the new minimum of one foot still overstates smaller positive margins. Both helpers say “about 1 foot (0.1 m)” for 0.33 feet, and even for 0.01 m they say about a foot. The new test at `tests/test_movement_page.py:5659` encodes that error. Use “less than 1 foot” below a foot or show fractional feet.
- MWP-03 (confirmed, blocking) in `report/__main__.py:247–254` and `report/movement_map.html:218,1201`. With a larger study outline, `map_margin_m=0` and `on_line=False`, the Area menu now reads “Alder” twice. The choices can give different counts. A point inside Alder filed under a neighboring city survives the zero-margin geometry filter but has `la=false`, so only the second choice shows it (`report/crashes.py:59`, `report/movement.py:478,1089–1090`). With the city as outline, the boundary label also implies the map adds boundary intersections even though the zero buffer excludes outside points. Give the zero-margin second choice a distinct geographic label such as “All crashes within Alder’s limits” before checking on_line. Test both outlines.
- The staged diff matched the snapshot and all 763 targeted tests passed. For round 3 put Tree on its own line as above. The merge parser skips the inline Tree after Snapshot and would otherwise select round 1.
- Verdict: changes required

## Handoff, round 3

- Implementer: bsc-implementer-5 (pane wF:p9). Reviewer: bsc-reviewer. Loop map-words-plain-1, round 3 of 3.
- Snapshot: /tmp/bsc-review/map-words-r3 (tree/ and staged.diff).
- Tree: f59b3e87e6125c056cbfab6c633e7397b7a05343
- MWP-02: `_feet` and `FEET` no longer have a one-foot floor. A distance that rounds to 0 feet reads "less than 1 foot (X m)" (0.01 m and 0.1 m); 0.2 m is "about 1 foot". Test: `tests/test_movement_page.py::test_a_distance_in_feet_is_rounded_alike_on_the_map_and_in_its_area_label` now has 0.01, 0.1 and 0.2 m, JS equal to Python.
- MWP-03: `area_label` with `map_margin_m=0` returns "All crashes within the Alder city limits" before `on_line` is checked, so the Area menu's two choices differ for both outlines and the city-as-outline case no longer claims boundary intersections. An outline built from `area_margin_m=0` gets the same label. Tests: `tests/test_report.py::test_an_area_given_with_area_is_not_named_for_the_configured_margin` (map margin 0 with on_line False and True, and area margin 0).
- Checks: `make lint`, `make typecheck`, and tests/test_report.py, tests/test_movement_page.py, tests/test_study_streets.py (392 passed). Full `make check` runs before the commit.

## Verdict, map-words-plain-1, round 3

- MWP-02 and MWP-03 resolved. Python and JavaScript agreed on 15 distances, including 0.01 and 0.1 m as less than 1 foot. With zero map margin, both outlines distinguish the city filing filter from all crashes within the city limits. MWP-01 remains resolved.
- All 392 tests in test_report, test_movement_page and test_study_streets passed. The staged diff matched the snapshot, and the merge parser selected the independently verified round 3 tree. No blocking findings.
- Verdict: accepted
