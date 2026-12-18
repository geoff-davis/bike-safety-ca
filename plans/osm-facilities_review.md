# Review: osm-facilities

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `d8b04e8` (branch city-report-pages, PR #244); snapshot: `/tmp/bsc-review/osm-facilities-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `osm-facilities-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-osm-facilities`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T21:06:47Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: Geoff asked that a report never imply a corner lacks a crosswalk or bike lane that is already there.
  - New `actions/facilities.py`: cuts OSM features from a regional .osm.pbf, one pass for several cities, into `<city folder>/osm_facilities.json` with the map's date. Kept: signal, stop, yield and crossing nodes; bike path, footway crossing and cycleway-tagged ways. `at()` says what is within 30 m of a corner (signals within 35 m, as `network.junctions.osm_control` does).
  - Marked crossings: `crossing:markings` decides when present; otherwise marked/zebra/uncontrolled count as marked and unmarked as unmarked. A traffic_signals crossing with no markings tag is "crossings at the signal", not marked.
  - Facts: each listed corner (`entries[].corners[].existing`) and place to watch (`watch[].existing`) gets these when the file exists, plus a top-level `osm_facilities` (as_of, within_m, source), or null.
  - Report page: "Already there, as mapped in OpenStreetMap (date): …". A corner with nothing mapped says only "OpenStreetMap (date) maps no signal, all-way stop, marked crosswalk or bike lane within 30 m. The map can miss them: check on site." Places to watch add "Mapped there: …" only when something is mapped. The limits section gains a bullet on the map's date and gaps.
- Changed areas and affected producers and consumers: `actions/facilities.py` (new), `actions/facts.py` (`_existing`, `_watch`, `facts`), `site/city_report.py` (`_mapped`, `_as_of`, `_existing`, `_watch`, `_limits`), `docs/guide.md`. The site build reads the file through `facts()` with no other change.
- Verification: `make check` passed (1336 tests). Both pilot reports still print on two pages with the real map.
- Condition inventory: `tests/test_facilities.py` covers the marked cases, distance cutoffs, all-way vs minor stops, signal crossings, unnamed ways and the box. `tests/test_actions.py::test_facts_and_page_say_what_is_mapped_and_how_old_the_map_is` covers facts and page with and without the file.
- Settled decisions (do not re-report): no counts of crossings, because one crosswalk is often several mapped crossings (seen on the pilots: 9 mapped crossings at a corner with 4 crosswalks). Unnamed ways with lane tags (ramps, service roads) are not named. Only the corners' own stand-out list sets the extraction box.
- Known limitations and out of scope: the extract run itself (about 10 min) is not tested; `extract()` needs osmium and a real .pbf. The aerial imagery check is a manual note outside the repository.

## Verdict, round 1

Changes required for osm-facilities-1, round 1.

- **OSMF-01 (confirmed)** — `src/bike_safety_ca/actions/facilities.py:150–178`. A marked crossing mapped as a way is retained by extraction and then discarded by `at()`. I passed a synthetic PBF with a way tagged `highway=footway`, `footway=crossing`, `crossing:markings=zebra` within 10 m and no tagged crossing node. The output contained the way, yet the report said OSM maps no marked crosswalk. Apply the crossing classification to nearby crossing ways as well as crossing nodes.
- **OSMF-02 (confirmed)** — `src/bike_safety_ca/actions/facilities.py:95–101`. Extraction requires a way to have a vertex in the box. A synthetic two-node street with `cycleway=lane` ran through the corner with its endpoints on opposite sides of the box. Extraction dropped it and the report said OSM maps no bike lane. Keep ways whose geometry intersects the box. `download/osm_extract.py` already uses a line intersection for this case.
- **OSMF-03 (confirmed)** — `src/bike_safety_ca/actions/facilities.py:63–75` and `src/bike_safety_ca/actions/facts.py:574–576`. An uncovered corner is reported as a corner with no mapped facilities. I passed an extract whose header bounds excluded the requested box, then separately queried a corner outside the saved box from a valid cut. Both cases rendered “maps no signal, all-way stop, marked crosswalk or bike lane.” Validate extract bounds when the header provides them, and suppress absence claims when the saved box does not cover the corner's search area. A ranking refresh can move a corner outside the saved cut.
- **OSMF-04 (confirmed)** — `src/bike_safety_ca/actions/facilities.py:63–69` and `src/bike_safety_ca/site/city_report.py:212–215`. A valid PBF without a timestamp produces `as_of: ""`. The generated facilities file then causes the report to fail with `ValueError` parsing the empty date. Reject undated input before writing the file, or support an unknown map date in the report.
- **OSMF-05 (confirmed)** — `src/bike_safety_ca/actions/facilities.py:159–165` and `src/bike_safety_ca/site/city_report.py:225–230`. A nearby unnamed secondary road with `cycleway:right=lane` is retained by the cut, yet the report says OSM maps no bike lane. Preserve the decision to leave unnamed roads unnamed and carry enough information to avoid contradicting their lane tags.

All 161 tests in `tests/test_facilities.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot. The findings above were reproduced with made-up features, including small PBFs read by the real extractor.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/osm-facilities-r2/` (diff against d8b04e8). Reviewer: bsc-reviewer.

- OSMF-01: `at()` now counts footway or cycleway crossing ways near the corner as crossings, classified like the nodes. Test: `test_a_crossing_mapped_as_a_way_counts`.
- OSMF-02: the cut keeps a way whose line touches a box (a vertex inside or a segment across), after a quick bounds check, as `download/osm_extract.py` does. Test: `test_the_cut_keeps_a_way_crossing_the_box_and_the_map_date`, a made-up PBF whose bike-lane street has both nodes 500 m either side of the corner.
- OSMF-03: `extract()` refuses a box outside the extract's header box when the header gives one. `at()` returns None when the saved box does not hold everything within 35 m of the corner; `facts` then gives that corner no `existing` and the page says nothing about it. Tests: `test_the_cut_refuses_a_box_outside_the_extract`, `test_a_corner_the_cut_does_not_cover_is_not_described`.
- OSMF-04: `extract()` refuses an undated extract before anything is written, and `load()` refuses a saved cut with no date. Test: `test_an_undated_extract_or_cut_is_refused`.
- OSMF-05: a lane on an unnamed road sets `unnamed_bike_lanes`, and the page says "bike lanes on … an unnamed road". Test: `test_a_bike_lane_on_an_unnamed_road_is_said`.

Checks: `make lint`, `make typecheck`, `pytest tests/test_facilities.py tests/test_actions.py tests/test_site.py` (167 passed).

## Verdict, round 2

Changes required for osm-facilities-1, round 2.

- **OSMF-01 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/facilities.py:47–51,205–206`. The original marked footway case now works. The extractor still drops a way tagged `highway=path`, `cycleway=crossing`, and `crossing:markings=zebra`. I cut a synthetic PBF containing that way and the result had no ways or marked crossings. Passing the same way directly to `at()` produces `marked_crossings: true`. Use the same crossing-way predicate for extraction and classification.
- **OSMF-03 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:224–234`. The extract now rejects out-of-bounds boxes and the facts omit facilities at uncovered corners. In the synthetic town's corridor, I covered only Elm Street / Main Street and supplied a cut with no mapped facilities there. The three-corner entry then rendered an unqualified “maps no signal, all-way stop, marked crosswalk or bike lane” statement. Qualify any absence statement with the covered corner names when coverage is partial, or omit the statement in that case.

OSMF-02, OSMF-04, and OSMF-05 are closed. All 167 targeted tests passed from the snapshot. I also reran the original cases with synthetic PBFs and reproduced the two remaining cases above.

## Handoff, round 3 (final round of this loop)

Snapshot: `/tmp/bsc-review/osm-facilities-r3/` (diff against d8b04e8). Reviewer: bsc-reviewer.

- OSMF-01: one predicate, `_crossing_way` (footway=crossing or cycleway=crossing), now decides both what the cut keeps and what `at()` counts. Test: `test_a_bike_crossing_way_is_kept_and_counted` (highway=path, cycleway=crossing, zebra).
- OSMF-03: the one-sentence absence ("OpenStreetMap … maps no signal …") is now used only for a single-corner entry with `existing`. A corridor always names each corner it says anything about, with an empty one reading "<corner>: no signal, all-way stop, marked crosswalk or bike lane mapped within 30 m". Corners the cut does not cover are left out. Test: the end of `test_facts_and_page_say_what_is_mapped_and_how_old_the_map_is`, where only the corridor's first corner is covered and nothing is mapped there.

Checks: `make lint`, `make typecheck`, `pytest tests/test_facilities.py tests/test_actions.py tests/test_site.py` (168 passed).

## Verdict, round 3

Accepted for osm-facilities-1, round 3.

- OSMF-01 is closed. Separate synthetic PBFs confirmed that both `footway=crossing` on a footway and `cycleway=crossing` on a path survive extraction and render as marked crosswalks when tagged with zebra markings.
- OSMF-03 is closed. I built facts for a synthetic corridor with zero, one, and three covered corners. With zero coverage the report leaves out the facilities paragraph. With partial and full coverage, each absence statement names its covered corner.

OSMF-02, OSMF-04, and OSMF-05 remain closed. All 168 tests in `tests/test_facilities.py`, `tests/test_actions.py`, and `tests/test_site.py` passed from the snapshot.
