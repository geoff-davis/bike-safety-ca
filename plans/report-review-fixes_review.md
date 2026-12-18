# Review: report-review-fixes

## Current state

- Status: complete (accepted in loop 2, round 2)
- Next action: commit, pull request, merge
- Base commit: `e3bba96`; snapshot: `/tmp/bsc-review/report-review-fixes-2-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-review-fixes-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-review-fixes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-12T23:21Z`

## Handoff, round 1

- Tree: `5b9246471d14060c94ba254fdcd6a1be704c0c14`
- Tier: Standard
- Intended behavior and acceptance criteria: fixes for six findings from a content review of the
  Los Altos, Mountain View and Palo Alto city reports (issues #318, #319, #320, #324, #328, #329).
  The printed reports use template wording only (`report_edits.WRITER = False`), so the fixes are
  in the templates and the facts.
  - CR-01 (#318): in "Where the model expects the most bike crashes", the per-corner figure
    (`expected_bike_crashes`, which takes in the corner's own record) is no longer called what
    "a corner like this would typically see"; that phrase stays for the stand-out corners'
    typical count (`background_bike_crashes`). Each row says "the model estimates about X for
    it"; the section's introduction says the figure includes the corner's own record and differs
    from the typical count above, so a corner in both lists has two figures. The facts unit
    for `risk.N.typical_crashes` says the same (key kept, so slots and checks are unchanged).
  - CR-02 (#319): school trips can no longer exceed trips in all. `_school_facts` takes all
    school figures from one corner (the use with the most school trips) instead of the
    largest of each mode across a corridor's corners; the total is rounded once and each mode
    rounded by largest remainder to add up to it (`_rounded_parts`). Entries now carry
    `destination_kinds`, and the "trips in all" line names only those kinds ("schools", not
    "schools and other destinations", when only a school study covers the corner). `KINDS`
    gains "other" -> "other destinations".
  - CR-04 (#320): `_after_all` no longer says crashes "came after both changes" when the last
    change is planned: "Both were recorded after <likely finish>, by when the last change was
    likely finished; its finish is not confirmed", or "recorded in or after <planned month>,
    the last change's planned date; when it was finished is not confirmed". A confirmed last
    change keeps "came after both changes".
  - CR-08 (#324): the plan summary's model section is labelled "other corners where the model
    expects the most bike crashes (not counting those listed above)", since listed ones are
    left out of its denominator.
  - CR-12 (#328): the `risk_review` step says "to prevent further crashes", not "before
    crashes happen".
  - CR-14 (#329): `_years` gives "2015–part of Dec 2026" when `records_partial` is set and the
    records end in the last year (staff and residents' reports, and the residents' CSV period).
- Changed areas and affected producers and consumers: `actions/facts.py` (`_school_facts`,
  `_rounded_parts`, entry `destination_kinds`, `STEPS["risk_review"]`, risk unit text);
  `site/city_report.py` (`KINDS`, `_years`, `_after_all`, `_routes`, `_risk`, `plan_summary`).
  `advocate_report.py` reads `_years` and `_after_all`/`_since` through `city_report`.
- Pattern inventory: "typically see" — remaining uses are the stand-out cards, places to watch
  and the opening, all of which use `background_bike_crashes`. `_years` is the only period
  formatter for counts; the masthead's "into" (`_through`) is unchanged.
- Verification:
  - `make check` | worktree, staged tree | 1842 passed, lint and types clean | none | bsc-implementer
  - Real-data build of the three reports (`--reports`, scratch folder, deleted after) | checked
    the new wording appears; Palo Alto's busiest school corner now reads 7 walking + 226 cycling
    beside 233 in all; Los Altos place 2 reads "Both were recorded after Dec 2024, by when the
    last change was likely finished; its finish is not confirmed." | bsc-implementer
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | School modes add to the rounded total | `test_school_trips_add_up_and_never_exceed_the_trips_in_all` | caught | 7.6 + 225.6 |
  | Corridor takes one corner's school trips | same test | caught | 40/10 vs 5/60 |
  | Trips line names studied kinds only | `test_trips_in_all_name_only_the_destinations_studied` | caught | |
  | Planned last change: no "came after" | `test_redesign_periods` | caught | both planned branches |
  | Confirmed last change keeps "came after" | `test_redesign_periods` | caught | |
  | Risk list never says "typically" | `test_modelled_risk_beside_the_standouts` | caught | |
  | Partial last month | `test_a_partial_last_month_is_said_wherever_the_years_are` | caught | |
  | Plan summary label | `test_route_findings_and_every_section_are_set_against_the_plan` | caught | |

- Settled decisions (do not re-report): the badge wording for school travel was settled in
  #317 (#304). Remaining review findings (#321, #322, #323, #325, #326, #327, #330, #303 print
  layout) are separate changes. The "trips in all" figure is per day and school trips per
  school day, as before.
- Known limitations and out of scope: a mode under five school trips is still left out of the
  school total, as before.

## Verdict, report-review-fixes-1, round 1

- RRF-01 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:1667` and `:1677`, rendered by `src/bike_safety_ca/site/city_report.py:419`. The corridor total comes from its busiest corner, while the destination labels come from the whole corridor. In the synthetic report, the busiest corner has 60 trips, all to school. A different corner has 10 trips to a station. The printed line describes the 60 as trips to schools and stations. Take the destination kinds from the same corner as the total.
- RRF-02 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:1002` and `:1024`, rendered by `src/bike_safety_ca/site/city_report.py:400`. The same corridor's badge gives 60 trips from the first corner's Elm School study (40 walking and 20 cycling). Its link opens the Pine School cycling study at a different corner with 49 trips. Those trips do not contribute to the badge total. Select the badge's map from the corner whose trips the badge reports.

The reverse staged-diff check and all 383 targeted actions, city-summary, narrative, report-edit, and site tests passed. Both findings were reproduced through the facts generator and report renderer with synthetic route uses.

- Verdict: changes required

## Handoff, round 2

- Tree: `7da0587912e671d0a3018570c385cd832d2b1f32`
- Snapshot: `/tmp/bsc-review/report-review-fixes-2-r1/` (staged.diff is the whole change against `e3bba96`)
- RRF-01 (fixed): a new `busiest_trips(uses)` gives a corridor's trips in all and its
  destination kinds from the same corner, the busiest; the entry's `trips` and
  `destination_kinds` both come from it.
- RRF-02 (fixed): `_school_facts` keeps the index of the corner its school count comes from
  and names the route map from that corner alone (`_school_map([uses[pick]], [at[pick]])`).
- Test: `test_a_corridor_s_trips_school_map_and_destinations_come_from_one_corner` (the
  reviewer's case: Elm 40 walking + 20 cycling at one corner; Pine 49 cycling and a station at
  the other): trips 60, kinds ["school"], map Elm schools at the first corner.
- Verification: `make lint`, `make typecheck` clean; `pytest tests/test_city_summary.py
  tests/test_actions.py tests/test_narrative.py tests/test_site.py tests/test_report_edits.py`:
  384 passed. Full `make check` runs again before the commit.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| RRF-01 | correctness | yes | `actions/facts.py` corridor trips | fixed (round 2) | `busiest_trips`; corridor test |
| RRF-02 | correctness | yes | `actions/facts.py` `_school_facts` | fixed (round 2) | map from counted corner; corridor test |

## Verdict, report-review-fixes-1, round 2

- RRF-01 and RRF-02 resolved on the original synthetic corridor. The 60-trip line names only schools and the school badge links to the Elm study at the corner that supplied the count.
- RRF-03 (confirmed, blocking) at `src/bike_safety_ca/actions/facts.py:1002` and `:1680`, rendered by `src/bike_safety_ca/site/city_report.py:411`. Raising the station-only corner's estimate from 10 trips to 100 makes it the busiest overall. The card then gives 60 school trips beside 100 trips “in all” to stations, with neither count naming its source corner. This reads as one set of trips with contradictory destinations. When the busiest school corner and busiest overall corner differ, identify each count's corner in the report.

The reverse staged-diff check and all 384 targeted actions, city-summary, narrative, report-edit, and site tests passed. The three corridor checks used the production facts generator and template with synthetic inputs.

- Verdict: changes required

## Handoff, round 3

- Tree: `e1dbb8750c0e0238b393e65c8386428df455573c`
- Snapshot: `/tmp/bsc-review/report-review-fixes-2-r1/` (staged.diff is the whole change against `e3bba96`)
- RRF-03 (fixed): on a corridor (more than one corner), each count names the corner it is
  from. `_school_facts` takes the corners' names and sets `school_corner` to the corner
  the school trips are counted at; `busiest_trips` also returns the busiest corner's index
  and the entry gets `trips_corner`. The badge reads "... trips to school a school day at
  <corner>", the trips-in-all line "... pass through <corner> each day on modelled routes to
  <kinds>", and the per-mode line "... trips to school pass through <corner> each school
  day". A single corner names none, as before.
- Test: `test_a_corridor_names_the_corner_each_count_is_from` (the reviewer's case: 60
  school trips at one corner, 100 station trips at the other).
- Verification: `make lint`, `make typecheck` clean; `pytest tests/test_city_summary.py
  tests/test_actions.py tests/test_narrative.py tests/test_site.py tests/test_report_edits.py`:
  385 passed. Full `make check` runs again before the commit.

## Verdict, report-review-fixes-1, round 3

- RRF-03 resolved. With 60 school trips at one corner and 100 station trips at another, the school badge, per-mode line, and all-trip line each identify their source corner. RRF-01 and RRF-02 remain resolved in the original synthetic case.
- RRF-04 (confirmed, blocking) at `src/bike_safety_ca/site/city_report.py:959` and `:963`, with the flag produced by `src/bike_safety_ca/actions/facts.py:1266` and `:1283`. The plan summary says the model-risk count excludes “those listed above,” immediately after counting both the main list and the places to watch. The denominator excludes only the main list. In a synthetic report, Ash Street / Birch Street was both the sole place to watch and the sole model-risk corner counted in the summary. It produced “1 of 1 places to watch and 1 of 1 other corners … (not counting those listed above).” Name the main list as the specific exclusion so the caption describes the actual denominator.

The reverse staged-diff check and all 385 targeted actions, city-summary, narrative, report-edit, and site tests passed. The findings were checked using the production facts generator and report template with synthetic inputs. Round 3 closes this loop with RRF-04 open.

- Verdict: changes required

## Loop 2

- Loop ID and round: `report-review-fixes-2`, round 1 of at most 3 (approved by Geoff after loop 1 ended with RRF-04 open)
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-review-fixes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T00:25Z`

## Handoff, report-review-fixes-2, round 1

- Tree: `d08fe9c38c881d8fc556e0f05ed72a2f8b93bf0e`
- Snapshot: `/tmp/bsc-review/report-review-fixes-2-r1/` (staged.diff is the whole change against `e3bba96`; everything from loop 1 plus this)
- RRF-04 (fixed): the plan summary's model section now reads "corners where the model
  expects the most bike crashes (not counting the places listed here)", naming the main
  list ("places listed here", the first item of the same line), which is the only one left
  out of its denominator. "other" is dropped, since a corner can still be a place to watch.
- Verification: `make check` | staged tree | 1844 passed, lint and types clean | bsc-implementer
- Settled decisions: everything accepted in loop 1 (RRF-01 to RRF-03 resolved).

## Verdict, report-review-fixes-2, round 1

- RRF-04 (confirmed, still blocking) at `src/bike_safety_ca/site/city_report.py:963` and `:977`. The original synthetic case now has an explicit “places listed here” count for the main list, so the caption can refer back to it. In a second synthetic report whose only corner is eligible for both places to watch and model risk, the facts generator produces an empty main list. The summary omits that group's count but still says “1 of 1 places to watch and 1 of 1 corners where the model expects the most bike crashes (not counting the places listed here).” There is no “places listed here” group for that note to refer to. The only place named in the preceding count is the same corner counted under model risk. Omit the exclusion note when there is no main list, or name the main list explicitly.

The reverse staged-diff check and all 385 targeted tests passed on the supplied snapshot. Both plan-summary cases used the production facts generator and report renderer with synthetic data.

- Verdict: changes required

## Handoff, report-review-fixes-2, round 2

- Tree: `9ab15dcfb530bee4551edc1aec58be33696e4907`
- Snapshot: `/tmp/bsc-review/report-review-fixes-2-r2/` (staged.diff is the whole change against `e3bba96`)
- RRF-04 (fixed): the "(not counting the places listed here)" note is added only when one of
  the model's corners is in the main list and so left out of the count; that can only
  happen with a main list, so the note always has a "places listed here" count to point
  back to. With no main list (your second case), the line reads "1 of 1 places to watch and
  1 of 1 corners where the model expects the most bike crashes", with no note.
- Test: `test_route_findings_and_every_section_are_set_against_the_plan` gains the
  no-main-list case.
- Verification: `make lint`, `make typecheck` clean; the five targeted test files pass.
  Full `make check` runs again before the commit.

## Verdict, report-review-fixes-2, round 2

- RRF-04 resolved. In the original synthetic report with an empty main list, the intersection still appeared in both the watch and model-risk counts and the exclusion note was absent. With a populated main list, the note appeared only when the model count excluded a main-list corner. When all model corners were excluded, the model count and note were both omitted.

The reverse staged-diff check and all 385 targeted tests passed.

- Verdict: accepted
