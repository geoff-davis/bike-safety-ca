# Review: corners-table

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `89e95e3`; snapshot: `/tmp/bsc-review/corners-table-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corners-table-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corners-table`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T19:52:39Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria: the printed risky intersections
  list (`top_corners.pdf`, printed by `hospital/pdf.py` from
  `report/ranking.py`'s Markdown) had three layout faults:
  1. Its 20-row table did not fit on page 1, and `break-inside: avoid` (on the
     table and the `.keep` wrapper) pushed it whole to page 2, leaving page 1
     with only the introduction; it then ran onto page 3 anyway.
  2. The intersection and "What the model saw" columns were right-aligned
     (the print style's default for numbers).
  3. The footer's "Page 1 of 3" wrapped onto two lines beside the long credit.
  Fixes: `pdf.page` marks a table with more than `LONG` (15) body rows as
  `table.long`; CSS lets such a table and its `.keep` wrapper break, never
  inside a row, with the head repeated. `@bottom-right` gets
  `white-space: nowrap`. `ranking.markdown` aligns the two text columns left
  (`:---`), so python-markdown puts `text-align: left` on those cells.
- Changed areas: `hospital/pdf.py`, `report/ranking.py`, tests in
  `tests/test_hospital_rates.py` and `tests/test_report_ranking.py`.
  Consumers: hospital reports (largest table in the real reports is 11 rows,
  so none is marked long and their layout is unchanged), `top_corners.md`
  (no other reader of its table; the site builds its own table).
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged on `89e95e3` | exit 0, 1165 passed | implementer |
  | reprint of a top-corners Markdown with `pdf.write` into a scratch folder | staged | 2 pages, not 3; table starts on page 1, head repeated on page 2, text columns left, page number on one line | implementer |
  | max `<tr` count per table in every real hospital report page | output on disk | 11 or fewer | implementer |

- Settled decisions (do not re-report): the threshold is a row count, not a
  measured height; Chrome's `:has()` is relied on (headless Chrome prints).
- Known limitations and out of scope: reprinting the real PDFs happens after
  the change; the crash map PDFs are another implementer's.

## Review verdict, corners-table-1 round 1

**Changes required.**

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| CT-01 | P2 | Yes | `src/bike_safety_ca/hospital/pdf.py:139–148`, `src/bike_safety_ca/site/build.py:2186,2205` | Confirmed | The retained HTML now contains `<table class="long">`, but the site decorator wraps only literal `<table>` tags. A synthetic wide report at 500 px kept the page at 500 px with 15 rows and scrolled inside `.wide`. The same report with 16 rows lost its wrapper and made the entire page 1,067 px wide. Preserve the horizontal scroll wrapper for marked tables. Also preserve long-table page breaks when the site adds that wrapper, since the current `.keep:has(> table.long)` selector expects the table as a direct child. |

Native Chrome PDFs from synthetic 20-row rankings with and without the area-rank column both started the table on page 1, repeated its header on page 2, included all 20 rows in order, and kept page numbers on one line. Both text-column headers were left-aligned in the generated HTML. The implementer reported `make check` passing.

## Handoff, round 2

- CT-01 fixed: `site/build.py` `TABLE` now matches `<table\b[^>]*>`, so a
  retained `<table class="long">` gets its `.wide` scroll box on the site's
  page. The print rule is `.keep:has(table.long)` (descendant, not child), so
  a wrapper between them does not stop the break.
- Test: `_for_screen(pdf.page(<16-row table>))` contains
  `<div class="wide"><table class="long">`; STYLE has `.keep:has(table.long)`.
- `make check`: exit 0, 1165 passed.
- Snapshot: `/tmp/bsc-review/corners-table-r2/`; base commit `89e95e3`.

## Review verdict, corners-table-1 round 2

**Accepted.** CT-01 is resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- |
| CT-01 | P2 | No | `src/bike_safety_ca/site/build.py:2186`, `src/bike_safety_ca/hospital/pdf.py:64` | Resolved | At 500 px, both the 15-row and 16-row synthetic reports kept the document at 500 px. The 1,051 px tables scrolled inside a 468 px wrapper. Chrome prints of synthetic 20-row rankings decorated with the staged site wrapper and styles still started the table on page 1, repeated the header on page 2, and included every row in order. Both versions of the rank columns passed. |

The standalone ranking PDFs also retained their two-page layout and single-line page numbers. The implementer reported `make check` passing.
