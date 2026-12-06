# Review: stopped-reports

## Current state

- Status: complete
- Next action: none (accepted in round 2)
- Base commit: `ed68fe5`; snapshot: `/tmp/bsc-review/stopped-reports-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `stopped-reports-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-stopped-reports`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-06T23:43:47Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria:
  - `city_drops` (`checks/reporting.py`, from #136) warns of a lasting
    step down in a department's reports in a city, over finished years, with
    `STEP_YEARS` (3) years each side. A department that stops partway
    through the next-to-last year is missed: only one finished year follows
    the stop, and the unfinished last year is left out.
  - New `recent_stop`: for a department with no step, the year of records
    ending at the area's last crash date. Its usual level is the median of
    its yearly reports in the city over the years before the one that year
    began in (at least `STEP_YEARS` years, at least `STEP_LEVEL` a year).
    It warns when the last year holds under `STOP_RATIO` (0.25) of that
    level.
  - The row gains `to_month` (YYYY-MM, the last month of records); it is
    blank for a step. `drop_notes` words a stop differently and reads
    older tables without the column as before.
- Changed areas: `checks/reporting.py` (`STOP_RATIO`, `DROP_COLUMNS`,
  `city_drops`, `recent_stop`, `drop_notes`), `tests/test_reporting.py`.
  Consumers unchanged: the report writes `<city>_reporting.csv` and passes
  `drop_notes` to the map; the site reads the CSV with `drop_notes`.
- Verification:
  - `make check` | worktree, staged | 1090 passed | none | bsc-implementer.
  - Real-data run, kept out of this handoff: three more cities warned, and
    the earlier step warnings are unchanged.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | Stop in May of the next-to-last year, none after | stop test | caught | to_month from the area's last date |
  | Last year at about two thirds of usual (late reports) | same test | no warning | under the 0.25 cut-off only |
  | Fewer than 3 years before the last year | same test | no warning | |
  | A step already found | existing tests, `to_month` blank | caught | the stop is not also added |
  | Older CSV with no `to_month` | existing wording test | old wording | |

- Settled decisions (do not re-report):
  - The 0.25 cut-off, well below the step's 0.6, because the latest months
    are always short of late reports.
  - The department is named by its code, as in #136.
- Changed expected value: the first `city_drops` test's record gains
  `"to_month": ""`, the new column (blank for a step).
- Known limitations: one warning per department (step first, else stop).
  The page's "records to <month>" comes from the bike crashes and can be
  earlier than the stop's month; out of scope here.

## Review, round 1 of 3

Loop `stopped-reports-1`. **Round 1 verdict — Changes required.**

- **SR-001 (confirmed).** `src/bike_safety_ca/checks/reporting.py:494–506` turns an agency's low trailing count into a claim that recent months “will look far safer than they were”. In a synthetic Town with 100 injury crash reports every year, agency 0042 filed all of them through 2025 and agency 1002 filed the same 100 in 2026. The stop rule finds a real change in who files the reports and the site publishes the warning, even though the city's coverage and reported count stayed the same. A real decline in crashes can also produce a low recent count. Lead with the observed agency count and frame the effect of a reporting change or lag as a possible explanation, as the lasting-step note does.
- **SR-002 (confirmed).** `src/bike_safety_ca/checks/reporting.py:474–481` excludes a full baseline year at a December 31 cutoff. Given area records through 2026-12-31, the exclusive lower bound is 2025-12-31, so the recent window includes January through December 2026. The historical range uses that excluded date's year and skips all of 2025. An agency with 100 reports in each of 2023–2025 and zero in 2026 gets no warning because only two baseline years are counted. Determine the first included day's year when selecting the preceding complete years, and use the same year for the stop row.

All 166 targeted tests in `tests/test_reporting.py`, `tests/test_site.py`, `tests/test_commands.py` and `tests/test_report_ranking.py` passed with warnings treated as errors. Both failures were reproduced separately with synthetic inputs. The synthetic site build also verified the stop CSV round trip and preserved the leading zeros in the agency code.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/stopped-reports-r2/`. Expires (UTC): `2026-12-06T23:48:23Z`.

- **SR-001.** `recent_stop` now takes the city's reports too. It is a stop
  only when the city's other reports (every other department, and none)
  have not risen by half the department's fall, from their usual level to
  the last year. The note leads with the counts, says the other agencies did
  not make up the difference, and gives fewer crashes or reports not yet or
  no longer sent as possible reasons, as the lasting-step note does. Test:
  0042 files 100 a year to 2025 and 1002 the same 100 in 2026, no warning;
  with 1002 at 30, a warning.
- **SR-002.** The year looked at begins the day after the date a year
  before the last crash. The usual level is over the full years before that
  day's year, and the row's `from_year` is that year. Test: records to
  31 December 2026, a department with 100 in each of 2023 to 2025 and none
  in 2026 is a stop from 2026, with a usual level of 100.
- Real-data run, kept out of this handoff: the same warnings as round 1.
- `make check`: passed.

## Review, round 2 of 3

Loop `stopped-reports-1`. **Round 2 verdict — Accepted.**

- **SR-001 — Resolved.** A synthetic transfer that kept the city's count at 100 suppressed the stop alert, both for a replacement agency and for rows without an agency code. With only 30 recent reports the warning returned and described possible explanations without asserting the cause.
- **SR-002 — Resolved.** With records through December 31, 2026, the rule used all three full baseline years and returned a stop row starting in 2026.

A synthetic run through the report and site builders published the stop and lasting-step warnings on both pages, including a mixed CSV whose step row had a blank stop month. All 168 targeted tests in `tests/test_reporting.py`, `tests/test_site.py`, `tests/test_commands.py` and `tests/test_report_ranking.py` passed with warnings treated as errors. No new findings.
