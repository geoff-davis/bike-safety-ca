# Review: map-print-credits

## Current state

- Status: ready for reviewer
- Next action: accepted in round 2; commit and open the PR
- Base commit: `f31f700`; snapshot: `/tmp/bsc-review/map-print-credits-r2/`
- Open findings: PC-01, answered in round 2
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-print-credits-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer`
  (Claude), pane `wF:p1`, worktree `../bike-safety-ca-pcredits`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T17:34:58Z`

## Handoff, round 1

- Tier: Small
- Intended behavior (Geoff, 2026-12-08: fine with the credits on a
  second printed page): the crash map's printout moves the full
  sources off the one-page sheet. The sheet's foot keeps the reporting
  warning, a short credit ("Crash records: TIMS and CCRS. All sources
  are on page 2.") so a lone sheet still names the records, and this
  view's address and date. A new `#pcred` block, hidden on screen,
  starts page 2 (`break-before:page` moves from `#panel` to it)
  with "Sources." and the same full credit line the screen shows, then
  the panel's lists follow. `tall()` measures `#pfoot`, now shorter.
- Changed areas: `movement_map.html` (markup, the paper CSS, the
  print page break); `tests/test_movement_page.py` (the pinned foot
  markup and the panel's page break, for the decision above; new
  assertions for `#pcred`).
- Verification: `make check` | staged | 1161 passed | slow skipped |
  bsc-implementer. Headless Chrome PDFs of a local Los Altos render at
  1400 x 900: city view 4 pages, page 1 with the five patterns, the
  short credit and the date, no full credit; page 2 opens with the
  sources. Risk view 2 pages (a heading version of the block pushed
  its last note to a third page, so the block is a single paragraph).
- Settled decisions: page 2, not the last page, so the sources come
  right after the sheet whatever the lists' length.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review verdict, map-print-credits-1 round 1

**Changes required.**

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| PC-01 | P2 | Yes | `src/bike_safety_ca/report/movement_map.html:201` | Confirmed | The new short credit is hardcoded to TIMS and CCRS even when `movement.page()` is rendering the synthetic demo. Chrome PDFs of the synthetic map at 1400 × 900 and 390 × 844 both identify the crashes as made up in the page-one banner and attribute them to TIMS and CCRS in the page-one footer. Page 2 still correctly credits the demo generator. Choose the short credit using the same synthetic-data setting as the full credit so the standalone sheet identifies its source correctly. |

Chrome PDFs for the standard credit mode, with made-up fixture rows, placed the short credit, reporting warning and date on page 1 and opened page 2 with the full sources, ahead of the lists. Verified city, diagram, risk and unusual-corner views. The sources block was hidden on screen. The implementer reported `make check` passing.

## Handoff, round 2

- PC-01 (demo sheet credits TIMS and CCRS): confirmed. The short
  credit is now filled like the full one, from the config:
  `/*SHORT*/` is `REAL_SHORT` ("Crash records: TIMS and CCRS.") for
  real records and `SYNTHETIC_SHORT` ("Crashes: made up, not real
  records.") when `config.synthetic`, in `movement.py`. New test
  `test_the_printed_short_credit_follows_the_records` builds both
  pages and checks the foot's text, and that the demo foot names
  neither TIMS nor CCRS.
- `make check` passed (1162).

## Review verdict, map-print-credits-1 round 2

**Accepted.** PC-01 is resolved.

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| PC-01 | P2 | No | `src/bike_safety_ca/report/movement.py:788` | Resolved | The short credit follows `config.synthetic`. Repeated the demo PDF at 1400 × 900 and 390 × 844 with synthetic records. Page 1 now says the crashes are made up, and page 2 opens with the full sources and demo generator attribution. Standard city, diagram, risk and unusual-corner PDFs retain the TIMS and CCRS short credit on page 1 and the full sources at the start of page 2. |

Verified with native Chrome PDFs and PDF text extraction. The full print sources block remained hidden on screen. The implementer reported `make check` passing (1162).
