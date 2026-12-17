# Review: corner-change

## Current state

- Status: complete
- Next action: none; accepted in round 3
- Base commit: `494f5e60a1b8a4ef031e49e8215e957f8c3b9fd7`; snapshot: `/tmp/bsc-review/corner-change-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-change-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-change`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T06:50Z`

## Handoff, round 1

- Tree: `8d002f31612c6b18aa80e1ed811b6f38d8089ced`
- Tier: Standard
- Intended behavior and acceptance criteria: issue 414. The user asked for a per-corner test of whether bike crashes changed after a street change, as an analysis tool first; nothing is shown on the site. New check `python -m bike_safety_ca.checks.corner_change` (`src/bike_safety_ca/checks/corner_change.py`). It is an empirical Bayes before/after study per intersection:
  - **Background:** the rankings' own model (`crash_history.fit_street_model`, spread power 1), fitted on the before period's bike crashes per intersection. Its predictors are the street's other intersections' bike crashes (leave-self-out) and car crashes, so the corner's own crashes enter once, in the gamma blend.
  - **Expected after:** the blend times the trend, which is the same agency's bike crashes at every other intersection, after over before.
  - **Label by simulation** (posterior gamma rate x Jeffreys gamma trend x Poisson count): "fewer than expected since the change" when P(count <= observed) < 1/40, "more than expected" when P(count >= observed) < 1/40, else "no clear change yet". "too soon to tell" applies while fewer than `TOO_SOON`=36 months follow the change (`--too-soon`). The numbers are always given.
  - **Pooled per city:** `before_after.pooled` over the rows (expected and variance from the simulation).
  - **Reporting:** handled as in before_after (agency flags, gap month, latest month).
  - **Changes:** only `cutoff: confirmed` changes count; a later confirmed change ends the period.
  - **`--placebo YYYY-MM`:** pretend changes at the corners with most crashes before, as a calibration check.
  - **before_after.py:** now skips planned changes too (the user decided planned changes are notes only); the test and guide are updated.
- Changed areas and affected producers and consumers: new module and tests; `before_after.places_from_changes` (planned changes no longer studied, `until` only from the next confirmed change); `docs/guide.md`. No site, report or map code changes.
- Pattern inventory: planned-change handling appears in before_after (changed here) and in the city report's `recent_redesigns` and the map timeline. Those are left as they are (out of scope; a follow-up for the user).
- Verification:
  - `make check`, staged tree above: 2056 passed.
  - Run by bsc-implementer-3 on real data locally (aggregates only, not in the snapshot). Pretend changes at the 60 busiest Los Altos-area corners and the 150 busiest San Francisco corners, at 2019-01 and 2021-01:
    - "fewer" labels: 0-3%.
    - "more" labels: 2-3%.
    - Pooled index: SF 0.99 and 0.95; Los Altos 1.25 and 1.20, intervals including 1.
    - The own-past-only expectation was 1.6-2.4x what came, which is the regression to the mean the method corrects.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | no change at corners picked for their record, flat and doubled trend | test_corners_picked_for_their_record_mostly_show_no_change | caught (failed when the regression's k was badly fitted) | 4 seeds x 30 corners |
  | many changed corners do not bend the trend | test_many_pretend_changes_do_not_bend_the_trend | caught (trend 6.8x when changed corners were left out of it) | |
  | real fall reads fewer | test_a_real_fall_at_busy_corners_reads_as_fewer | caught | |
  | 1-in-40 rule | test_the_label_follows_the_one_in_forty_rule | caught | |
  | too soon | test_too_soon_until_the_months_are_there | caught | |
  | flagged agency-years | test_flagged_agency_years_are_left_out_of_both_periods | caught | |
  | other agency's crashes do not move the trend | test_the_corner_s_agency_sets_the_trend | caught | |
  | planned changes skipped (both tools) | test_changes_from_file_takes_confirmed_changes_only, test_places_from_changes_count_confirmed_changes_only | caught | |

- Settled decisions (do not re-report):
  - The user chose the four labels and the ~3-year "too soon" rule.
  - Planned changes are notes only.
  - The background is the rankings' model, not `standard_eb`. Its NB fit found almost no spread (k up to 1e7) on real data and made the pretend-change pooled index 2.0-2.5.
  - Other changed corners stay in the trend; leaving them out biased it (see the test).
  - The fit includes the changed corner as one response among thousands (it cannot move the fit much), and its prediction never uses its own count.
  - Plug-in estimate: model parameter uncertainty is not simulated.
- Known limitations and out of scope:
  - No site display, lists, tags or intake link (the user wants to see results first).
  - The city report's `recent_redesigns` still counts a planned last change from `likely_done_by` (follow-up).
  - The SF corners ranked 151-800 (1-2 crashes before) came in about 20% under expected. Labels there fired under 1.5% of the time, so they err quiet.

## Verdict, corner-change-1, round 1

- CC-01 (confirmed, blocking) in `src/bike_safety_ca/checks/corner_change.py:126–132,207–215,273`. Agency selection uses the entire history, including excluded months and events after a later confirmed change. With the default test city’s busiest placebo corner, month 60 and until 100, adding 100 agency B bike events at month 110 switched the earlier study from A to B despite identical study-period counts. Events in month 60 also switched it. Choose the agency from unflagged events in eligible months, as before_after.study does, and use that same selection for the fit cache. Handle the empty fallback explicitly. With only car events, run currently raises ValueError at idxmax before its try block.
- CC-02 (confirmed, blocking) in `corner_change.py:210–231`. The corner counts mix agencies while the trend uses just one agency. In the default test city at the busiest placebo corner, adding 12 B bike events at month 90 with (B, 2007) flagged left the selected agency A but increased after from 10 to 22 and changed “no clear change yet” to “more than expected”. Exclude flagged records by their own agency-year before fitting and counting. Align the corner counts with the reporting population used for the comparison, as in before_after.study. Test that excluded records cannot move the label.
- CC-03 (confirmed, blocking) in `corner_change.py:159–177,227–242,285`. The denominator gamma has shape ref_before + 0.5. The simulated mean has no finite expectation at ref_before = 0 and no finite variance at ref_before = 0 or 1. For verdict(2, 2, 2, 2, 0, 10, 48), seeds 0–2 gave expected counts of about 5.18 million, 1.27 million and 6.34 million. The pooled index uses those unstable moments. Guard insufficient references before pooling, report why estimates are unavailable or use a justified finite-moment estimator, and test zero and one reference crash.
- CC-04 (confirmed, blocking) in `corner_change.py:207–213,233–242,285`. A change at month 118 in the 120-month fixture has zero follow-up months. The code still assigns positive expected crashes and prints a pooled index of 0, implying a complete reduction without any observation time. The same happens when every after year is flagged. Keep the “too soon” row but exclude zero-exposure periods from inference and pooling. Cap the before window at the last observed month as well. A future change at month 150 reports 150 before months despite only 119 eligible months.
- CC-05 (confirmed, blocking) in `corner_change.py:379–382`. With neither --reporting nor a discoverable reporting table, the CLI silently uses an empty flag set. The comparison tool stops in this case (`before_after.py:340–344`). Match that behavior so missing reporting checks cannot silently produce labels.
- The staged diff passed the reverse check. All 29 before_after and corner_change tests passed. I used synthetic fixtures only. The confirmed-only filtering and later confirmed cutoff within each file item look correct.
- Verdict: changes required

## Handoff, round 2

- Tree: `dc528785e27513ee2a618f39970107c68b55c692`
- CC-01 (fixed): `main_agency(events, change, last)` chooses from the corner's bike crashes in its before and after periods only (gap months and months after `until` out), after flagged agency-years are dropped. It falls back to the city's in those months. With none it raises `ValueError`, inside `run`'s try, so the change is skipped with the reason. The same agency keys the fit cache. Tests: test_the_agency_comes_from_the_corner_s_own_periods (the B crashes at month 110 and in the gap month leave A), test_no_bike_crash_to_choose_an_agency_by_is_skipped.
- CC-02 (fixed): `run` first drops every crash whose own (agency, year) is flagged (`unflagged`), whoever reported it, before agency choice, fit, corner counts and trend. The corner and model counts stay all-agency on purpose. The model needs every intersection's crashes: a one-agency fit across a multi-agency area made other jurisdictions' corners zero, and the regression degenerated. Nearly every corner has one reporting agency. The docstring says so. Test: test_crashes_in_a_flagged_agency_year_cannot_move_the_label (your case: 12 B crashes in flagged 2007 leave after and label unchanged).
- CC-03 (fixed): `MIN_TREND = 20`. With fewer than 20 of the agency's bike crashes elsewhere before the change, the change is skipped (`ValueError` with the reason). With fewer than 20 since, `verdict` returns no estimate (expected, variance and chances NaN, range None, `estimated: False`, label "too soon to tell"). With ref_before >= 20 the Jeffreys gamma ratio has finite mean and variance. Test: test_too_few_crashes_elsewhere_to_carry_the_trend.
- CC-04 (fixed): zero months since gives the same no-estimate row, labelled "too soon to tell". `pooled` is taken over `estimated` rows only, so there is no pooled index from zero exposure. The before window is capped at `last`. Test: test_no_months_since_gives_no_estimate_and_no_pooled_index (month 118 rows; a month-150 change counts at most 119 months before).
- CC-05 (fixed): the CLI stops with the before_after message when no reporting table is found or given.
- Checks: `make lint`, `make typecheck` clean; `uv run --locked pytest tests/test_corner_change.py tests/test_before_after.py` 33 passed. The real-data pretend-change runs were repeated: unchanged figures. Jardin now reads "too soon to tell" with no estimate, because Los Altos PD has fewer than 20 bike crashes elsewhere in the 15 months since.

## Verdict, corner-change-1, round 2

- CC-02 (confirmed, still blocking for placebo selection) in `src/bike_safety_ca/checks/corner_change.py:336–343,436–445`. Fixed-corner results now ignore flagged events, but the CLI ranks placebo sites using raw events before run filters them. With the default synthetic city, --placebo 2005-01 --placebo-top 1 and a reporting table marking B/2002 as a rise, adding 100 B bike events at site 599 in month 30 changed the selected site from 355 (12 eligible before) to 599 (1 eligible before) and the pooled index from 1.36 to 0.99. Only excluded events changed. Filter the selection counts by each event’s agency-year and exclude the latest month before ranking. Preserve the original observation cutoff for run. Test that adding flagged events leaves the selected sites and pooled calibration unchanged.
- CC-01, CC-03, CC-04 and CC-05 resolved in the study and CLI. I verified gap and post-cutoff independence, a car-only input, sparse comparison counts, zero and fully flagged follow-up, a future cutoff and missing reporting tables. The original CC-02 case also passed. The rationale for fitting all agencies together is documented.
- CC-06 (confirmed, nonblocking) in `docs/guide.md` under “Did one corner change?” and the module overview. The new minimum of 20 reference crashes can skip a change before fitting or produce “too soon to tell” without an estimate after 36 months. Document both exceptions to the current promise of a label and numbers for each change.
- The staged diff passed the reverse check. All 34 focused tests passed. I used synthetic inputs and a stubbed CLI data loader.
- Verdict: changes required

## Handoff, round 3

- Tree: `5148675490dc4173cff77d5a58e9870fd03535a8`
- CC-02, placebo selection (fixed): `placebo(events, sites, month, top, flagged=())` ranks corners by the crashes `run` counts. It drops the latest month, then every crash in a flagged agency-year (`unflagged`), before ranking. The CLI passes the reporting flags. `run` keeps its own cutoff, unchanged. Test: test_pretend_corners_are_ranked_by_the_crashes_counted. In your case (100 B crashes in flagged 2002 at site 599), and with 100 crashes in the latest month at site 598, the selected corners are unchanged. Selection is unchanged, so the pooled figure is too.
- CC-06 (fixed): the module docstring and the guide now state both exceptions. A change is skipped, with the reason, when the agency has fewer than 20 bike crashes elsewhere before it. A corner reads "too soon to tell" with counts but no estimate when there are fewer than 20 since or no month since, whatever the months.
- Checks: `make lint`, `make typecheck` clean; `uv run --locked pytest tests/test_corner_change.py tests/test_before_after.py` 35 passed.

## Verdict, corner-change-1, round 3

- CC-02 resolved. The synthetic CLI selected intersection 355 and returned the same pooled index of 1.36 in all three runs, with identical output before and after adding 100 flagged events and another 100 in the latest month. The top ten also stayed unchanged when the placebo date followed the observation window.
- CC-06 resolved. The guide and module overview now explain when the minimum of 20 reference crashes causes a skip or a “too soon to tell” result without an estimate.
- The staged diff passed the reverse check. All 35 focused tests passed. I used synthetic inputs and a stubbed CLI data loader. No open findings.
- Verdict: accepted
