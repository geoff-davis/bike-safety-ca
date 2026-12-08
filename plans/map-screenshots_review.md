# Review: map-screenshots

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `83f974d`; snapshot: `/tmp/bsc-review/map-screenshots-r1/`
- Open findings: none yet
- Decisions needed from the user: none (Geoff asked for new screenshots)

## Loop

- Loop ID and round: `map-screenshots-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-shots`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T02:56:28Z`

## Handoff, round 1

- Tier: Light
- Purpose: the crash-map pictures and words in the guide and README
  after #151 (toolbar) and #157/#158 (side panel). bsc-implementer-2
  retakes the two city-page pictures separately; they are not here.
- Changes:
  - `scripts/guide_screenshots.py`: the box goes round the view buttons
    (`#seg`), not the old Show menu (`#rkw`). BARS (172) still fits.
  - `site/how-to.md`: More filters, the years, the view buttons, the
    blue risk circles with ranks and the five-row table, the purple
    badges, the "do not apply" note.
  - Six guide pictures retaken with the script (demo city, made-up
    crashes); the README's demo map (`docs/demo/crash_movement_map.html`)
    rebuilt by the commands in `docs/demo/README.md` and its two
    pictures retaken at the sizes given there.
  - `movement_map.html`: the two year boxes share one `.f` span, so
    "Years ... to ..." is never split across the toolbar's rows (it was,
    at 1100px, in the new picture). Test: the markup.
- Verification: `make check` passed (1125); markdownlint passed; each
  picture looked at.
- All data in the pictures is the demo's: real streets, made-up
  crashes, and each picture says so.

## Review, round 1

**Verdict — accepted (map-screenshots-1, round 1 of 3).**

All eight staged screenshots visibly identify the crashes as synthetic. The guide shows the boxed view buttons, More filters, the blue risk circles and five-row risky table, and the purple unusual-corner badges. The illustrated corner and the quoted six crashes and five right turns agree with the staged images.

The staged standalone demo opened offline in Chromium. On that demo and a separately generated synthetic map, the year inputs stayed on the same line and within the toolbar at 320, 390, 760, 761, 1100 and 1400px. All 326 focused site and movement-page tests passed with warnings treated as errors.
