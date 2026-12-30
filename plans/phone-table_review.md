# Review: phone-table

## Current state

- Status: complete
- Next action: none; accepted in round 1
- Base commit: `3cca9eb`; snapshot: `/tmp/bsc-review/phone-table-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `phone-table-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-violations` (Claude), worktree `../bike-safety-ca-reports`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-30T14:55:55Z

## Handoff, round 1

- Tree: `05691f856543878b015b431f711a6c8b74b40010`
- Tier: Small
- Intended behavior and acceptance criteria: the tables under "How <city>'s crashes compare" in
  the private city reports are wider than a phone and made the whole page slide sideways. Each
  now sits in the site's own scrolling box (`div.wide`), so only the table scrolls. A printed
  report is unchanged.
- Changed areas: `site/patterns.py` (`_table`), `site/style.css` (a comment that said the table
  fits a phone, and one print rule), `tests/test_patterns.py`.
- Pattern inventory: `table.compared` on corner pages (`site/corner_parts.py`) is another table,
  with two short columns and its own styles; left as it is.
- Verification:
  - `make check`: passes, 3536 passed, 1 skipped
  - Headless Chrome, San Francisco's report with the site's old and new style and markup, at
    390 px: the page was 438 px wide in a 375 px view, now 375; the table is 409 px in a 335 px
    box, which scrolls. At 1,200 px the table and page have the same widths as before.
  - Printed to PDF before and after: 13 pages each, and the same text in the same layout.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Both tables are in a box of their own | test_each_compared_table_scrolls_in_a_box_of_its_own_and_prints_whole | caught | fails without the box |
  | The box scrolls on screen and not in print | the same test, on the style sheet's rules | caught | the widths themselves were measured by hand, above |

- Settled decisions (do not re-report): the box scrolls and the columns keep their widths, as
  the site's other wide tables do.
- Known limitations and out of scope: no report is rebuilt with this change.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, phone-table-1, round 1

- Tree: 05691f856543878b015b431f711a6c8b74b40010
- No blocking findings. In a 390 px Chrome frame, the synthetic report stayed within its 375 px viewport. The two tables scrolled independently inside 335 px boxes with content widths of 394 and 409 px. Neither box overflowed at 1200 px. The print rule restores visible overflow and the corner-page markup is unchanged.
- Verification: Reverse patch check and all 54 tests in test_patterns.py, test_what_helps.py and test_report_align.py passed. I checked screen layout with synthetic data and reviewed the print CSS. I did not independently compare PDFs or rebuild real reports.
- Verdict: accepted
