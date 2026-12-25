# Review: guide-map-pictures

## Current state

- Status: complete, accepted in round 1
- Next action: none
- Base commit: `1510586`; snapshot: `/tmp/bsc-review/guide-map-pictures-r1/`
- Open findings: none
- Decisions needed from the user: the merge

## Loop

- Loop ID and round: `guide-map-pictures-1`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T22:20:35Z`

## Handoff, round 1

- Tree: `b3e126ef567862cdc4dd005e4bd1c772c38382ba`
- Tier: Lightweight
- Intended behavior and acceptance criteria: the how-to guide's and the README's
  pictures show the crash map as it is now. The guide's neighborhood picture has
  its pop-up again: since PR 531 the script looked for an outlined circle, which
  the map no longer draws, and took the picture without one. It now opens the
  pop-up of the nearest mark (`l.of`, set by the map's `mark()`), and with none
  photographs words that say so. Two sentences of the guide say what the
  sizes and numbers now do.
- Changed areas: `scripts/guide_screenshots.py` (`POPUP`); two sentences in
  `site/how-to.md`; pictures; `docs/demo/crash_movement_map.html`, made again by
  the command in `docs/demo/README.md` (made-up crashes).
- Verification, run by the implementer: `make check` passes. Every picture was
  looked at: each is of the demo city and says its crashes are made up, and the
  figures the guide quotes (6 crashes, 5 alike, second on the stand-out list,
  20th on the risky one) are the ones in the pop-up.
- Condition inventory: script for documentation only.
- Settled decisions (do not re-report): the two route map pictures are left.
- Known limitations and out of scope: publishing the site.

## Verdicts

## Verdict, guide-map-pictures-1, round 1

- Tree: b3e126ef567862cdc4dd005e4bd1c772c38382ba
- No findings. I inspected all eight changed PNGs and verified their integrity and staged blob IDs. The Miramar Avenue / North Mills Avenue pop-up shows six crashes, five matching right turns, stand-out rank 2 and risky rank 20, as the guide states.
- A synthetic Node probe confirmed that POPUP picks the nearest eligible filled mark, skips an unmarked layer and displays the warning when none qualify. The text diff passed the reverse application check. I did not regenerate the screenshots or rerun the full suite.
- The merge awaits the user's decision.
- Verdict: accepted
