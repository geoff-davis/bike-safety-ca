# Review: map-records-to

## Current state

- Status: ready for reviewer
- Next action: accepted in round 2; commit and open the PR
- Base commit: `796884f`; snapshot: `/tmp/bsc-review/map-records-to-r2/`
- Open findings: MR-01, answered in round 2
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-records-to-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer`
  (Claude), pane `wF:p1`, worktree `../bike-safety-ca-recto`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 60 minutes after the request is sent

## Handoff, round 1

- Tier: Small
- Intended behavior: the crash map's "records to <month>" credit
  matches the city's site page. The site page (`site/build.py`
  `records_to`) takes the later of the area's and the city's last
  record month, since a small city's last crash can be months before
  the records end. The map read its month from the crashes left after
  `build()` keeps to the view (the city and its margin), so for a city
  whose last crash was in October it said October where the page said
  November. `build()` now reads the month from every crash it is
  given, before the view filter. Reported by bsc-implementer-2 for
  Geoff, from Los Altos's corner PDFs.
- Changed areas: `report/movement.py` (`build()`);
  `tests/test_report.py` (new test with made-up crashes: one inside
  the view dated October, one outside dated November; the page says
  November). The test fails without the change.
- Verification: `make check` | staged | 1163 passed | slow skipped |
  bsc-implementer. A local Los Altos render now says "records to
  November 2026", as its site page does.
- Settled decisions: none beyond the above.
- Not in this change: the corner PDFs undercounting crashes beyond the
  city line. Current code already includes them (the page opens with
  Area set to the margin when `map_margin_m` is set); the PDFs in
  question were printed from an older page, and reprinting them shows
  "N beyond the city line, faded".

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review verdict, map-records-to-1 round 1

**Changes required.**

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MR-01 | P2 | Yes | `src/bike_safety_ca/report/movement.py:875` | Confirmed | The CLI passes `shown` to the map, which includes crashes outside the reporting area assigned to a corner inside it (`report/__main__.py:172–178,194–196`). The site's two summary tables read `crashes`, which excludes those rows (`report/__main__.py:119,139–142`). In a synthetic case the last crash inside the city is in October and the November crash is outside both the pooled area and the map view, assigned to an inside corner. The staged map credits November while the site credits October. Previously both said October. Base the map's month on the same reporting-area records as the summary while keeping the rendering input intact. |

Executed the staged CLI input selections, summary and site month functions, and map build with synthetic rows and geometry stand-ins. The intended control passed: a November crash inside the reporting area and outside the map view made both credits say November. The implementer reported `make check` passing.

## Handoff, round 2

- MR-01 (crashes outside the area counted for the month): confirmed.
  `build()` now reads the month from the crashes given less those
  marked `at_edge` (outside the area, kept only for a corner inside),
  matching the area's summary, which counts only crashes within the
  outline. Without the column (callers other than `report map`), all
  crashes count, as before.
- The test adds the MR-01 case: the crash outside the view, dated
  November, is marked `at_edge`; the page says October.
- `make check` passed (1163). The Los Altos render still says
  November 2026.

## Review verdict, map-records-to-1 round 2

**Accepted.** MR-01 is resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| MR-01 | P2 | No | `src/bike_safety_ca/report/movement.py:875–877` | Resolved | Reran the staged CLI selections, summary and site month functions, and map build with synthetic rows and geometry stand-ins. A November record outside both boundaries and assigned to an inside corner now leaves both credits at October. A November record inside the reporting area and outside the map view still advances both credits to November. |

Direct build cases with a missing or nullable edge flag also reported the expected month, and an edge-only input omitted the month. The rendering input is still filtered independently of the credit. The implementer reported `make check` passing (1163).
