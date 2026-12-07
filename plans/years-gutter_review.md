# Review: years-gutter (RP-005 from restyle-phone-1)

## Loop

- Loop `years-gutter-1`, round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`), worktree `../bike-safety-ca-years-gutter`; reviewer `bsc-reviewer`; started `2026-12-07T22:46:26Z`, expires `2026-12-07T23:46:26Z`.
- Base `ff5389a`; snapshot `/tmp/bsc-review/years-gutter-r1/`.

## Handoff, round 1

- Intended behavior: RP-005 (non-blocking in restyle-phone-1 round 3). The phone form of the yearly chart, `ol.years-list`, puts each count in a `span.n`, which took the global `.n { width: 3rem }` meant for table cells and overhung its 2.5rem grid column by about 8px into the gutter. `ol.years-list .n` now has `width: auto`.
- Changed: `site/style.css` (one rule).
- Verification: `make check` | staged | passed (exit 0) | bsc-implementer-2; Chrome at 320px: counts end inside the column.

## Review, round 1

**Verdict — accepted (years-gutter-1, round 1 of 3).**

RP-005 is resolved. At 320, 390 and 480px, Chromium measured the count column at 40px and placed the label's right edge flush with the figure. Restoring the former 48px width in the browser reproduced the 8px overhang at all three widths. The chart displayed as an SVG at 481px and 1280px.

All 95 site tests passed with warnings treated as errors. The browser check used a synthetic 21-year series.
