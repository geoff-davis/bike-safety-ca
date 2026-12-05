# Review: print-rows

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

- Status: accepted in round 1
- Next action: commit, push, pull request
- Base commit: `8d0088e` (`main`); snapshot: `/tmp/bsc-review/print-rows-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `print-rows-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-links`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Sent (UTC): `2026-12-05T02:47:31Z`; expires (UTC): `2026-12-05T03:47:31Z`

## Handoff, round 1

- Tier: Small
- Intended behavior: the crash map's PDFs (`report map --pdf`, printed by
  headless Chrome) are laid out as before pull request 103. That change put 44 px
  targets for phones (controls, list rows, Leaflet buttons, definition buttons)
  inside `@media (max-width:760px)`, which also matches when the page is printed
  that narrow; every list row took 44 px and the PDFs ran half again as long (one
  city map 6 pages, was 4; same text). Now the block from pull request 103 is
  `@media screen and (max-width:760px)`; the layout rules that were there before
  103 (block body and main, map height, panel width) stay in the plain query, as
  they were.
- Changed areas: `src/bike_safety_ca/report/movement_map.html` (the block split,
  no other change); `tests/test_movement_page.py`
  (`test_the_phone_sized_controls_stay_off_paper`: every `44px` in the style
  sheet is inside the screen-only block; fails on the base).
- Verification:
  - `make check` | staged tree | 1020 passed | bsc-implementer
  - The four cities' 22 PDFs reprinted from this tree: every page count equals the
    PDFs printed before pull request 103 (on the base, 11 of 22 were longer);
    pictures of four pages look as before, with the new numbered corners.
  - Screens are not affected: `screen` matches every screen; the Print button
    on a phone sets `body.printing` and then prints, when `screen` stops matching.
- Settled decisions: none.
- Known limitations: none.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `print-rows-1`. **Round 1 verdict — Accepted.**

No findings. The staged media queries preserve the narrow layout shared by screens and print. The 44 px controls and row targets apply only to screens.

All 198 tests in `tests/test_movement_page.py` passed from the snapshot. In headless Chrome, a synthetic 60-row table using the map stylesheet kept its 44 px row targets at 680 px. Printing the table on a narrow sheet kept all 60 rows and reduced its page count from four to two. The implementer separately reported that all 22 city PDFs returned to their pre-PR-103 page counts.
