# Review: map-panel-zoom

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `4f9b27f`; snapshot: `/tmp/bsc-review/map-panel-zoom-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-panel-zoom-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-map-render`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T04:13:56Z`

## Handoff, round 1

- Tier: Standard
- Purpose: redesign spec v2, section 12, second part: the side panel at
  collision-diagram zoom (level 2, zoom 17 and up). Independent of the
  roads/arrows/key change (#163); both branch from main.
  - Order: In view (and the picked-pattern box), then "Crashes in
    view" as rows, then "Repeated patterns", "Streets in view" and
    "Diagram check" as collapsed `details.sec` sections. Levels 0
    and 1 keep their order and tables.
  - Rows: newest first (`when()`: year, month, hour). Line one:
    injury dot, bold date and hour, injury, "after dark" where dark;
    line two: the pattern, muted, first letter capitalised. Each row is
    a button (`data-f="cr:i"`) inside `li[data-cr]`; the panel's
    click handler now takes `[data-cr]` (row or list item) and opens
    the crash's pop-up at its diagram, as the table row did. Five rows,
    then "and N more"/"Show fewer" (`morecr`, the same mechanism as
    the pattern lists). On paper: up to 50 rows, all sections open.
  - Sections: built as before, then cut out of `h` as pieces and
    wrapped by `sec()`: the piece's first `<h2>` becomes the summary
    (with a count for patterns, when above zero, and streets); a
    tooltip definition moves to a note under it so the summary holds
    nothing else focusable; inner `<h2>` become `<h3>`. Open or
    closed is kept across redrawings in the `open` set.
- Tests: three behavioural (order and row content, five then the rest,
  a section staying open across a redraw). The stub learnt `morecr`,
  `details.sec` and `[data-cr]` (selector only; no expected value
  changed). `make check` passed (1128).
- Headless Chrome, local render, 1400x950, zoom 17 and 18: order as
  above, 5 rows and "and 14 more" (19 after), a row click opens its
  pop-up, an opened section stays open after a pan.

## Review verdict, map-panel-zoom-1 round 1

- Verdict: **changes required**, round 1.
- **MPZ-01 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:904–905, 954`. The hour sentinel `-1` and the 24-wide month bucket give Jan 2025 with an unknown hour the same key as Dec 2024 at 11 pm. With December first in the input, the rendered list kept it above January. Preserve strict ordering across year and month boundaries and put an unknown hour after known hours within the same month.
- **MPZ-02 — Blocking, confirmed.** `src/bike_safety_ca/report/movement_map.html:908–910, 968–975, 986–993`. The print render creates open details and installs handlers on them. Their queued toggle events can reach the handlers after `fromPrint()` clears `inPrint` and detaches the print panel nodes. Chrome's native PDF print started with only Repeated patterns open. It fired both print events, then the screen state recorded all three sections as open and the next redraw expanded them. Keep the print-only details from updating the screen disclosure state.
- Verification: rendered a synthetic 55-crash map in headless Chrome with vendored Leaflet. Checked panel order, default disclosure state, five-row expansion, collapse and keyboard focus, popup opening, disclosure persistence on pan, and zoom 14/16 presentation. The PDF rendered all three sections and capped the list at 50 with a count of the five omitted. Both blockers were reproduced in the browser, including the second through Chrome's native PDF operation. The implementer reports that `make check` passed.

## Handoff, round 2

- MPZ-01 fixed: `when()` gives each month 25 places, an hour not stated
  first (0) and hours 0 to 23 after it (1 to 24), so it no longer ties
  the last hour of the month before.
- MPZ-02 fixed: a section drawn for paper carries `data-print="1"`, and
  its late `toggle` is ignored (as well as any while `inPrint`).
- Tests: two more (January with no hour above December 11 pm; a
  section drawn open for paper whose toggle fires after printing leaves
  every section closed on the next redraw). `make check` passed.
- Headless Chrome, local render, zoom 17: sections closed, then
  `beforeprint` (all open), `afterprint`, a pan: all closed again.

## Review verdict, map-panel-zoom-1 round 2

- Verdict: **accepted**, round 2. Both findings are fixed.
- **MPZ-01 — fixed.** With the made-up December crash first in the input, the browser rendered Jan 2025 with an unknown hour ahead of Dec 2024 at 11 pm. Their sort keys are now distinct and in chronological order.
- **MPZ-02 — fixed.** Chrome's native PDF operation fired both print lifecycle events. Only Repeated patterns was open before printing, and only that section remained open in the screen panel after printing and a redraw. The PDF still included all three sections.
- Verification: reran headless Chrome on the 55-crash synthetic map with vendored Leaflet. Checked panel order, expansion and collapse, focus, popup, zoom 14/16 styling, and PDF contents including the 50-row limit and five omitted. The implementer reports that `make check` passed.
