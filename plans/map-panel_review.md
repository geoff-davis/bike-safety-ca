# Review: map-panel

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `ff5389a`; snapshot: `/tmp/bsc-review/map-panel-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-panel-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T01:45:50Z`

## Handoff, round 1

- Tier: Standard
- Purpose: redesign spec v2, section 6, crash map side panel (first half;
  the risky and unusual tables follow in another change).
- Changes:
  - The police-reporting warnings leave the toolbar. `movement.py` passes
    them to the script as `REPORTING` (JSON, script-safe), and the panel
    shows them at its top in every view as a callout: each note's first
    sentence in bold, the rest behind one "Read more" / "Show less"
    button. On paper all of it, no button.
  - "In view": the count in large type, then a line "N at M
    intersections · K mid-block".
  - Repeated patterns, and the "No other party recorded" list: each a
    list item holding one button with its count, its words and a bar as
    long as its share of the list's largest count. The first six, then
    an "and N more" / "Show fewer" button; on paper the whole list.
  - Opened states are kept in `open` across redraws; the buttons use
    `onclick` so redrawing never stacks handlers; focus returns to the
    toggle by its data-f key.
- Verification:
  - `make check` | staged | 1121 passed | none | bsc-implementer.
  - Chromium at 1784x1087 on a real city's map (not shared): callout,
    count, six patterns with bars, both toggles, focus kept on the
    toggle, picking a pattern, opened states surviving redraws.
  - Not checked: narrow widths (no resized browser here).
- Tests updated, with reasons: the In view sentence (split line), the
  long-table note ("and 11 more" after six, was a note after 15), the
  pattern button markup, and the reporting test (now script data). The
  stub's row finder also reads `li` rows.
- Settled decisions: "link to the full text" is read as a "Read more"
  button in the callout, since the full text has no page of its own.

## Review, round 1

**Verdict — changes required (map-panel-1, round 1 of 3).**

- **MPNL-001 (confirmed).** In `src/bike_safety_ca/report/movement_map.html:897–899,929–931`, the additional pattern buttons are inserted before the disclosure, then the disclosure is refocused without scrolling. At 390×750 in Chromium, pressing Space on “and 11 more” in a 17-pattern list moved the focused “Show fewer” button from y=353 to y=903. The next Tab went to the first “No other party recorded” row and skipped all 11 new buttons. The same skip occurred in the desktop panel and for the solo disclosure. Keep the result in view and give forward Tab access to the added rows.
- **MPNL-002 (confirmed).** `src/bike_safety_ca/report/movement_map.html:912` still removes solo movements counted once, so the new disclosure and the printed list can never show them. In a synthetic view with a single solo crash, the panel says “No other party recorded: 1”, “and 1 more, one crash each” and “Click a pattern”, but it renders an empty list with no button. The printed panel also omits that movement. Include single-count movements in the solo list so the disclosure and print show its full contents.
- **MPNL-003 (confirmed).** The 4% floor in `src/bike_safety_ca/report/movement_map.html:895` distorts the promised proportional bars. A synthetic view with repeated patterns counted 100 and 2 rendered bars at 100% and 4%. Use each count's share of the maximum for the width.

All 242 focused movement and report-ranking tests passed with warnings treated as errors. In offline Chromium on synthetic maps, the reporting callout expanded and printed in full, and the panel fit a 390px viewport with a scrollbar.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/map-panel-r2/`. Expires (UTC): `2026-12-08T01:51:35Z`.

- **MPNL-001.** Opening a list gives the focus to the first of its new
  rows (the seventh), so Tab goes on through the added rows to "Show
  fewer"; closing leaves it on the button. Either way the focused
  element is scrolled into view (`block: "nearest"`). The warning's
  button keeps the focus on itself. Test: opened, focus on
  `k:pattern 06`; closed, on `morepats`. Chromium (1784px): opened,
  focus on row 7 inside the panel; closed, on the button, in view.
- **MPNL-002.** The no-other-party list now holds every movement, those
  seen once included; the "one crash each" note is gone. Test: one solo
  crash is listed by name.
- **MPNL-003.** Bars are each count's share of the largest, no floor.
  Test: 100 and 2 give 100% and 2%.
- `make check`: passed.

## Review, round 2

**Verdict — accepted (map-panel-1, round 2 of 3).**

MPNL-001 through MPNL-003 are resolved. In offline Chromium at 320, 390 and 1280px, Space opened both lists with focus visible on the seventh row. Tab reached the new rows and the collapse button in order. Collapsing kept that button in view. The warning toggle retained focus through a redraw. A synthetic print view included all 28 pattern rows from the collapsed lists, including the single-count solo movement, and the full warning text. A second pattern counted twice against a maximum of 100 rendered at 2%.

All 243 focused movement and report-ranking tests passed with warnings treated as errors.
