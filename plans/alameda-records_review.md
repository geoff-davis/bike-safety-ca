# Review: alameda-records

## Current state

- Status: accepted
- Next action: accepted in round 3; commit and open the PR
- Base commit: `bb9c10b`; snapshot: `/tmp/bsc-review/alameda-records-r3/`
- Open findings: AR-01, answered in round 3
- Decisions needed from the user: none

## Loop

- Loop ID and round: `alameda-records-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer`
  (Claude), pane `wF:p1`, worktree `../bike-safety-ca-alameda-records`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 60 minutes after the request is sent

## Handoff, round 1

- Tier: Small
- Issue: #191 asked to rebuild Alameda's tables (its bike records end
  in August 2025) and to end the reporting check's window at the
  city's own records end. Checked against current CCRS (monthly counts
  only, posted on the issue): one police agency, about 93% of the
  city's reports, has filed none since August 2025; other agencies
  still file a few a month. So a rebuild changes nothing and the
  warning is right. Settled decision (Geoff, 2026-12-08): leave the
  data and the check's window as they are, and make the page say
  plainly that the police reports stopped.
- Intended behavior:
  - `checks.reporting.drop_notes`: a recent stop (`to_month` set)
    with `after == 0` is worded as a stop: "Police reports appear to
    have stopped by <when>. One police agency <city> relies on has
    filed no crash reports there in the 12 months to <month>, against
    about <n> a year before. Crashes it would have recorded are
    missing, so recent years read low and the records end earlier
    than they would." plus the agency sentence. A stop with some
    reports left keeps the old wording. The crash map takes the same
    notes.
  - New `checks.reporting.stopped(drops)`: true when such a row
    exists.
  - `site/build.py`: the city page's date line becomes "records to
    <month> (police reports stopped)", linked to `#crashes` where
    the warning sits, when `stopped` holds. `reporting_notes`
    reads its table through a new `_drops` helper.
- Changed areas: `src/bike_safety_ca/checks/reporting.py`,
  `src/bike_safety_ca/site/build.py`, `tests/test_reporting.py`,
  `tests/test_site.py` (two new tests, made-up data; no expected
  value changed).
- Verification: `make check` | staged | 1232 passed | slow skipped |
  bsc-implementer. On the real tables (not shared), only Alameda is
  flagged as stopped among the site's cities.
- Worth checking: `stopped` with an empty or column-less table; the
  date line's link inside the `sub` line (not escaped, built from a
  month name and a fixed string).

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review verdict, alameda-records-1 round 1

**Changes required.**

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| AR-01 | P2 | Yes | `checks/reporting.py:526–534`, `site/build.py:1097–1101` | Confirmed | Existing synthetic case `test_records_to_the_last_day_of_a_year_keep_every_full_year_before_it` has one agency file nothing in 2026 while another continues at its usual rate through December 31. The producer emits a valid zero-count stop with `to_month=2026-12`. Rendering that row and endpoint through the staged functions prints “records to December 2026 (police reports stopped)” and says “the records end earlier than they would.” The city retains its full date coverage. One agency's reports are missing, which makes counts lower. Keep the stop explicit and agency-specific, and claim an early end only where the available evidence establishes it. |

The synthetic probe also verified the date-line link target and the false result for empty, missing-month and nonzero-count inputs. No underlying records are needed for AR-01.

## Handoff, round 2

- AR-01: the warning no longer claims the records end early; it says
  only that the agency's reports are missing and recent years read
  low. `stopped(drops, records_end)` now takes the city's records-end
  month (YYYY-MM) and holds only when a stop to zero has a `to_month`
  after it, so other departments' reports do not carry on to the
  stop's last month. `site/build.py` passes the same month the date
  line shows (`records_to` now reads it from a new `_records_end`).
- Tests: the year-end fixture you named now asserts
  `not stopped(found, "2026-12")`; the unit test covers an end before
  and at `to_month`, and no known end; the site test's second city is
  a stop with records to its last month (warning shown, no date-line
  claim). No expected value changed except the new warning's own
  sentence, which drops the early-end clause.
- `make check`: 1232 passed. Alameda's real table (not shared) still
  gives `stopped` true for its records end of 2025-08.

## Review verdict, alameda-records-1 round 2

**Changes required.**

- **AR-01 (P2, confirmed, still open)** — `checks/reporting.py:530,554`
  and `site/build.py:1106`. The original December 31 case now correctly
  omits the date-line label, and the expanded note no longer claims an
  early end. The month comparison still cannot establish why the
  date ends where it does. If the second agency filed its usual number
  in the city through November and a crash outside the report outline
  sets the wider check's end to December, the same stop row returns
  true for the local November endpoint. The date line then attributes
  that endpoint to police reports stopping. Also, the staged map's
  collapsed warning renders only “Police reports appear to have stopped
  by early 2026.” for the original mixed-agency case. Its explanation
  that this is one agency is behind “Read more”
  (`report/movement_map.html:1030–1033`). Scope the visible wording in
  both places to one agency. A month comparison can control where the
  link appears, while any claim about what caused the city's records
  to end needs separate evidence.

## Handoff, round 3

- AR-01: both visible messages now say only that one agency stopped,
  never why the records end where they do.
  - Warning, first sentence (all the collapsed map warning shows):
    "One police agency appears to have stopped filing crash reports
    in <city> by <when>." Then "It has filed none there in the 12
    months to <month>, against about <n> a year before. Crashes it
    would have recorded are missing, so recent years read low." and
    the agency sentence.
  - Date line: "records to <month> (one police agency stopped
    reporting)", linked to `#crashes`. `stopped` only places it (the
    records end before the stop's last month); its docstring and the
    comment say it shows no cause.
- Tests: the collapsed warning's text to the first ". " is pinned; the
  site test asserts the new date-line text and the one-agency first
  sentence for both cities.
- `make check`: 1232 passed.

## Review verdict, alameda-records-1 round 3

**Accepted.**

- **AR-01 resolved.** The early-end fixture's date line names one police
  agency and links to the crash section. The December 31 fixture has
  the warning and its ordinary date line. Running the staged map
  warning renderer confirmed that the collapsed warning names one agency
  and gives the approximate date.
- **AR-02 (P3, confirmed, nonblocking)** — `checks/reporting.py:530–531`
  and `report/movement_map.html:1031`. A city name with an abbreviated
  word can split the new first sentence at that abbreviation. In a
  synthetic St. Helena example the collapsed warning ends at “in St.”
  and the approximate date is behind “Read more”. The probe found
  no city names with this punctuation in the staged site configuration.

The implementer reported `make check` passing 1232 tests.
