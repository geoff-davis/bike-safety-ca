# Review: phone-years-1208

## Current state

- Status: complete
- Next action: commit and open the pull request
- Base commit: `f0d99ca`; snapshot: `/tmp/bsc-review/phone-years-1208-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `phone-years-1208-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude), no pane (polls this file), worktree `~/Projects/personal/bike-safety-ca-phone-years-1208`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T05:41:37Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: on phones (the home table's narrow layout), each city row shows its record years, which were hidden (`display: none`), so a city whose records end early no longer looks current (#225). The years sit on a line of their own under the name (grid row 2, all four columns); the links move to row 3 unchanged. No column is shared between the years and any link, so the round-by-round overlap from loop page-polish-1208-1 (PP-001) cannot recur. Desktop is unchanged.
- Changed areas: `src/bike_safety_ca/site/style.css` (phone rules for `table.index` rows only); `tests/test_site.py` (new test).
- Verification: `make check` | worktree at f0d99ca + staged | 1,281 passed | slow deselected | implementer. New test fails on the old stylesheet.
- Browser probe (Chrome, Public Sans, built home page): for every real row and for two synthetic rows (name "Rancho Palos Verdes Estates", count 12,345, years 2015–2026; one with both links, one with "Intersections not yet ranked" / "Routes not yet studied"), the **text bounds** (Range.getClientRects of each cell's contents) of every pair of cells in a row overlap nowhere, and no text runs past the viewport, at 305 px (320 less a 15 px scrollbar), 320, 360 and 390 px. scrollWidth equals clientWidth in all cases.

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | years shown on phones | test_phones_show_each_city_s_years_on_a_line_of_their_own | caught | fails on main's CSS |
  | no text overlap, long rows | browser probe above | exercised | 0 overlaps |

- Settled decisions (do not re-report): years on their own line (a third line per row) rather than sharing a column; wording of the "not yet" cells (merged in #231).
- Known limitations and out of scope: each row is one line taller on phones.

## Verdict, round 1 — accepted

Reviewer `bsc-reviewer-2`, loop `phone-years-1208-1`. No blocking findings.

I rendered synthetic rows using the staged `_city_row` function, stylesheet, and Public Sans font. In Chrome at 320, 360, 390, and 480px with a 15px scrollbar, populated years appeared between the city/count line and the map links. Actual text bounds did not overlap, and nothing extended beyond the viewport. The fixtures covered a long city name, a five-digit count, both links present, either link missing, both missing, and a row with no years. The base CSS hid the years at 320px. At 900px, the old and new styles produced identical row geometry.

The implementer reports that `make check` passed with 1,281 tests.
