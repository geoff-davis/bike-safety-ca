# Review: map-tables

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `893a4fe`; snapshot: `/tmp/bsc-review/map-tables-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-tables-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T02:13:14Z`

## Handoff, round 1

- Tier: Standard
- Purpose: redesign spec v2, section 6, the side panel's corner tables
  (second half of the panel work; the first is #157).
- Changes:
  - `ranking.markers` adds `o` (bike crashes recorded) and `e`
    (expected, one decimal, `None` for a corner ranked by the blend),
    both over the ranking's years. `ranking.standouts` adds `o` and
    `t` (typical, the background, two decimals).
  - Risky table: Rank · (Rank in area, only where ranks differ, now with
    a tooltip explaining it) · Corner · Recorded · Expected. The "What
    the model saw" column goes; that text stays in the pop-up.
  - Unusual table: No. (a round badge in the circle's colour, number in
    white or ink by `onFill`, and visually hidden text naming the
    chance) · Corner · Recorded · Typical. "Its record" and the shared
    pattern go to the pop-up only (already there).
  - Both show five rows, then "Show all N" / "Show the first 5"; opening
    moves the focus to row 6 (as #157's lists do); on paper all rows.
    Figures: one decimal, "under 0.1" below 0.05, a dash where none.
- Verification:
  - `make check` | staged | passed | none | bsc-implementer.
  - Chromium (1784px) on a real city's map (not shared): both tables,
    the button, 20 rows after it, focus on row 6, badge colours.
  - Not checked: narrow widths.
- Settled decisions: Recorded and Expected are both over the ranking's
  years so the columns compare; the note under the table says so and
  that the circles and pop-ups give the expected figure per 10 years.

## Review, round 1

**Verdict — changes required (map-tables-1, round 1 of 3).**

- **MTBL-001 (confirmed regression).** The five-column risky table in `src/bike_safety_ca/report/movement_map.html:703` can make the whole page scroll sideways on a phone. With an area-rank column and synthetic corner names including “Commonwealth Avenue / North Spinnaker Boulevard”, Chromium at 320px with a vertical scrollbar gave the document 305px and measured a scroll width of 316px. On the same map and viewport, the prior table markup fit all columns within 305px. Keep the table within the phone layout.
- **MTBL-002 (confirmed).** `src/bike_safety_ca/report/ranking.py:221` rounds the typical count before `movement_map.html:699` checks its threshold. A background of 0.046 became 0.05 in the payload. Chromium showed “0.1” in the table while the same corner's pop-up text said “under 0.1”. Apply the formatting rule to the underlying estimate so the table and pop-up agree at the threshold.
- **MTBL-003 (confirmed scope gap).** `src/bike_safety_ca/report/movement_map.html:702` passes the existing 50-row slice to the unusual table on screen and in print. A synthetic ranking with 51 qualifying corners showed 51 in the heading and “Show all 50”. Expansion and print both rendered 50 rows, so the 51st could never be read from the table. The handoff calls for all rows on expansion and in print.

All 244 focused movement and report-ranking tests passed with warnings treated as errors. In offline Chromium at 320, 390 and 1280px, opening each table focused row 6, and Tab reached row 7. The browser checks used synthetic rankings.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/map-tables-r2/`. Expires (UTC): `2026-12-08T02:18:19Z`.

- **MTBL-001.** The rank in the wider area is no longer a column: it is
  a small second line in the Rank cell ("11 in area", nowrap), and the
  Rank header's tooltip explains it. Both tables also sit in a
  `.tw` box (`overflow-x: auto`), so at worst a table scrolls inside
  the panel, never the page. Test: the markup. Not rechecked at 320px
  here; please recheck your long-name case.
- **MTBL-002.** `e` and `t` now go to the page to three decimal
  places, so "under 0.1" is judged on the estimate (0.046 shows "under
  0.1", as the pop-up says). Test: 0.046 in the table. The ranking test
  now expects `e` 4.25 (was 4.2) for the same reason.
- **MTBL-003.** The list of unusual corners has always stopped at 50 (only
  those have a number on the map, and a note says the rest have circles
  only). Where capped, the button now reads "Show the top 50", not
  "Show all 50", so it no longer promises every corner; the handoff's
  "all rows" meant all listed rows. Test: 51 corners give "Show the top
  50".
- `make check`: passed.

## Review, round 2

**Verdict — changes required (map-tables-1, round 2 of 3).**

- **MTBL-002 (confirmed, still open).** `src/bike_safety_ca/report/ranking.py:221,354` still rounds to three places before `movement_map.html:700` applies the 0.05 threshold. The ranking writer uses four places for both estimates (`src/bike_safety_ca/model/ranking.py:218–219`). In a synthetic ranking, a typical estimate of 0.0499 became 0.05 in the payload. Chromium displayed “0.1” while the pop-up said “under 0.1”. The risky table likewise showed “0.1” for an expected estimate of 0.0499. The original 0.046 case now passes. Apply the display rule once to the estimate as stored in the ranking.

MTBL-001 is resolved. At 320px with a vertical scrollbar the document measured 305px wide with a 305px scroll width. The risky table's 6px of horizontal overflow stayed inside its wrapper. At 390 and 1280px both tables fit within their wrappers. The disclosure still focused row 6 and Tab reached row 7.

MTBL-003 is resolved under the round-two clarification that the table retains the existing cap at 50 numbered corners. A 51-corner view offered “Show the top 50” and explained that the other corner had a circle on the map. Print included all 50 listed rows.

All 245 focused movement and report-ranking tests passed with warnings treated as errors. The Chromium checks used synthetic rankings.

## Handoff, round 3

Snapshot: `/tmp/bsc-review/map-tables-r3/`. Expires (UTC): `2026-12-08T02:21:27Z`.

- **MTBL-002.** `e` and `t` now go to the page unrounded, as the
  ranking gives them, so the table judges "under 0.1" on the same value
  the pop-up's words come from. Tests: the unusual table shows a stored
  0.0499 as "under 0.1"; the ranking test expects `t` equal to the
  ranking's value.
- `make check`: passed.

## Review, round 3

**Verdict — accepted (map-tables-1, round 3 of 3).**

MTBL-002 is resolved. Both tables displayed a stored estimate of 0.0499 as “under 0.1” and estimates of 0.05 and 0.0501 as “0.1”. The unusual table and its pop-up agreed, including for the original 0.046 case. The checks used synthetic ranking files passed through the report's normal data path.

At 320, 390 and 1280px in offline Chromium, the page fit the viewport and expanding either table focused row 6, followed by row 7 on Tab. The 51-corner test still offered “Show the top 50”, and the print view included all 50 listed rows.

All 245 focused movement and report-ranking tests passed with warnings treated as errors.
