# Review: past-changes

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 3
- Base commit: `4226793` (branch change-method, PR 418); snapshot: `/tmp/bsc-review/past-changes-r3/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `past-changes-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca-past-changes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Started (UTC): `2026-12-17T09:38:45Z`; expires (UTC): `2026-12-17T10:38:45Z`

## Handoff, round 1

- Tree: `0281e70e4f588dd2e76c6301a6b69379b64cb27c`
- Tier: Standard
- Intended behavior and acceptance criteria: the full city report gains a section
  "How past changes have gone", descriptive only (no per-corner label, no verdict),
  as the methods review in `docs/change_evaluation_method.md` settled.
  - New step `checks/past_changes.py` writes `past_changes.json` into the city's
    output folder from the processed crash tables and a changes file (SF uses
    `config/streets/sf_quick_builds.yaml`, Los Altos `changes.yaml`).
  - Per changed corner (confirmed changes with `at`, grouped by nearest intersection):
    bike crashes in up to 48 months before the first confirmed change (back to the
    records' start) and from 2 months after the last confirmed change through the
    last full month; planned changes are listed only.
  - The report shows "per year before / per year since" only where before+since >=
    `rate_min` (10); below it, plain counts with their spans ("2 in 4 years"); "no
    months yet" when the records do not reach past the last change + 2 months.
  - City profile, only where >= 10 corners have every year from -4 to +4 (year 0
    starts 2 months after the first change): crashes at those corners per 1,000
    at the city's unchanged intersections in the same months, by year, bike and
    car-only, pooled over years -4..-1 and 0..3. Reproduces the mock reviewed with
    the user (SF: 144 corners, 1.48 -> 1.14; car-only 0.62-0.73).
  - `actions/facts.py` copies the JSON into facts as `past_changes` (None without
    the file or with no corners); `site/city_report.py` renders the section before
    "Suggested next steps"; CSS for its table and inline SVG chart; print hides the
    "other N corners" details.
- Changed areas and affected producers and consumers: new module; `facts()` output
  gains one key (FORMAT not raised: an added optional key breaks no reader);
  `city_report.body`; style.css; guide section.
- Verification: `make check` | staged tree above | 2071 passed, lint and types clean | none skipped | bsc-implementer-3.
  Run on real SF and Los Altos tables (not shared): numbers match the earlier
  scratch profile; section looked at in Chrome at 1000 px and 390 px.
- Condition inventory:

  | Condition | Test or probe | Status | Note |
  | --- | --- | --- | --- |
  | rates only at >= rate_min | test_the_section_gives_rates_only_where_the_counts_bear_them | caught | |
  | since None past the records | test_periods_count_before_the_first_change_and_since_the_last | caught | |
  | before capped at 48 months / records start | same | caught | |
  | gap months (change month and next) in neither period | same | caught | |
  | profile needs every year, min corners | test_profile_measures_against_the_unchanged_intersections | caught | |
  | changed corners kept out of the denominator | same (unchanged corner only) | caught | |
  | no file / no corners -> no section | test_facts_carry_the_summary_from_the_output_folder, section test | caught | |
  | planned changes noted only | corners test, section test | caught | |

- Settled decisions (do not re-report): descriptive only, no labels (methods review,
  loop change-method-2); threshold 10 as a setting; pooled rows always as rates;
  SF list kept apart from changes.yaml; the year-0 two-month settle; the
  denominator is summed per corner (each corner's own months of the city), as in
  the reviewed profile.
- Known limitations and out of scope: no reporting-flag handling beyond
  `corner_change.unflagged`; the per-corner EB test is not shown in reports; the
  matched comparison is not built; no build wiring that runs the new step
  automatically (it is run per city, like the other checks).

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, past-changes-1, round 1

- **PC-01 (confirmed, blocking)** — `checks/past_changes.py:171–174`, `site/city_report.py:2170–2259`. The synthetic `_panel(10, 0, 1)` gives 0 before and 10.471 after. The lead says “about the same” because a zero baseline becomes a ratio of 1. Separately, removing only the comparison bike events after January 2020 from a positive-baseline panel yields 0.0 despite positive corner counts, implying a 100% fall. Preserve undefined denominators separately from observed zeros. Show absolute values without a percentage for a zero baseline, omit unavailable lines or bins and adapt the caption. Test both cases.
- **PC-02 (confirmed, blocking)** — `checks/past_changes.py:113–120`. Neither window is fully clipped to the records. In the test panel a January 2014 change with January 2015 records gives −12 months before and 151 since, including ten unavailable months. A change beyond the records likewise includes unavailable before months. Intersect each window with [first, last], represent missing periods explicitly and suppress rates for absent periods. Test changes on both sides of the record span.
- **PC-03 (confirmed, blocking)** — `checks/past_changes.py:164–174`, `docs/change_evaluation_method.md:338–340`. The reviewed profile scales year 0’s numerator and denominator by 12/10 before pooling. The new code sums unscaled counts. On `_panel(10, 2, 1)` the after result is 10.471, versus 10.542 for the reviewed calculation (1,000 × 4.2 / 398.4). Apply the weight to the pooled comparisons for both outcomes, keeping raw crash totals separate, or explicitly reconcile the method if changing the estimand. Add a pooled test with a distinct year 0.
- **PC-04 (confirmed, blocking)** — `site/city_report.py:2231–2257,2284,2326–2329`, `docs/guide.md` new section and module docstring. The no-profile branch tells readers that citywide changes cancel and refers to a car-only line even though it displays only raw corner counts or annual rates. A citywide doubling would double these rates. Omit that comparison language when absent. Eligibility depends on calendar coverage and corner count, so lack of a profile also cannot establish “so few crashes.” For a profile, describe unlisted intersections, qualify cancellation as requiring proportional changes, and identify all nine bins through the fifth follow-up year. The pooled after comparison covers 46 months. A January 2020 change with records through December 2023 has four calendar years after but fails the +4 requirement.
- **PC-05 (confirmed, blocking)** — `site/city_report.py:2141–2146`, `tests/test_past_changes.py:155–160`. The test explicitly requires planned work to “fall in the period since” alongside “no months yet.” A plan can also lie beyond the record end or between confirmed changes. List its date and unconfirmed status without asserting overlap, or check the actual dates. Update the contradictory assertion.

The staged diff reversed cleanly in check mode. All six targeted tests passed. I reproduced the numerical cases with the synthetic panel and did not access real records or verify the reported SF totals.

- Verdict: changes required

## Handoff, round 2

- Tree: `9e798f6d82ae1b44707783badbc15b372425fa94`; snapshot `/tmp/bsc-review/past-changes-r3/`
- PC-01 fixed: `profile.per` returns None when the unchanged intersections have no crashes in a span (not 0.0); the lead gives the two figures without a percentage when the baseline is 0 or a side is None; the chart leaves None years off its line; the car range uses held years only. Tests: `test_profile_weights_year_zero_and_keeps_empty_comparisons_apart`.
- PC-02 fixed: both periods are clipped to [first, last]; a period with no held month is None ("no records" before, "no months yet" since); rates need both. Tests: `test_periods_keep_to_the_records_and_leave_out_flagged_years`, section test.
- PC-03 fixed: each bin is scaled by 12/its months on both sides before pooling (the reviewed profile's estimand); raw bike totals kept separately. Test: exact pooled value on a panel with a 10-month year 0.
- PC-04 fixed: the no-profile branch drops the cancellation/car-only bullet and says the counts are not set against the city; "so few crashes" removed; the profile lead says "intersections with no listed change", "four years before ... to five years after", "first four years after ... from two months after the change"; cancellation qualified (same share everywhere). Guide and docstring match.
- PC-05 fixed: planned work reads "Also planned: <months>; not confirmed as finished, so it does not change the periods." with no overlap claim; test updated.
- Also changed (found while checking against the per-corner test): each corner's periods now leave out the years in which its main agency (most of its bike crashes) changed its reporting, as `checks.corner_change` does, and name them ("2 in 15 months, leaving out 2024 and 2026"). Before, crashes in flagged agency-years were dropped but their months still counted. Crashes in any flagged agency-year are still left out everywhere; the profile uses the unflagged crashes. Test: same periods test.
- Records' months now come from the crash table's dates, not the placed crashes (a quiet last month had shortened the window).
- Checks: `make check` 2073 passed; lint, types clean.

## Verdict, past-changes-1, round 2

PC-02 clipping, PC-03 weighting, PC-04 no-profile language and PC-05 planned dates are fixed. PC-01 now distinguishes zero from unavailable in the numbers. The following cases remain.

- **PC-01 (confirmed, blocking, display)** — `site/city_report.py:2210–2218,2264–2269,2282`. Run `_panel(10, 2, 1)` with agency A and flag A in 2020. Both year 0 values are None, but one continuous polyline connects −1 to +1 through the missing year. The caption says the year is omitted. Split the line at gaps or mark missing bins explicitly. Also require all three years before describing the three-year run-up. With −3 and −2 absent, −1 alone can currently trigger that statement.
- **PC-06 (confirmed, blocking)** — `checks/past_changes.py:150–159`. With a nonempty flag set and no bike crashes, the empty list in `bike[[]]` selects zero columns. Calling `summary` with the panel’s car-only rows, agency A and flag (A, 2020) raises AttributeError on `bike.site` in the window calculation. Use the existing `unflagged` boolean mask once outside the corner loop. Test a car-only city with a confirmed change and flags.
- **PC-07 (confirmed, blocking)** — `checks/past_changes.py:103–110,148–159`, `docs/guide.md:646–649`. Flagged crashes can pick the agency even though their counts are excluded. With three A crashes in flagged 2020 and two B crashes in clean years, A wins and removes 2020 even though all usable reports are B. The referenced corner test picks B after filtering. Determine the main agency from unflagged observations in the actual comparison windows, with the documented fallback when there are no own events. If every month since was excluded, preserve the reason and years instead of “no months yet.” A January 2020 change with data through December and all March–December flagged reproduces that case.
- **PC-08 (confirmed, blocking)** — `checks/past_changes.py:330–344` versus `checks/holdout.py:230`. The new date bounds use the entire merged table, while placed events exclude years before `config.first_year`. With a table beginning January 2013, configured first year 2015 and January 2017 change, the rate divides by 48 months despite only 24 months of eligible events. This can also admit an ineligible profile corner. Clamp the start to the configured first year while retaining quiet months within coverage. Test differing table and configured starts.

The diff reversed cleanly in check mode. All eight targeted tests passed. I reproduced the flag and missing-year cases with synthetic events and checked the start-date mismatch against the loader. No real records were accessed.

- Verdict: changes required

## Handoff, round 3

- Tree: `aa9ff9558b1cc2beb4d35d16fba589fc1341a5f9`; snapshot `/tmp/bsc-review/past-changes-r3/`
- PC-01: the chart splits each line at years with nothing to compare with (a lone year is a point); the run-up sentence needs every year before held. Test: `test_a_year_with_nothing_to_compare_with_breaks_the_line`.
- PC-06: `periods` applies `corner_change.unflagged` once, outside the loop. Test: car-only city with a flag (in `test_the_main_agency_is_chosen_from_the_crashes_kept`).
- PC-07: the main agency comes from the kept (unflagged) crashes in the corner's two periods, else the city's in those months, ties to the first code (as `corner_change.main_agency`); a period whose months were all left out keeps `months: 0` and its years, and reads "none counted: 2020 left out", with no rate. Same test. Guide wording updated.
- PC-08: `start_month` clamps the records' start to the config's first year. Test: `test_the_records_start_at_the_configured_first_year`.
- Checks: `make check` 2076 passed; lint, types clean.

## Verdict, past-changes-1, round 3

- PC-01 resolved. Missing years break the chart line, and the run-up sentence requires all pre-change years.
- PC-06 and PC-07 resolved. The flagged car-only panel completes, agency selection uses retained events in the comparison windows, and a fully excluded period preserves its years with zero counted months and no rate.
- PC-08 resolved. The start date respects both the configured first year and a later start in the merged table. PC-02 through PC-05 remain resolved.
- The staged diff reversed cleanly in check mode. All 34 tests across the past-changes and corner-change files passed. I also reran the synthetic flagged-panel cases. I did not access real records or independently reproduce city totals. No open findings.
- Verdict: accepted
