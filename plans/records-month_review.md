# Review: records-month

Issue #340: the yearly reporting chart calls a year partial through a month that is not the records' end.

## Current state

- Status: complete
- Next action: none; accepted in round 1
- Base commit: `ba3123c525b497ec14ad635fa748e62f4d240d79`; snapshot: `/tmp/bsc-review/records-month-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `records-month-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-records-month`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T02:23:36Z`

## Handoff, round 1

- Tree: `5f33247edd5a94f3d14c4b5bf8627476faadc52e`
- Tier: Small
- Intended behavior: a city page's `records_to` month is the area's last recorded crash. When a department stopped filing, that month comes early, and `reporting.stopped(drops, records_end)` is true: the date line already says "(one police agency stopped reporting)". The reporting check read the whole merged table, and its `to_month` is the records' real end. The yearly chart (added in #309) used the page's month, so it starred the last year as "part of a year: the records run through March 2026" when the records ran to December 2026. New `chart_to(city, to)`: when `stopped(...)` holds, it returns the latest `to_month` among the stop rows (`after == 0`, YYYY-MM) in words, and otherwise returns `to` unchanged. `city_page` passes it to `years_chart`. The date line and the drop notes are unchanged.
- Changed areas: `site/build.py` (`chart_to`, one call in `city_page`), `tests/test_site.py` (`test_a_city_page_whose_police_stopped_filing_says_so_where_its_records_end`).
- Verification: `make check` | tree above | 1861 passed | bsc-implementer-5. On the real outputs: the Alameda chart's month goes from March 2026 to December 2026 (no star); Los Altos (no stop, November 2026) keeps its star; Palo Alto is unchanged.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | stopped, records end before to_month | stopped_filing test (exampleton) | caught | December 2021, no "January to March" |
  | not stopped (records reach to_month) | same test (plainville) | caught | unchanged |
  | no reporting table | existing chart tests | caught | `to` unchanged |

- Settled decisions: the date line keeps the area's month with its "stopped reporting" note (AR-01, #191). Only the chart's month changes.
- Known limitations: none known.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, records-month-1, round 1

- Reviewer: bsc-reviewer-2

The chart uses the latest complete-stop month when the reporting check extends past the area's last record. The December case removes the partial-year marker, and an earlier final month still gets the chart's usual partial-year treatment. The date line and warning continue to use their existing inputs. The staged diff reverse-checks against the snapshot. I relied on the implementer's reported test run.

- Verdict: accepted
