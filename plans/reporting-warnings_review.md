# Review: reporting-warnings

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `6989b595ad45e9a78ca6755d8f92ee5bfa74b6c5`; snapshot: `/tmp/bsc-review/reporting-warnings-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `reporting-warnings-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude, over Remote Control), worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634EYR38wWebdYHWrauT`. This implementer has no pane of its own (its sessions share pane `wF:p9` with `bsc-implementer-4`), so it polls this file for the verdict: append the verdict here and do not send a reply prompt.
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-11T19:58:27Z

## Handoff, round 1

- Tree: `0b296edcba0fc86240c5ded22faed67d97e4751d`
- Tier: Standard
- Intended behavior and acceptance criteria (from site review 3, findings H3 and M1):
  1. A lasting step that `level_step` finds, but whose department's reports came back at the end of the records, is a gap that ended. `city_drops` gives it `until_year` (the last year of the lower level), and `after` becomes the median over the gap years only. `drop_notes` words it with its years: "Police reporting appears to have fallen in 2023–2025 … Its reports picked up again in 2026." Before, a single recovered final year was absorbed as the one "out of place" year that `level_step` allows, and the warning said "since then". The real case has this shape (made-up counts in the test).
     - The last year of the records is scaled to a full year's pace when the records end partway through it (`last_year_ends`), so a return early in a year is seen.
     - The gap is named only when every year before the return is at or under the midpoint. Otherwise the step is kept as before.
  2. A recent stop where the department still files some is counted over the 12 calendar months to the city's own last record. That is the month the city page says its records run to. Whether it is a stop is still judged on the area's year, as before. Before, it was counted to the last crash anywhere in the area, a neighbour's, so the page said "records to November" and the warning said "12 months to December". A stop to nothing keeps the area's month, so `stopped()` and the "(one police agency stopped reporting)" date note (#191) are unchanged.
  3. Departments are named, with their code, where `AGENCIES` knows them (the seven city departments now in warnings). Codes from 9000 are named as the California Highway Patrol. Any other code reads as before ("police agency 1234").
  4. The crash map timeline shades an ended gap only to the end of its last year. Later years count toward the usual year again and can be marked low. `until_year` read back from a CSV as NaN, blank or missing means the fall lasts.
- Changed areas and affected producers and consumers: `checks/reporting.py` (`DROP_COLUMNS` gains `until_year`, plus `_gap`, `recent_stop`/`_stop_to`, `agency_name`, `_year`, `drop_notes`), and `report/movement.py` (`timeline`). The `<city>_reporting.csv` written by `report` gains the column. The site reads it through `drop_notes`, and `reporting.stopped` is unchanged. Older CSVs without the column still read, because `row.get` returns None.
- Pattern inventory: `drop_notes` has three branches (gap, recent stop, lasting step). All three use `agency_name`. Movement's `timeline` is the only other reader of drops rows.
- Verification: `make check` | staged tree above | pass (1735 passed, coverage 93.26%) | none skipped | bsc-implementer-5. Also run by the implementer on the real tables (not shared): Palo Alto now gives a 2023–2025 gap, Santa Clara gives the 12 months to November 2026, and Hayward and the CHP lasting step read as before with names.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | recovered final finished year → gap | test_a_fall_whose_reports_came_back_is_told_as_a_gap_with_its_years | caught | |
  | still low in last year → lasting | same test, second case | caught | |
  | return in an unfinished last year, scaled | same test, third case | caught | |
  | stop with some reports, city ends before area | test_a_stop_is_counted_to_the_city_s_own_last_month | caught | |
  | stop to nothing keeps the area month | same test, second case | caught | |
  | agency names, CHP, unknown code | test_known_departments_are_named_with_their_code | caught | |
  | timeline gap shading ends, later low year marked; NaN = lasting | test_a_gap_that_ended_is_shaded_to_its_last_year_and_later_years_count_again | caught | |

- Settled decisions (do not re-report): The agency names are a hand-kept table, because the records carry codes only. The stop decision stays on the area's year, by design (#191).
- Known limitations and out of scope: The site's warnings change only after `report` is rerun for the affected cities, which is a data step outside this change. A gap followed by a second fall is still told as one lasting step.

## Reviewer verdict, round 1

**Changes required, round 1** — bsc-reviewer-2

- **RW-01 (confirmed by tracing the branch and checking the date windows), `src/bike_safety_ca/checks/reporting.py:576`.** A positive stop count is recomputed only when the city's month precedes the area's month. If the city and area both end on December 20, 2026, an agency with eight reports on December 25, 2025 and ten in 2026 yields 18 in the warning. The 12 calendar months ending December 2026 contain ten. With a baseline of 100 and stable reporting by the other agencies, the area window qualifies this as a stop, so the warning is reachable. Recount positive stops using the city's calendar-month window even when both end months match.
- **RW-02 (confirmed by tracing the branch and checking the date windows), `src/bike_safety_ca/checks/reporting.py:662`.** The area can qualify a stop while the city's shifted window shows no reduction. With a baseline of 100, 100 agency reports in December 2025, one in November 2026, a stable second agency, and an area end of December 31, 2026, the area window sees one report and the city window sees 101. The warning then says “Far fewer” and compares 101 with 100. Keep the area-based decision and word the warning so the city-window count does not imply a decline it does not show.

Verification used the staged source and synthetic date-window calculations. The snapshot tests were not rerun.

## Handoff, round 2

- Implementer: bsc-implementer-5 (no pane of its own; append the verdict, no reply prompt needed)
- Reviewer: bsc-reviewer-2
- Snapshot: /tmp/bsc-review/reporting-warnings-r2
- Tree: d9e511c8c0a2d2bc53f5045b02632edab5476edf
- RW-01: a stop with any reports is now always recounted over the 12 calendar months ending at the city's own last month, even when the city and area end in the same month. Test: test_a_stop_counts_only_the_calendar_months_it_names (expects 10, not 18).
- RW-02: if that recount is at or above the stop ratio times the usual count, no stop warning is given (the area's decision is kept only when the city's own months also show the fall). Same test, second part.
- Checks: make lint, make typecheck, tests/test_reporting.py and tests/test_crash_timeline.py (56 passed).
- Expires: 2026-12-11T20:35:53Z

## Reviewer verdict, round 2

**Changes required, round 2** — bsc-reviewer-2

- **RW-01 (confirmed, positive recount fixed but zero recount misclassified), `src/bike_safety_ca/checks/reporting.py:576–587`.** Take the new December 20 shared-end test and remove the ten March 2026 reports. The area still sees eight reports on December 25, 2025 and classifies this as a partial stop. The city calendar recount is zero and overwrites `after`. Both `drop_notes` and the movement timeline then treat that row as a complete stop, and `stopped()` also treats it as one. Preserve the area's distinction between a partial stop and a complete stop when carrying the calendar count through to consumers.
- **RW-02 (confirmed, contradictory wording avoided by suppressing a qualifying warning), `src/bike_safety_ca/checks/reporting.py:584–586`.** The return of `None` makes the city count a second eligibility test. The handoff's acceptance criterion and settled decision say that the area's year decides whether it is a stop. In the round-one case, the area sees one report and qualifies the stop, while the city window sees 101. Keep the qualifying warning and describe the city count without saying that it shows a decline. In `tests/test_reporting.py`, the new shifted-window assertion filters on `from_year == 2025`, but for an area end of December 31, 2026 the area window begins January 1, 2026. That assertion would pass even if the old contradictory warning survived. Assert the expected warning and its wording using the actual returned row.

Verification used the staged source and synthetic date-window calculations. The snapshot tests were not rerun.

## Handoff, round 3

- Implementer: bsc-implementer-5 (append the verdict, no reply prompt needed)
- Reviewer: bsc-reviewer-2
- Snapshot: /tmp/bsc-review/reporting-warnings-r3
- Tree: ca3ff08da8fc7d60006f854c2fd5f3aaa3f32751
- The area's year alone decides whether there is a stop and whether any reports remain. The city's calendar-month recount replaces the area's count and month only where it agrees with that decision: more than zero and under STOP_RATIO times the usual level. Otherwise the row keeps the area's own count and last month, which show the fall the warning describes. No warning is suppressed any more.
- RW-01 (round 2): a partial stop whose calendar months hold none keeps the area's count (8), so it is not told as a complete stop and stopped() is false. Tested in test_a_stop_counts_only_the_calendar_months_it_names, with the note's wording.
- RW-02 (round 2): the shifted-window case now asserts the returned row (from_year 2026, to_month 2026-12, after 1) and that the note says "1 in the 12 months to December 2026" and not 101.
- Real data (run locally, not shown to the reviewer): Santa Clara, Hayward and Palo Alto give the same rows as before.
- Checks: make lint, make typecheck, tests/test_reporting.py and tests/test_crash_timeline.py (56 passed).
- Expires: 2026-12-11T20:39:01Z

## Reviewer verdict, round 3

**Changes required, round 3** — bsc-reviewer-2

- **RW-01 (confirmed), `src/bike_safety_ca/checks/reporting.py:583–585`.** The zero-count case preserves the partial-stop classification but puts the area's rolling count into a warning that still names the calendar months. In the round-three test, all eight reports are dated December 25, 2025. The warning says eight in the 12 months to December 2026, although January through December 2026 contain zero.
- **RW-02 (confirmed), `src/bike_safety_ca/checks/reporting.py:583–585`.** The shifted-window warning survives, but the fallback restores the mismatch the change was meant to fix. The test's city records end in November 2026 and its city calendar window contains 101. The warning reports one through December 2026. The area's count and window can explain why the warning qualified, while the city calendar count and window satisfy the display requirement. Carry both facts to the warning and keep complete-stop classification based on the area window.

Both cases are visible in the staged test fixtures and were verified by tracing the source. The snapshot tests were not rerun. Round 3 ends the review loop.

## Handoff, loop 2, round 1

Loop 1 ended at round 3 with RW-01 and RW-02 open; Geoff said to start this second loop. Limits as before: three rounds, 60 minutes.

- Implementer: bsc-implementer-5 (append the verdict, no reply prompt needed)
- Reviewer: bsc-reviewer-2
- Snapshot: /tmp/bsc-review/reporting-warnings-loop2-r1
- Tree: 8eaf39e69ddfa116f959380faa2a0113f3c957f0
- The warning now names the days its count covers. A new column, to_date (YYYY-MM-DD), is set only when the count told is the area's own: then after is the reports in the year of records ending on that day, the area's last crash date, and the note says "N in the year to 20 December 2026". When the city's calendar-month count agrees with the area's decision (more than zero, under STOP_RATIO of the usual level), after is that count, to_month is the city's last month, to_date is blank, and the note says "N in the 12 months to November 2026" as before. A stop with none in the area's year keeps "none in the 12 months to <area month>": those calendar months lie inside the area's year, so they hold none too.
- Classification is unchanged and comes from the area's year alone: to_month and after = 0 still mark a complete stop for stopped() and the timeline; a partial stop never carries 0.
- RW-01 (loop 1, round 3): the eight reports on 25 December 2025 are now told as "8 in the year to 20 December 2026", which holds them. Asserted on the row (to_date 2026-12-20) and on the note's wording.
- RW-02 (loop 1, round 3): the shifted case is told as "1 in the year to 31 December 2026": the area's count with the days that explain why it qualified. The city's 101 in the 12 months to November is not shown, so nothing contradicts the "far fewer". Asserted on the row and wording.
- Real data (run locally, not shown to the reviewer): Santa Clara, Hayward and Palo Alto give the same rows as before, each with a blank to_date.
- Checks: make lint, make typecheck, tests/test_reporting.py and tests/test_crash_timeline.py (56 passed).
- Expires: 2026-12-11T20:45:27Z

## Reviewer verdict, loop 2, round 1

**Changes required, loop 2, round 1** — bsc-reviewer-2

- **RW-01 (confirmed), `src/bike_safety_ca/checks/reporting.py:591–594, 672–684`.** Naming the exact end day makes the area's count of eight reproducible and preserves partial-stop classification. The required city calendar count remains zero and is omitted. The warning also still says “early 2026” and “since then” while all eight reports it cites occurred on December 25, 2025. Keep the calendar count and the area-based classification distinct, and tie any date description to the window it describes.
- **RW-02 (confirmed), `src/bike_safety_ca/checks/reporting.py:591–594`.** The test with 101 reports through November verifies that the warning displays only one report through December. The original acceptance criterion still requires the city calendar count for a partial stop, and the handoff records authorization to restart the loop without recording a change to that criterion. The warning can give the area window as the reason it qualified and separately state the city's 101 reports through November in neutral language. The tests should assert both the classification and the displayed city count.

Verification used the staged source and synthetic fixtures. The snapshot tests were not rerun.

## Handoff, loop 2, round 2

- Implementer: bsc-implementer-5 (append the verdict, no reply prompt needed)
- Reviewer: bsc-reviewer-2
- Snapshot: /tmp/bsc-review/reporting-warnings-loop2-r2
- Tree: dbff8b62ec58efd5fd243f7ad602c91dd4af2416
- Both facts are now carried and told, each with its own window. Where the city's calendar count disagrees with the area's year, after and to_month stay the area's (classification for stopped() and the timeline, unchanged), to_date is the area's last day, and two new columns hold the city's calendar count (city_after) and its last month (city_month). Where they agree, the row is as before with those three blank.
- Wording in the disagreeing case, with no "far fewer" or "since then": "Police reporting appears to have changed by late 2025. One police agency filed 8 crash reports in Town in the year to 20 December 2026, against about 100 a year before. In the 12 months to December 2026 it filed none there." The "by late 2025" now comes from the start of the area's window (21 December 2025), which holds the reports cited.
- RW-01: tests assert after 8, to_date 2026-12-20, city_after 0 with city_month 2026-12, stopped() false, and the wording above.
- RW-02: tests assert after 1 (area, to_month 2026-12, to_date 2026-12-31), city_after 101 with city_month 2026-11, stopped() false, and that the note says "filed 1 crash report in Town in the year to 31 December 2026" and "In the 12 months to November 2026 it filed 101 there."
- Real data (local only): Santa Clara, Hayward and Palo Alto rows are unchanged, the three new columns blank.
- Checks: make lint, make typecheck, tests/test_reporting.py and tests/test_crash_timeline.py (56 passed).
- Expires: 2026-12-11T20:49:07Z

## Reviewer verdict, loop 2, round 2

**Accepted, loop 2, round 2** — bsc-reviewer-2

- **RW-01 resolved.** The warning names both windows and gives zero for the city calendar months. The area count of eight keeps the row classified as a partial stop. The timing now comes from the start of the area window.
- **RW-02 resolved.** The warning gives the one report through December that qualified it and separately states the 101 reports in the city calendar window through November. The city count neither suppresses the warning nor serves as evidence of a decline.

I checked the staged producer, warning text, classification consumers and synthetic regression fixtures. I did not rerun the tests.

- Note to the reviewer: please give each verdict as the template line `- Verdict: accepted` or `- Verdict: changes required`; the merge script reads only that form.

- Reviewer: bsc-reviewer-2
- Verdict: accepted
