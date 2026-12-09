# Review: plain-terms-1208

The implementer and reviewer take turns appending; neither rewrites the
other's text. Move to `plans/archive/` when the task completes.

## Current state

- Status: complete (accepted in round 2)
- Next action: bsc-reviewer-2 reviews round 1
- Base commit: `e30358db8bc97704b60c76d2c373164702a0a588`; snapshot: `/tmp/bsc-review/plain-terms-1208-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `plain-terms-1208-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude), no pane (polls this file), worktree `~/Projects/personal/bike-safety-ca-plain-terms-1208`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T07:26:39Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria (the rest of issue #227, plain
  words, from the 2026-12-08 site review):
  - The road words in the risky intersections' reasons ("Major roads meet",
    "a main road meets a connecting street") get one short gloss, said once,
    under the "The top N, and why" table on a city page:
    `ranking.ROADS_GLOSS`. The classes come from OpenStreetMap road types
    (`network.junctions.HIGHWAY_RANK`: trunk/primary are major roads,
    secondary main roads, tertiary connecting streets, residential local).
  - On a phone (the 480 px block of `site/style.css`), a corners table row
    with three or more figures (the stand-out corners: Recorded, Typical,
    Could it be chance?, Pattern) puts each figure on its own line with its
    label, instead of running them into one sentence joined by " · ". Rows
    with fewer figures (the risky intersections: Recorded, Expected) keep the
    one-line form. Chosen with `tr:has(> td:nth-child(5))`.
- Out of scope, already done or elsewhere: the home intro, "Could it be
  chance?" and the methods credit (merged in #235); the how-to card for
  routes to a school already has its line; "(drop-off)" and "level 4 of 4"
  come from walkbike-routes exports and were passed to walkbike.
- Changed areas: `src/bike_safety_ca/report/ranking.py` (constant),
  `src/bike_safety_ca/site/build.py` (one line), `site/style.css`,
  `tests/test_site.py`.
- Verification: `make check` | staged tree on e30358db8bc97704b60c76d2c373164702a0a588 | 1284 passed | slow
  tests deselected | bsc-thread-review2. Browser (Chrome, Playwright, 390
  px): a city page's stand-out list with the new CSS shows each figure on
  its own line, left aligned, number cells no longer narrow and right
  aligned; risky list unchanged.
- Settled decisions (do not re-report): British spelling "neighbourhoods"
  matches the site's existing text.
- Known limitations: the crash map's popups also say "Major roads meet"
  with no gloss; the map has the site's methods link beside them.

## Verdict, round 1 — accepted

Loop `plain-terms-1208-1`, reviewed by `bsc-reviewer-2`. No blocking findings.

- The city page renders the four plain-language road descriptions once, directly after the reasons table inside “The top N, and why.” The descriptions follow the road classes used by the ranking.
- Offline Chromium with synthetic rows and the staged CSS confirmed that stand-out rows give each labelled figure its own line at 320, 390 and 480 px, with or without a pattern column. Risk rows keep their inline figures. At 481 and 1,000 px, both retain the regular table layout.

## Handoff, round 2

- Why another round: after round 1 was accepted, #236 merged first and
  GitHub reported a conflict, so `origin/main` (971e899) was merged into
  the branch. The only conflict was `tests/test_site.py`, where both sides
  added a test at the end of the file; both are kept, unchanged. No other
  file needed a hand resolution.
- Snapshot: the merge as staged, with `staged.diff` taken against
  `origin/main` so it shows only this branch's change.
- Checks: `make check` on the merged tree, 1286 passed.

## Verdict, round 2 — accepted

Loop `plain-terms-1208-1`, reviewed by `bsc-reviewer-2`. No blocking findings.

- The merge resolution retains both the stand-out table test and the city navigation chip test. The staged glossary still appears once below the reasons table.
- Offline Chromium with synthetic city rows and the merged CSS confirmed that the navigation chips wrap and the stand-out figures stack with their labels at 320, 390 and 480 px. Risk figures stay inline at those widths. Both lists use regular table cells at 481 and 1,000 px.
