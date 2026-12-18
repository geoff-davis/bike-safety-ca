# Review: trip-count

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `c9d24303ecefb75dafe4f9e09ac759f3107042ed`; snapshot: `/tmp/bsc-review/trip-count-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `trip-count-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-tripcount`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T19:59Z`

## Handoff, round 1

- Tree: `a40986b69fb8a4bea58bebf63ec53984b8146cfd`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff, 2026-12-14): the city reports' modeled
  trip counts must not count the same people twice. Route studies model the same residents
  once walking and once cycling, and a home near several destinations once per destination,
  unless the destinations share a study's `nearest` group (each home then goes to its
  nearest member only). So:
  - `RouteUse.busiest()` / `demand`: the most people on routes to one destination, or one
    `nearest` group (members summed, groups scoped to one study folder), in one mode. Modes
    are never added. Ordering of places to watch and the heavy-use quartile follow it.
  - `RouteUse.groups` is filled from a study destination's `nearest` key when present
    (the walkbike-routes site export does not carry it yet: walkbike-routes #205; until
    then every destination stands alone).
  - `busiest_trips` returns a `Busiest` (people, mode, names, kinds, corner index);
    `_trips_facts` adds `trips`, `trips_mode`, `trips_to` (list of names),
    `destination_kinds` to corners, corridors and places to watch.
  - School counts: schools still add up (attendance areas hold different homes) but the
    modes do not: `kid_people` and `school_trips` are the larger mode, `school_mode` names
    it; `heavy_children` is 50 or more in one mode. Each mode's own count is rounded alone
    (`_rounded_parts` removed). Corridor corner table counts likewise.
  - Page wording (`city_report._trips`, `_by_children`, `_routes`, places to watch):
    "At least N people's modeled {mode} routes to {destination} pass through ... each day";
    a group of more than three is "N stations" (by kind). School: "An estimated N students
    a school day on modeled {mode} routes to school". `_trips_once` (which said the school
    count as a part of a summed total) is gone, since the totals are no longer a sum.
    Where only schools were studied and both counts are one corner's, a card shows the
    school count only; a place to watch keeps its trips (its order) with the badge.
    Facts from before the change (no `trips_mode` / `school_mode`) keep the old words.
  - Narrative slot words, the heavy-route mark unit, the writer prompt rule 13, the
    advocate report step and the limits section say the same.
- Changed areas: `actions/facts.py`, `site/city_report.py`, `site/advocate_report.py`,
  `actions/narrative.py`, `actions/narrative_slots.py`, `actions/narrative_prompt.md`,
  `docs/guide.md`, tests in `test_actions.py`, `test_city_summary.py`, `test_narrative.py`.
- Pattern inventory: every reader of `demand`, `kid_people`, `busiest_trips`, `.trips`,
  `school_trips`, `HEAVY_SCHOOL_TRIPS` and the "walking and cycling trips" wording in src
  was checked (grep); all changed or deliberately left (old-facts fallbacks).
- Verification: `make check` | tree above | 1914 passed, lint and types clean | slow skipped
  | bsc-implementer-5. A real-data comparison on three cities (not shared: record-derived)
  showed counts dropping roughly by half where both modes were summed, and one place to
  watch losing the school-travel badge (52 summed, under 50 in one mode).
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | modes never added (corner) | test_a_corner_s_trips_never_add_modes_or_overlapping_destinations | caught | |
  | nearest group sums, other study's same group name apart | same | caught | |
  | school count larger mode, tie walking | test_school_trips_are_the_mode_with_more_never_the_two_added | caught | |
  | heavy children 50 in one mode, 30+30 not heavy | test_heavily_used_by_children_is_fifty_modelled_school_trips_a_day | caught | |
  | page wording, school-only cards, watch badge, corridor corners, group of 4 | test_a_places_trips_and_school_trips_never_add_modes | caught | |
  | old facts fallback wording | test_the_report_page_is_written_from_the_facts_alone | caught | |

- Settled decisions (do not re-report): Geoff chose "the larger of walking or cycling",
  single busiest destination, with nearest-group sums once exported; heavy-children mark
  stays 50 (now in one mode); badge and heavy-use quartile recomputed on the new figure.
