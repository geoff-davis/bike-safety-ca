# Review: city-timeline-events

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `64947dd` (city-report-feedback, #253, with origin/main merged in for the timeline events feature #251/#254); snapshot: `/tmp/bsc-review/city-timeline-events-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-timeline-events-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-timeline-events`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-10T01:18:17Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (Geoff's feedback, one PR):
  1. Crash map timeline events from `config/streets/changes.yaml`, one source of truth with the city reports. `events.load(..., city)` reads a changes-format file (entries with `city`) via `from_changes`: the config's city name as an id (`Los Altos` → `los-altos`), an item drawn only with `at`; each change then needs `kind` and `map_label` (≤80); start = `from` (≤ month) or `month`; `until` = `likely_done_by`. Items with notes only are skipped, items with changes but no `at` are logged and skipped. Plain events files work as before. `config/los_altos.yaml` names `streets/changes.yaml`; Casita/Jardin gets `at` and map fields (2023-08 protected lane; 2024-06 to 2024-12 second redesign, `kind: other`, planned status in its label).
  2. "fatal or serious" → "serious or fatal" (and "serious-injury or fatal") in reports, crash map, README, guide, demo map, one methods line ("severe and fatal crashes").
  3. Corner, watch and modelled-risk lines lead with "N bike crashes in 2015–Nov 2026; a corner like this would typically see about M" (corridors: "corners like these together"). First/latest years, the period sentence and "N more than typical" are gone. New facts: `watch.N.typical_crashes` (corner.typical) and `risk.N.typical_crashes` (the ranking's raw expected count over its years). Watch's child count follows the count.
  4. Route-trip lines: "On routes to Almond Elementary and Los Altos High. An estimated 68 walking and 225 cycling trips to school pass through each school day (modelled, not counted)." Watch: "An estimated N walking and cycling trips pass through each day on modelled routes to X (modelled, not counted)". A trailing " School" is dropped from school names.
  5. Heavy use: one rule for corner cards and places to watch, the 75th percentile (inclusive quartiles) of the potential trips at every ranked intersection in the city with any trips (`city_demand` via `route_use`), replacing the median of stand-out corners. Entries get `trips` (busiest member) and `heavy_use`; cards say "Heavily used." The rule moves from the watch intro to the limits box.
  6. The methods page (`METHODS`) linked in the intro, the limits box, and printed beside the crash map address.
  7. Route-study crossings: a crossing whose only priority came from the study's "no marked crosswalk" point, where OSM maps a crosswalk/signal, is dropped (`still_priority`: sum of the "(+N)" points without that reason < 3, the studies' rule), before each study's top-N count and at each place. The rest read "The route study X finds a hard crossing at P: people walking across R face A and B, even with the marked crosswalks there (OpenStreetMap, date)." "Hard crossing" is defined once in the findings intro. Workaround for walkbike-routes #178.
- Changed areas: `report/events.py`, `report/movement.py` (passes `config.city`), `actions/facts.py`, `site/city_report.py`, `report/movement_map.html` (wording only), configs, docs, tests.
- Verification: `make check` | staged tree | 1461 passed, coverage 93.48% | none skipped | bsc-implementer-4. Built the Los Altos map: no "not within 40 m" warning; both events in EVENTS at the Casita/Jardin corner. Looked at the corner's pop-up in a browser (desktop and 390 px): two numbered changes, the second a Jun–Dec 2024 range, sources linked. Rebuilt both report PDFs (Los Altos 4 pages, Mountain View 3) and read the new lines.
- Settled decisions (do not re-report): the source URL for the second redesign stays the one already in changes.yaml; the threshold of 3 points is the studies' printed rule; the 75th percentile rule is the coordinator's suggested one; a corridor's trips are its busiest corner's.
- Known limitations: `from_changes` matches city by slugged name; the studies' points are parsed from their words.

## Verdict, city-timeline-events-1, round 1

Changes required for city-timeline-events-1, round 1.

- **CTE-01 (confirmed)** — `src/bike_safety_ca/report/events.py:185–203`. The map accepts a drawn planned change with `from: 2022-05`, `month: 2022-08`, and `likely_done_by: 2022-07` and draws May–July. The report rejects the same entry because the likely finish precedes its planned month. The map also accepts `from: 2022-05-15` even though the shared field is documented as YYYY-MM. Validate the shared date fields and their ordering before converting the entry to a plain timeline event.
- **CTE-02 (confirmed)** — `src/bike_safety_ca/report/events.py:146–150,171–175`. In a plain timeline file with two otherwise valid events, adding a stray `city: example-town` key to the second event makes `load(..., city="Example Town")` return zero events without an error. The plain validator reports the unknown key on event 2. Detect the shared format using its redesign structure and reject mixed entries so a stray key cannot silently erase the timeline.
- **CTE-03 (confirmed)** — `src/bike_safety_ca/actions/facts.py:1361–1379` and `src/bike_safety_ca/site/city_report.py:690–697`. With ranked trip counts of 1, 2, 20 and 21, the cutoff is 20.25. A watch corner with exactly 20 trips correctly falls below it, but the report defines “Heavily used” as “at least 20” because the facts store a rounded threshold. State the percentile rule in the limits box or distinguish the approximate trip figure from the actual cutoff.

All 574 targeted snapshot tests passed across actions, timeline events, movement page, report ranking, site and synthetic holdout. Synthetic probes reproduced all three findings.

## Handoff, round 2

- CTE-01 fixed: `from_changes` checks `month`, `from` and `likely_done_by` as YYYY-MM, `from` no later than `month`, and `likely_done_by` only on a planned change and not before its month (the reports' rules), before converting. Test: `test_a_street_change_the_reports_would_refuse_is_not_drawn` (4 cases).
- CTE-02 fixed: the shared format is detected by entries that name a `city` and give `changes` or `notes`; a file mixing them with plain events, or a plain event with a stray `city`, is an error. Test: `test_a_stray_city_key_is_an_error_not_an_empty_timeline`.
- CTE-03 fixed: the limits box states the rule (the busiest quarter of the city's corners on the routes) and gives the rounded figure as "about N or more".
- Verification: `make lint`, `make typecheck`, `pytest tests/test_timeline_events.py tests/test_actions.py` (138 passed); full `make check` before the commit.

## Verdict, city-timeline-events-1, round 2

Changes required for city-timeline-events-1, round 2.

- **CTE-01 (confirmed, partly fixed)** — `src/bike_safety_ca/report/events.py:198–229`. The original invalid finish and day-valued `from` are rejected. With `month: null`, `from: 2022-05`, and no `likely_done_by`, the map still draws the change in May and the report rejects it. A sequence of `month: 2022-09` then `month: 2022-08`, or a cutoff of `typo` with no likely finish, also produces map events from config the report refuses. Require a real month for each drawn change, check the sequence of months, and validate the cutoff even when no finish is supplied.
- **CTE-04 (confirmed regression)** — `src/bike_safety_ca/report/events.py:146–163`. A timeline file containing just the YAML scalar `42` raises `TypeError: 'int' object is not iterable` in format detection. The plain validator previously raised a `ValueError` explaining that the named file must contain a list of events. Detect the shared structure only in lists and let the plain validator diagnose other top-level values.

CTE-02 and CTE-03 are closed. The original stray city key and a file with both event formats now produce validation errors. The limits box gives the quarter-based rule and describes the rounded count as approximate. All 579 targeted snapshot tests passed across actions, timeline events, movement page, report ranking, site and synthetic holdout.

## Round 3 (bsc-implementer-4, pane wF:p9; reviewer bsc-reviewer)

Snapshot: `/tmp/bsc-review/city-timeline-events-r3/`. Last round of loop city-timeline-events-1.

- **CTE-01:** `from_changes` now checks each drawn item as `facts.street_changes` does before
  building events. Every change needs a `month` as YYYY-MM, each later than the last, so a
  null month with only `from` is refused, and so is an out-of-order pair. `cutoff` must be
  `confirmed` or `planned` even when no `likely_done_by` is given. The `from`/`likely_done_by`
  checks are unchanged. The test is parametrized with the three cases you gave. The expected
  message for `month: 2021-3` is now "months must be YYYY-MM", because the item-level check
  catches it first.
- **CTE-04:** the stray-`city` check reads entries only from a list (`shared_items`), so a
  scalar file reaches `load_entries`, which explains that the file must hold a list of events.
  Added the test `test_an_events_file_that_is_not_a_list_says_so`.

Checks: `make lint`, `make typecheck`, and `tests/test_timeline_events.py`, `tests/test_actions.py`
and `tests/test_movement_page.py` all pass. The full `make check` runs before the commit.

## Verdict, city-timeline-events-1, round 3

Accepted for city-timeline-events-1, round 3.

CTE-01 and CTE-04 are closed. The map rejects a null month even with a valid `from`, non-increasing months, an invalid cutoff without a likely finish, a day-valued shared `from`, and a likely finish before the planned month. Non-list YAML values now return a validation error naming the file. Valid shared changes and day-dated plain events still load.

CTE-02 and CTE-03 remain closed. All 583 targeted snapshot tests passed across actions, timeline events, movement page, report ranking, site and synthetic holdout.
