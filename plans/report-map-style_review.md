# Review: report-map-style

## Current state

- Status: complete, accepted in round 1
- Next action: none
- Base commit: `415ac14` (tree equal to `main` `1510586`); snapshot: `/tmp/bsc-review/report-map-style-r1/`
- Open findings: none
- Decisions needed from the user: the merge

## Loop

- Loop ID and round: `report-map-style-1`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T22:05:59Z`

## Handoff, round 1

- Tree: `51a7641bd24a9881eed7bfbdb164f4fec60e34f4`
- Tier: Standard
- Intended behavior and acceptance criteria: the picture of the stand-out corners
  at the top of a city's report, briefing and findings deck sizes its circles as
  the site's own map does (`modelK`), instead of always at full size. A city with
  20 or fewer stand-out corners keeps full size. Every place the report numbers
  keeps its number, whatever the circles' size. Paper keeps full size. A page
  with no `REPORT_MARKS` (every page of the site) behaves as before.
- Changed areas: `modelK` and its comment in `movement_map.html`; one test;
  a sentence in `docs/guide.md`.
- Verification, run by the implementer: `make lint`, `make typecheck` and the
  tests outside the slow set pass; the new test fails without the change. The
  pictures of all 10 report cities were made as the site makes them, from the
  real maps, before and after: San Francisco, Berkeley and Oakland change and
  read more easily, with every number there; the others, with short lists, look
  the same. In the printed report, briefing and deck of those three, in grey,
  the picture reads and the page counts are unchanged (briefing two pages).
  The site's own map with and without the change, for Berkeley and Los Altos:
  the drawing, panel and key are identical in Chrome at 390 px, opened from a
  link to a crash corner, and laid out for print.
- Condition inventory: over 20 and 20 or fewer corners; zooms 12, 14 and 18;
  with and without `REPORT_MARKS`; report places that are not the first of the
  site's list.
- Settled decisions (do not re-report): the user asked that the reports use the
  map's new styles. A group of corners has its place's number at each corner.
- Known limitations and out of scope: rebuilding the reports; publishing.

## Verdicts

## Verdict, report-map-style-1, round 1

- Tree: 51a7641bd24a9881eed7bfbdb164f4fec60e34f4
- No findings. I compared synthetic maps with and without REPORT_MARKS at zoom 12 for 20, 21 and 30 stand-out corners. The report matched the site in each case. The 20-corner map stayed at full size, and both larger lists scaled to 40%. Every marked corner retained its number, including corners sharing a place number. Switching print mode on restored full size and switching it off restored the screen sizes.
- All 366 tests in test_movement_page passed. The staged diff passed the reverse application check. I used Node probes and did not rebuild reports or inspect browser or PDF output.
- The merge awaits the user's decision.
- Verdict: accepted
