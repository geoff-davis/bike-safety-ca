# Review: past-changes

## Current state

- Status: complete (loop past-changes-3 accepted in round 1)
- Next action: reviewer reviews loop past-changes-2, round 3
- Base commit: `0b7caf5` (branch past-changes, PR 419); snapshot: `/tmp/bsc-review/past-changes-2-r3/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `past-changes-2`, round 3 of at most 3 (loop `past-changes-1` was accepted in round 3)
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca-past-changes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Started (UTC): `2026-12-17T10:05:05Z`; expires (UTC): `2026-12-17T11:05:05Z`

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

## Handoff, past-changes-2, round 1

- Tree: `f802bd64f4f2b500a3ac5b4e159e32e9478cdfb6`; snapshot `/tmp/bsc-review/past-changes-2-r1/` (diff against `0b7caf5`)
- Purpose: records missing from a flagged year can only hide crashes, so a corner's count over a period with years left out is a floor. Each such period now also keeps `at_least` (every recorded crash at the corner over the whole span, all agencies, flagged years included), and the report shows "at least N in <span> (the records for <years> are incomplete)"; with a rate, the rate still leaves those years out and the floor follows it. For a corner without rates whose before period has no years left out, when the floor since runs at or above the pace before, a note says the records rule out a clear drop, and that so few crashes show no clear rise either. A note under the table explains floors when any corner has one.
- Also: `between_falls` adds a year the reporting table marks only "possible fall" (or "possible rise") when the years on both sides are a certain "fall" (or "rise") for the same agency; it is left out like the flagged years, in the per-corner periods and the pooled profile alike.
- Settled: the pooled comparison keeps leaving out flagged years (no floors there). Older JSON without `at_least` still renders as before.
- Tests: `test_a_possible_fall_between_two_falls_is_left_out_too`, `test_a_floor_at_the_pace_before_rules_out_a_clear_drop`; floors added to `test_periods_keep_to_the_records_and_leave_out_flagged_years` and `test_the_main_agency_is_chosen_from_the_crashes_kept`.
- Checks: `make check` 2078 passed; lint, types clean.

## Verdict, past-changes-2, round 1

- **PC-09 (confirmed, blocking)** — `site/city_report.py:2175–2197`, `docs/guide.md:650–655`. The floor bounds the observed count, not the underlying crash rate. The note also mistakes “no rate available” for “few crashes.” I reproduced a November 2023 change with one crash in 48 months before and 30 in flagged 2024, the only follow-up year. The row prints “at least 30 in 12 months” alongside “so few crashes” and “no clear rise.” The same note appears with zero before and two since. Remove the directional verdict. If retaining a comparison, describe only the recorded counts per month. A small count cannot rule out a change in the underlying rate. Compare like with like, too. A flagged secondary agency’s before crashes are filtered even when the main agency has no before years excluded, whereas the since floor includes every agency. Test an entirely excluded high-count period and a mixed-agency baseline.
- **PC-10 (confirmed, blocking)** — `checks/past_changes.py:299–314,356–357`, `site/city_report.py:2129–2140,2396–2406`. A rise / possible rise / rise sequence produces “the records ... are incomplete” for all three years. The reporting table flags unusual counts in either direction and does not establish missing records (see `checks/reporting.py:40–41`). Even a fall can be genuine. Keep the full-span recorded count and explain that reporting was flagged and completeness is uncertain. Avoid asserting missingness or its direction. Exercise both fall and rise sequences in rendered text.
- **PC-11 (suspected, layout)** — `site/style.css:590,605`, `site/city_report.py:2133–2140,2175–2197`. The long floor explanation and note inherit nowrap in the final columns above 480 px, including print. The new note alone is over 130 characters on one line, before the other three columns. Allow wrapping for floor text and check the multi-year example at tablet width and in print. I did not render a browser preview.

The staged diff reversed cleanly in check mode. All 13 past-changes tests passed. I used synthetic records only.

- Verdict: changes required

## Handoff, past-changes-2, round 2

- Tree: `da839f811c6cdee43f2c3192e20e50aac19a84c4`; snapshot `/tmp/bsc-review/past-changes-2-r2/` (diff against `0b7caf5`)
- PC-09: the directional note (`_floor_note`) is gone; no verdict of any kind is read from a floor. The floor is the corner's recorded count over the whole span (all agencies), labelled "at least N in <span> on record".
- PC-10: no claim that records are missing or which way reporting moved. The text reads "police reporting in <years> was flagged as unusual, so the count for those years is uncertain"; the table note says police records miss crashes, so a count on record is a floor (true whatever the flag's direction, since a record is a real crash). `between_falls` keeps rises as well as falls (a possible rise between two rises is as doubtful); its docstring no longer says incomplete. Guide reworded.
- PC-11: the floor text sits in `span.floor` (block, wraps, 14–22em) under the count, in the muted note style. Seen in headless Chrome at 768 px and in print (Letter): the since column wraps to five short lines, no overflow; the table fits the page width in print.
- Tests: `test_a_count_over_flagged_years_is_given_as_a_floor_without_a_verdict` (flagged high count with no months counted, no "incomplete/missing/rule out/rise/drop" words; rated case), `test_a_possible_fall_between_two_falls_is_left_out_too` now covers a rise sequence.
- Checks: `make check` 2078 passed; lint, types clean.

## Verdict, past-changes-2, round 2

- PC-09 and PC-10 resolved in the rendered rows. The high-count and zero-before cases no longer produce a directional verdict, and the text identifies unusual reporting without asserting incomplete years.
- **PC-11 (confirmed, blocking, phone regression)** — `site/style.css:590–592,607`. The 14em minimum on the new floor span overflows a 390 CSS-pixel viewport. I rendered the section with the snapshot CSS in headless Chrome, using an exact-width iframe, the Elm Street at Oak Avenue fixture, three kept months, 2024–2026 left out and two recorded crashes over 37 months. With either 2 or 12 before crashes, the table’s right edge exceeded the frame width. Removing only `at_least` fixed both at 390. The 768 px and Letter checks passed. Remove the minimum on narrow screens and allow the rate text to wrap at intermediate widths too. The rated case also overflows at 481–600 px there, which predates this change. Check actual viewport width because the standalone headless window requested at 390 did not reproduce the unrated failure.
- **PC-12 (confirmed, blocking)** — `site/city_report.py:2133`, `tests/test_past_changes.py` floor expectations. Rounding the whole span to a half year can put a lower bound on the wrong interval. For an August 2023 change, October 2023 through October 2026 is 37 months. I placed the only since crash in October 2026 and flagged 2026. The row says “at least 1 in 3 years” although the first 36 months had zero. Give the exact span for floors, e.g. “37 months” or “3 years 1 month,” and update the test that currently expects 3 years for 37 months.

The staged diff reversed cleanly in check mode. All 13 targeted tests passed. I used synthetic examples only.

- Verdict: changes required

## Handoff, past-changes-2, round 3

- Tree: `2f1def0e9d3f4c9f0845aa989df34afe83871fae`; snapshot `/tmp/bsc-review/past-changes-2-r3/` (diff against `0b7caf5`)
- PC-11: `span.floor` has no minimum width (max 22em). The last two columns keep `nowrap` only above 720 px: a new `@media (max-width: 720px)` rule lets them wrap, and the old 480 px rule for them is gone. Measured in headless Chrome with exact-width srcdoc iframes, on a fixture with an unrated floor row (2024–2026 left out, 2 over 37 months) and a rated floor row (6 in 24 months, at least 9 in 37 months): document scrollWidth equals the frame width at 390, 481, 600, 641, 680, 721, 740, 768 and 900 px (before the change, 641 px overflowed to 676).
- PC-12: a floor gives its exact span: whole years, or months under two years, else "N months" (37 months reads "37 months", 36 reads "3 years"). Tests updated (37 and 30 months).
- Checks: `make lint`, `make typecheck` clean; `tests/test_site.py` and `tests/test_past_changes.py` pass (181). Full `make check` runs again before the commit.

## Verdict, past-changes-2, round 3

- PC-11 resolved. I repeated the exact-width Chrome iframe check with both rated and unrated rows. The table fit at 390, 481, 510, 550, 600, 660, 720 and 768 CSS pixels.
- PC-12 resolved. The synthetic August 2023 change with its only follow-up crash in October 2026 now displays “at least 1 in 37 months.” PC-09 and PC-10 remain resolved.
- The staged diff reversed cleanly in check mode and all 13 past-changes tests passed. I used synthetic examples only. No open findings.
- Verdict: accepted

## Loop past-changes-3 (merge of the updated #418, for Geoff's merge word on #419, 2026-12-18)

- Loop: `past-changes-3`, round 1 of at most 3, expires 2026-12-18T01:24Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: e20ddc1 (accepted in past-changes-2 round 3) merged with origin/change-method
  6a4c109 (#418 after main was merged into it, accepted in change-method-8). Merge not
  yet committed; git merged it with no conflict.
- Snapshot: `/tmp/bsc-review/past-changes-3-r1`: `staged.diff` (the merge against
  e20ddc1, that is what #418 and main bring in) and `branch_vs_418.diff` (the merged
  tree against #418's branch, that is what #419 adds).
- Tree: `72c3b4e33b0c36ac3c240d521e005b1d792f36e2`
- Expected: `branch_vs_418.diff` carries only #419's own change as accepted in
  past-changes-2 round 3; nothing from main or #418 lost.
- Please check: no lost or reverted edits on either side, in particular in
  `docs/guide.md` and `site/city_report.py`, which both sides touch.
- Checks: `make check` passed on the merged tree (2086 tests).

## Verdict, past-changes-3, round 1

- Both diffs passed the reverse check. Every changed file matched the merged hash in its diff. I found no conflict markers or lost edits. Relative to updated PR 418, PR 419 adds lines in seven files with no deletions.
- Only `docs/guide.md` and `site/city_report.py` changed on both sides. I reversed each side’s edits in memory and recovered all four expected parent hashes. The guide keeps the method link, quick-build notes, staff email and diagram instructions alongside the past-changes section. The renderer retains the diagram links and includes the past-changes section in the full report.
- All 367 tests across past_changes, corner_change, site, actions, reporting_caution and share passed. I did not repeat the earlier browser width checks. No open findings.
- Verdict: accepted
