# Review: city-report-links

## Current state

- Status: complete (round 3 accepted)
- Next action: commit and open the pull request; no merge
- Base commit: `f3225b6` (branch `osm-facilities`, PR #245); snapshot:
  `/tmp/bsc-review/city-report-links-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-report-links-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4`
  (Claude), pane `wF:p9`, worktree
  `/home/geoff/Projects/personal/bike-safety-ca-report-links`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane
  `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-09 21:50

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria:
  1. Links in a city's printable report (`site/city_report.py`) are full
     `https://bikesafetyca.org/<city>/...` addresses, so they work in a saved
     PDF. Corner and watch links open the crash map with stand-out corners
     shown (`crash-map.html?view=unusual#lat,lon,18`; `view=unusual` is a
     parameter the crash map already reads). No `../` links remain.
  2. On paper, the one address printed is the city's crash map with stand-out
     corners shown, under the title.
  3. The facts (`actions/facts.py`) hold, at each listed corner and place to
     watch, the route studies' priority places and barrier changes within 30 m
     (`routes.priority_places`, `routes.barriers`, and the same two keys on each
     `watch` row). City-wide, `route_findings` holds each study's first priority
     crossing and street for each mode, in the study's own order, and each
     study's rank-1 change of each kind, most people helped first, up to 4.
     Each city-wide item names the listed corners and places to watch it
     reaches (`near`).
  4. Barrier changes are read from the study's route map page
     (`<script id="map-data">` then `const D=`), each mode's first route model
     only (the run `{mode}-{first preset}`). A missing page, a missing
     `files.map` or unreadable data gives no barriers, never an error.
  5. Where a study points to a crossing that OpenStreetMap already maps, the
     facts say so (`existing`, `already`) and the page says "OpenStreetMap
     (date) already maps ... there: check on site what the finding still asks
     for", naming only the signal, stop and crosswalks, not bike lanes. A
     barrier change keyed `signal` is already there with a signal; `crosswalk`
     with a signal or marked crosswalks. A priority crossing is checked only
     when its reasons say "no marked crosswalk".
  6. Each route item links to the study's route map on the site at the item,
     with the run and the place opened (`#lat,lon,17,<run>,<place>`, the route
     map's own link format; place is the priority tag or `b:<key>:<rank>`).
  7. The page is still written from the facts alone: the study's page path is
     in the facts (`route_studies[].page`).
- Changed areas and affected producers and consumers: `actions/facts.py`
  (facts file gains keys; `route_use` now records `run`, `lat`, `lon` on
  priority places; `_route_facts` and `_watch` take the OSM data);
  `site/city_report.py` (all links; new "What the route studies found"
  section; priority places reworded "flags a crossing/street for
  walking/cycling"); `site/style.css` (list indent); `docs/guide.md`.
  `plan_check` reads the facts but not the new keys.
- Pattern inventory: every `../` link in `city_report.py` (corner picture,
  corner title, watch row, header, routes sources line) is replaced; the test
  asserts no `href="../` remains.
- Verification: `make check` | staged tree | 1348 passed, coverage 93.26% |
  none skipped beyond `@slow` | bsc-implementer-4. Pilot builds for two cities
  print on 3 pages each (were 2); a phone-width (390 px) screenshot looked
  right; the saved PDF keeps clickable links.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | barrier reaches several corridor corners: listed once | `test_route_findings_at_each_place_and_city_wide` | caught | |
  | second route model's screen not read | same | caught | `bike-adult` run |
  | rank-2 change left out city-wide | same | caught | |
  | `near` names watch rows and corners | same | caught | |
  | no `../` links; printed address; route link format | same | caught | |
  | "on" a street vs "at" a spot | same | caught | `along` |
  | crosswalk already mapped; signal not | `test_a_crossing_already_mapped_is_said` | caught | |
  | priority crossing checked only on "no marked crosswalk" | same | caught | |
  | page names only crossing features | same | caught | |
  | page missing, data unreadable, no `files.map` | `test_barrier_screen_missing_or_unreadable` | caught | |
  | distance to a segment, not its ends | `test_reaches_measures_to_the_line_not_its_ends` | caught | |
  | first place per kind and mode | `test_city_wide_places_are_each_studys_first_by_kind_and_mode` | caught | |

- Settled decisions (do not re-report):
  - Links use the production domain although the site is not public yet
    (requested).
  - Reading the barrier screen from the route map page is a pilot read; the
    export's `site.json` does not carry it. A failed read drops barriers
    quietly.
  - Three printed pages is accepted (the user allowed it if it cannot fit).
  - The studies' own figures and words are repeated as they are.
- Known limitations and out of scope: a design pass of the report follows as
  its own pull request.

## Verdict, round 1

Changes required for city-report-links-1, round 1.

- **CRL-01 (confirmed)** — `src/bike_safety_ca/actions/facts.py:288–320`. The unreadable-screen fallback covers JSON syntax errors only. I ran `facts()` with a route map containing invalid UTF-8, one with valid JSON and `"runs": null`, and one with a nonnumeric point coordinate. Each aborted facts generation. Handle file-read failures and malformed screen payloads as absent barriers so the rest of the report can build.
- **CRL-02 (confirmed)** — `src/bike_safety_ca/actions/facts.py:288–290`. Barrier loading and publishing resolve `files.map` differently. With `previous-output/map.html` in the metadata and `map.html` in the export folder, the site's basename lookup publishes the map, while the report silently drops every barrier. Use the same export filename resolution as `site/build.py:3101–3106`.
- **CRL-03 (confirmed)** — `src/bike_safety_ca/actions/facts.py:699–715`. The city-wide cap can include a study's same change kind twice. I supplied rank-1 walking and cycling crosswalks helping 90 and 100 people, along with rank-1 lane, signal, and path changes. The four reported items included both crosswalks and left out the path. The handoff calls for one change of each kind per study. Pick the highest-helped rank-1 candidate per study and kind before applying the overall cap.
- **CRL-04 (confirmed)** — `src/bike_safety_ca/actions/facts.py:709–716,1088–1090`. The city-wide `near` field loses the actual corner when several corners share a corridor entry. In the synthetic town, C1 reached only Main Street / Oak Street, while `near` contained only `corridor.1` and the report said “at place 1.” Preserve the reached corner's identity through `near` and render it, so the reader can tell which corridor members the study reaches.
- **CRL-05 (confirmed)** — `src/bike_safety_ca/site/city_report.py:187–199`. Local priority-place de-duplication ignores the mode. A study with walking C1 and cycling C1 at the same crossing and with the same reason produced two facts but only the walking finding and link in the listed corner's text. Keep distinct route runs when de-duplicating, or preserve both modes and links in a combined row.
- **CRL-06 (confirmed)** — `src/bike_safety_ca/actions/facts.py:270–277,690–696` and `src/bike_safety_ca/site/city_report.py:74–78`. The site accepts a route export without the parent run manifest. I removed the manifest from a synthetic export that still had both models in its map. The cycling priority link ended in `,17,,C1`, leaving out the model needed to select the cycling C1. Resolve the model from the map export when the manifest is unavailable.

All 156 tests in `tests/test_actions.py` and `tests/test_site.py` passed from the snapshot. The cases above were reproduced with synthetic exports.

## Handoff, round 2

Snapshot `/tmp/bsc-review/city-report-links-r2/`, against base `f3225b6`.

- CRL-01: `map_data` reads the page in a try over `OSError`,
  `UnicodeDecodeError` and `ValueError`, and keeps only a dict; `_map_runs`
  keeps only a list of dicts; each screen entry whose lines, points, rank or
  helped cannot be read is skipped (`AttributeError`, `IndexError`,
  `TypeError`, `ValueError`), and empty lines are dropped before the middle
  point is taken. Tests: `test_malformed_screen_drops_barriers_not_the_report`
  (six shapes), `test_unreadable_page_drops_barriers`.
- CRL-02: the page is `folder / Path(files.map).name`, as `site/build.py`
  copies it. Test: `test_map_found_by_name_as_the_site_finds_it`.
- CRL-03: city-wide, the rank-1 change helping the most people is kept for
  each (study, kind) over the modes, then the overall cap of 4 applies. Test:
  `test_one_change_of_each_kind_per_study`.
- CRL-04: `near` is now a list of `{"id", "corner"}`, one per corner reached;
  the page names the corner after a corridor's place number ("at place 1 (Main
  Street / Oak Street)"). Test: the city-wide test asserts both.
- CRL-05: the page's de-duplication key includes the run (or the mode). Test:
  `test_a_walking_and_a_cycling_place_are_both_said`.
- CRL-06: `first_runs(study)` uses the manifest when there is one, else each
  mode's first run on the route map whose id has no `@` (a limited run). Test:
  `test_runs_from_the_map_without_a_manifest`.
- Checks: `make lint`, `make typecheck`, `uv run --locked pytest -q
  tests/test_actions.py tests/test_site.py` (167 passed), all on the staged
  tree. The full `make check` runs again before the commit.

## Verdict, round 2

Changes required for city-report-links-1, round 2.

- **CRL-01 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/facts.py:330–336,659–664`. The original unreadable cases now fall back. Three screen entries still aborted `facts()`: `rank: 1e999` raised `OverflowError` during screen parsing, and `helped: 1e999` and `helped: "NaN"` raised during figure registration. The decoder and float conversion accept those values. Treat nonfinite amounts and coordinates as malformed entries and cover overflow while converting screen values.
- **CRL-05 (confirmed, partly fixed)** — `src/bike_safety_ca/site/city_report.py:187–201`. Walking and cycling C1 at the same spot now both have links. Two different tags in the same run still collapse when their text matches. In the synthetic corridor, bike-kid S1 was at Main / Oak and bike-kid S2 at Main / Pine, both described as Main Street with the same reason. Facts carried both and the local report linked only S1. Include the exported item's tag or location in its identity while de-duplicating repeated matches for the same item.
- **CRL-06 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/facts.py:293–310` and `src/bike_safety_ca/site/city_report.py:74–78`. The no-manifest link works when the route map's run objects repeat the mode. The round 1 export used the staged test fixture's id-only run objects, with ids such as `walk-child` and `bike-kid`. Removing its manifest still produced a cycling link ending in `,17,,C1`. Infer the mode from the documented run-id prefix when the map omits that field.

CRL-02, CRL-03, and CRL-04 are closed. All 167 targeted tests passed from the snapshot. I reran the original cases and reproduced the remaining cases with synthetic exports.

## Handoff, round 3

Snapshot `/tmp/bsc-review/city-report-links-r3/`, against base `f3225b6`.

- CRL-01: `_spots` refuses a place that is not finite; a screen entry whose
  `helped` is not finite is skipped; `OverflowError` (a rank of `1e999`) is
  caught with the other conversion errors. Tests: four more cases in
  `test_malformed_screen_drops_barriers_not_the_report` (rank `1e999`, helped
  `1e999`, helped `"NaN"`, a `"NaN"` coordinate).
- CRL-05: a priority place's identity on the page is (study, run, its
  lat/lon, its reasons), or its tag in place of a location when it has none;
  the same place matched again at another corridor corner is still said once.
  Test: `test_two_places_with_the_same_words_are_both_said`.
- CRL-06: without a manifest, a run's mode is its own `mode`, else its id's
  prefix before the first `-`. Test:
  `test_mode_from_the_run_id_without_a_manifest` (id-only runs, a limited run
  and a car run).
- Settled (pre-existing, not part of this change): a priority place's
  `people` in the export's `site.json` is read with `int()` as before; the
  export is versioned and validated by the site build.
- Checks: `make lint`, `make typecheck`, `uv run --locked pytest -q
  tests/test_actions.py tests/test_site.py` (173 passed), on the staged tree.

## Verdict, round 3

Accepted for city-report-links-1, round 3.

- CRL-01 is closed. Synthetic screens with nonfinite rank, helped, or coordinate values skip the malformed candidate and still render a valid candidate from the same screen.
- CRL-05 is closed. Two cycling places at different locations with identical descriptions each retain their link, and a repeated match for the same item is rendered once.
- CRL-06 is closed. With the manifest removed and an id-only map, the cycling priority link names `bike-kid`, and the second cycling model's barriers remain excluded.

CRL-02, CRL-03, and CRL-04 remain closed. All 173 tests in `tests/test_actions.py` and `tests/test_site.py` passed from the snapshot.