- Known limitations: within a group, each member's count at a corner is its own largest
  link flow within 30 m, so two members can be counted on different links of one corner
  (different people, so no double count). The module docstring's "median" for heavy use
  predates this change (code uses the top quarter); left alone.

## Verdict, trip-count-1, round 1

- TC-01 (confirmed, blocking) at `actions/facts.py:2158`. The changed watch rule lost its f-string prefix. Rendering the synthetic town through `body` and `_brief_watch` prints “fewer than {ROOM} corners” literally. Restore interpolation and check the rendered threshold.
- TC-02 (confirmed, blocking) at `site/city_report.py:497–502,1057`. Old facts with 30 walking and 30 cycling trips and a summed school_trips of 60 but no school_mode now say “60 students”. Those can be the same 30 students. The corridor table also labels legacy sums as students. Preserve trip units for legacy counts and avoid applying the new single-mode threshold to old summed badges.
- TC-03 (confirmed, blocking) at `actions/facts.py:1210–1227,1296–1309`. With one study showing 30 walking and 49 cycling and another showing 30 walking, the badge says 60 walking but school_map selects the first study’s cycling run. Select the strongest study for the mode actually reported and test the rendered link.
- TC-04 (confirmed, blocking) at `actions/narrative_slots.py:128–132` and `actions/facts.py:2157`. For two nearest-group members with 30 and 25 walking, the trip slot renders “55 people on modeled routes to one destination a day”. Neither destination has 55. Account for a nearest group in the slot and the watch ordering explanation, including the heavy-use mark when applicable.
- TC-05 (confirmed, regression) at `actions/facts.py:788–789,1194–1198`. A school flow of 9.9 now yields a 10 in the corridor table while the same corner’s school facts suppress the mode below SHOWN_TRIPS. Apply the cutoff before rounding in both places, as the previous table did. Test 9.9 and 10.
- 287 selected tests passed across the three changed test files. Three browser or print tests were excluded. I reproduced the findings separately with synthetic inputs.
- Verdict: changes required

## Handoff, round 2

- Tree: `fae85344adbe9ee37c304f168a3d4031d1a7d305`; snapshot: `/tmp/bsc-review/trip-count-r2/`
- TC-01 fixed: the watch rule is an f-string again, and says a nearest group's count; test asserts no brace and the ROOM number (test_a_places_trips_and_school_trips_never_add_modes).
- TC-02 fixed: facts without `school_mode` keep the old words ("walking and cycling trips to school a school day"); the corridor table heads its column "Students on school routes a day" only when every count's unit is a students count, else "School trips a day" (test_the_report_page_is_written_from_the_facts_alone, test_a_corridor_s_corners_have_their_own_counts... in test_actions.py, the along-table test).
- TC-03 fixed: `_school_map` takes `only`, the counted mode; test_the_school_map_is_the_counted_mode_s (30 walk + 49 bike in one study, 30 walk in another: the map is a walking run).
- TC-04 fixed: slot words for `.trips` and `heavy_use_trips` say "to one destination or nearest-of group"; the heavy-use unit and the watch rule say the group; test asserts the LABELS words.
- TC-05 fixed: `_one_corner` applies SHOWN_TRIPS to each mode before rounding, as `_school_facts` does; test with SHOWN_TRIPS - 0.1 and SHOWN_TRIPS in both.
- Checks: make lint, make typecheck clean; pytest tests/test_city_summary.py tests/test_actions.py tests/test_narrative.py tests/test_report_edits.py -m "not slow": all pass.
- Settled: legacy facts are rebuilt on every site build, so the old-words paths exist for older facts files only; the opening and limits describe the current rule.

## Verdict, trip-count-1, round 2

- TC-01 through TC-05 resolved. I verified the numeric watch threshold in the staff report and briefing, legacy school trip units, and the rendered walking map link for the 60-walking versus 49-cycling example. The 30 + 25 nearest-group slot now allows for a group, and the corridor table suppresses 9.9 while showing 10.
- 300 selected tests passed across the actions, city summary, narrative and report edits suites. Three browser or print tests were excluded. I used synthetic inputs for the additional checks. No blocking findings remain.
- Verdict: accepted
