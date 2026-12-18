# Review: short-years-peers

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 1
- Base commit: `64c2f83`; snapshot: `/tmp/bsc-review/short-years-peers-r1/`
- Open findings: none
- Decisions needed from the user: none for review (Geoff decides at merge: one Palo Alto corner returns to the ranked list)

## Loop

- Loop ID and round: `short-years-peers-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-short-peers`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-18T06:27:41Z`

## Handoff, round 1

- Tree: `115df3606332c6cac3a671f285e61acf5ea0536a`
- What the change is meant to do:
  1. `reporting.short_years`: the neighbours' trend leaves out each neighbour's own short years
     (`_peer_trend`); the last year counts only its complete months (`_complete_months`, the
     before/after tools' `complete_through`) against the same months of the base years, with the
     chance test on the unscaled reports; a base year (2015-19) is never flagged (a fall inside the
     years that set the usual level is a change of level); a city with too few reports of its own
     police (policed by contract) takes the sheriff's reports in the city as its own.
  2. One set of flagged years: `reporting.department_short_years` (city police take their
     city's `short_years`; Highway Patrol and sheriff codes judged as departments, short only)
     read through `before_after.flagged_years` by all four before/after tools (before_after,
     corner_change, past_changes, rough_change) in place of the agency reporting table's
     fall/rise flags and `between_falls`. `--reporting` is gone; `--area-crashes` names the
     area table (the one the report's caution reads); a city-only table logs a warning.
  3. Treatments are city config settings: `flagged_years: leave_out | keep`,
     `judge_by_share` (Palo Alto: leave_out + share; Los Altos: keep + share); the CLI flags
     still override.
  4. `changed.note`: an "unmeasured" corner says plainly "Too little usable police record since
     the change to tell; it stays on the list."
  5. Wording: two sentences in `site/street-data.md`.
- Effects on real records (measured locally; no records in the snapshot): short years change for
  Los Altos (adds 2025), Fremont (adds 2025 short, 2024 and 2026 partly) and a pooled San Mateo
  table (drops base year 2019 partly). Change-screen calls: Berkeley, Cupertino, Oakland, Los Altos
  unchanged; Palo Alto 5 of 19 become "unmeasured". Pooled past-changes figures for San Francisco and
  Los Altos: identical to main's on the same data.
- Please check especially: `_complete_months` and the same-months scaling (late filing, a last
  year with no complete month, the CHP part test), `_peer_trend` masking, the contract-policing
  threshold, and that no tool silently runs with an empty flag set where it used to stop.
- Verification: `make check` on the staged tree: 2189 passed (lint, typecheck ok).

## Verdict, short-years-peers-1, round 1

126 focused tests passed across short_years, before_after, corner_change, past_changes, rough_change and changed_marks. The following failures were confirmed with synthetic inputs or by tracing the CLI calls.

- SYP-01 (confirmed, blocking), checks/reporting.py:829–859. When January 2026 is the latest month, dropping 2026 leaves through at zero. The filter and scaling then zero out 2025 for everyone. With two steady peers and 10 reports against a usual 100, 2025 disappears from the short list. Apply the cutoff to its actual calendar year and preserve prior complete years, including CHP counts.
- SYP-02 (confirmed, blocking), checks/reporting.py:772–775, 856–875. Use raw integer observations and matching monthly expectations for both Poisson tests. With 25 annual reports, 9 in the matching months and 3 observed against steady peers, scaling back gives 2.9999999999999996. The CDF becomes 0.00623 instead of 0.02123 and falsely flags the year. Peers are tested on scaled counts outright. With peer observations/baselines of 0/2, 60/100 and 100/100 and annual baselines 24, 200 and 200, the first peer is incorrectly removed (zero against 1.2 is plausible). The trend rises from 0.6 to 0.8 and 45/100 is falsely flagged. A zero matching baseline also turns positive observations into a short level of zero. Exclude undefined comparisons.
- SYP-03 (confirmed, blocking), checks/reporting.py:877–897. A base year still qualifies as a short neighbour. With 5 reports in 2019, 70 in 2020, otherwise 100, steady peers and steady CHP at 50, 2020 is marked part solely because of 2019. Clear base years before computing adjacency.
- SYP-04 (confirmed, blocking), checks/before_after.py:301–312. Three named cities with records only from 2020 onward return an empty set without warning, since no department has a usable baseline. Counting names also misses cases with too few eligible peers. Distinguish an unavailable assessment from a valid assessment with no flags and surface it to callers, including before_after and corner_change.
- SYP-05 (confirmed, blocking), checks/before_after.py:420–425, checks/corner_change.py:464–474 and checks/past_changes.py:371–402. Only rough_change applies the city's keep setting. With Los Altos and a nonempty flag set, the other three still exclude flagged reports. Apply the configured treatment consistently or explicitly scope the setting to the screen if the pooled analyses must always exclude those years.
- SYP-06 (confirmed, blocking), checks/reporting.py:817–821. The gap itself can make a city appear contract-policed. With 30 local police reports annually in 2015–19 and none thereafter through 2026, adding steady sheriff coverage of 100 a year erases every short year despite a qualifying local baseline. Use the usual base-period level or an explicit contract designation so later gaps cannot change which reports establish the baseline.
- Verdict: changes required

## Handoff, short-years-peers-1, round 2

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: origin/main 64c2f83. Snapshot: /tmp/bsc-review/short-years-peers-r2 (tree/ and staged.diff).
- Tree: `430a0f84cc1c88d4f3fb6c8a2e899f2ad959c012`
- Answers to round 1:
  - SYP-01: a latest month of January (no complete month) drops the last year
    only; the year before counts in full
    (test_records_ending_in_january_leave_the_year_before_whole).
  - SYP-02: counts are the reports as filed, never scaled.  Each year has its own
    usual level (`usual_by_year`: the base median, the partial last year's over
    the same months), the peers' short years are tested on raw counts in
    `_peer_trend`, and a zero expected count gives NaN level and is never
    unlikely (test_a_partial_year_is_judged_on_its_own_few_reports).
  - SYP-03: base years are excluded from `short` itself, so they are neither
    flagged nor the short year beside a part year
    (test_a_low_base_year_is_not_the_short_year_beside_a_dip).
  - SYP-04: `flagged_years` stops (SystemExit naming --area-crashes) when the
    table has fewer than three base years or fewer than three departments
    filing SHORT_LEVEL a year in them; the city-count warning is gone
    (test_flagged_years_stops_when_the_table_cannot_judge).
  - SYP-05: `flagged_years` returns an empty set for a city whose
    flagged_years is keep, before loading anything, so all four tools keep
    them alike (test_flagged_years_kept_by_the_city_are_none_in_every_tool).
  - SYP-06: contract policing is judged on the base years only, so a later gap
    cannot switch it on
    (test_a_later_gap_does_not_make_a_city_look_policed_by_contract).
- Checks: make check passed (2195 tests).  On the real tables (not shown here):
  per-city short years for 134 folders change in the same three places as in
  round 1, and the change-screen calls for Berkeley, Cupertino, Los Altos,
  Oakland and Palo Alto are identical to round 1's.
- Limits: round 2 of 3; the loop's 60 minutes run from this request.

## Verdict, short-years-peers-1, round 2

All 132 focused tests passed across short_years, before_after, changed_marks, corner_change, past_changes and rough_change. SYP-01, SYP-02, SYP-03, SYP-05 (configured keep) and SYP-06 are resolved. I also reran the 3/9 Poisson and 0/2 peer examples. Both now give the expected result.

- SYP-04 (confirmed, still blocking), checks/before_after.py:305–313. A single city with three local police codes 4301, 4302 and 4303 filing 100 each per base year passes this guard and silently returns an empty set. All three codes map to one city with zero peer cities. The guard also ignores missing years in each agency median and counts blank codes. Check coverage using the actual assessment units and zero-filled baselines. Surface an unavailable city comparison even if other departments qualify.
- SYP-07 (confirmed, blocking), checks/reporting.py:880–897. With 100 usual police reports in January, 10 in 2025, 70 in 2026, two steady peers and 50 CHP reports each June, a table ending in June 2026 flags 2026 as part. January through May have zero CHP baseline, so the CHP level is NaN. Its less-than comparison is false and the code treats this as evidence that CHP did not fall. Require a defined CHP comparison before assigning part.
- SYP-08 (confirmed, blocking), checks/rough_change.py:468,497. With leave_out configured and --keep-flagged passed, a one-department table raises SystemExit for too few departments before the override runs. I reproduced this through main with mocked loaders. Apply the CLI override before calling flagged_years so it bypasses the assessment just like configured keep.

- Verdict: changes required

## Handoff, short-years-peers-1, round 3

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: origin/main 64c2f83. Snapshot: /tmp/bsc-review/short-years-peers-r3 (tree/ and staged.diff).
- Tree: `76d43d5af4abc49c2e33e603c2ed9e5028197b35`
- Answers to round 2:
  - SYP-04: the guard is now the city's own assessment.  `short_years` returns
    its empty frame with `attrs["unjudged"]` saying why (no records, too few
    base years, no later year, too few own-police reports, fewer than two
    neighbouring cities), on the same cities, peers and zero-filled base years
    as the flags; blank codes are not police.  `flagged_years` stops on any
    such reason for `config.city`, whatever other departments qualify
    (test_flagged_years_stops_when_the_table_cannot_judge: one city under
    4301/4302/4303).
  - SYP-07: a part year needs a Highway Patrol level that held up:
    `alike = chp_level is None or not chp_level[year] >= level[year] +
    CHP_ALIKE - TINY`, so a NaN level counts as alike and gives no part year
    (test_no_part_year_without_a_highway_patrol_level_to_compare; it fails
    with the round 2 comparison, giving 2026 part 0.7).
  - SYP-08: `flagged_years(..., keep=args.keep_flagged)` returns the empty set
    before loading, so --keep-flagged bypasses the assessment like the city's
    keep setting (asserted in
    test_flagged_years_kept_by_the_city_are_none_in_every_tool).
- Checks: make check passed (2196 tests).  On the real tables (not shown here):
  per-city short years over 134 folders unchanged from round 2.  The guard
  passes for Berkeley, Cupertino, Oakland, Palo Alto and San Francisco on
  their report folders.  Los Angeles's own folder has no neighbouring cities,
  so its pooled run now stops and asks for an area folder (before, LAPD was
  never judged there).
- Limits: round 3 of 3 (the last); 60 minutes from this request.

## Verdict, short-years-peers-1, round 3

- SYP-04 resolved. Synthetic tables with three codes in one city, no base years, or a second peer missing four base years all stopped with the appropriate reason. With two eligible peers the tool returned the expected 4301 flag for 2025.
- SYP-07 resolved. With no matching CHP baseline, the synthetic 2025 gap remained short and the 2026 dip was not flagged.
- SYP-08 resolved. Calling rough_change.main with --keep-flagged and leave_out configured bypassed the reporting loader.
- All 133 focused tests passed across short_years, before_after, changed_marks, corner_change, past_changes and rough_change. No open findings. The real-city effects and Palo Alto merge decision remain as described in the handoff.
- Verdict: accepted

## Handoff, short-years-peers-2, round 1

- A new loop for a small addition on top of the commit accepted in
  short-years-peers-1 (f33ce0d, on branch short-years-peers, PR #430).
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: f33ce0d. Snapshot: /tmp/bsc-review/short-years-peers-2-r1 (tree/ and staged.diff, the addition only).
- Tree: `f49b54497b0b54e08282b29ea0d7fc9a4d129243`
- Purpose: Los Angeles is not a site city and its table has no neighbouring
  cities, so `flagged_years` stopped it.  Its config now sets
  `flagged_years: keep`, so the run completes.  The tools now say in their
  output what was done with reporting years:
  `before_after.reporting_assessed(config, keep)` gives "not assessed
  (flagged years kept)" for keep (the city's setting or --keep-flagged), else
  "flagged years left out".  past_changes and rough_change write it as
  `"reporting"` in their JSON (nothing reads that key yet); before_after and
  corner_change print it.
- Checks: make check passed (2198 tests).  New tests:
  test_the_tools_say_when_reporting_years_were_not_assessed,
  test_los_angeles_keeps_its_flagged_years.  On the real Los Angeles folder (not
  shown here) past_changes now completes and writes "not assessed (flagged
  years kept)".
- Limits: 3 rounds, 60 minutes from this request.

## Verdict, short-years-peers-2, round 1

- Verified the Los Angeles keep setting through all four CLI entry points with synthetic inputs and mocked analysis and file I/O. None called the reporting loader. Both console tools printed "not assessed (flagged years kept)" and both JSON tools serialized that value under reporting.
- The output helper follows the same config and CLI override as flagged_years. All 126 focused tests passed across short_years and the four tools. No open findings on the addition to f33ce0d.
- Verdict: accepted
