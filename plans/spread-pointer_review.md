# Review: spread-pointer

## Current state

- Status: ready for reviewer
- Next action: review round 1
- Base commit: `8b8df8b`; snapshot: `/tmp/bsc-review/spread-pointer-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `spread-pointer-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-spread-pointer`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T04:37:20Z`

## Handoff, round 1

- Tree: `0f88c752fe8cfe04a254adb4ebe14df9e60a44ef`
- Tier: Small
- Intended behavior and acceptance criteria: `site/cities.yaml` points each of the 22 cities at its folder rebuilt on main `8b8df8b` after #445 (one spread power of 1.4). Each new folder name is the old one with `_maps_2026-12-19` replaced by `_spread_2026-12-19`. Only `folder:` lines change: 22 lines, nothing else in the file.
- Changed areas and affected producers and consumers: the site build reads these folders. The folders hold crash records and are not in the snapshot; they were made by re-running `bike_safety_ca.model`, `bike_safety_ca.checks.rough_change` (the 6 watch cities) and `bike_safety_ca.report ... --pdf map` with the same arguments as the `_maps_` folders, plus copies of `summary/` and `corridors/`.
- Pattern inventory: every `folder:` line in the file (22) changes the same way. No other file names these folders.
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged tree | pass, 2223 tests | bsc-implementer-3 |
  | `make check` | main `8b8df8b` | pass, 2223 tests | bsc-implementer-3 |
  | site build from this file (cwd main checkout, no reports) | main `8b8df8b` | exit 0, 268 pages | bsc-implementer-3 |
  | rankings and watch states against the before/after comparison | main `8b8df8b` | identical: 604 listed, 570 shown | bsc-implementer-3 (subagent, checked) |

- Settled decisions (do not re-report): Geoff decided the model change (#445, merged) and the Foothill / W Edith change (#446, merged). Corner pages follow each city's lists, so 46 corner pages from the previous build are not built and 42 new ones are; whether to keep pages for corners that left is a question for Geoff before any publish, not for this PR.
- Known limitations and out of scope: the Los Altos `corner-1..5.pdf` prints follow the city report (`--facts`) and are not rebuilt by a plain map run; the plain site build does not use them. Not to be merged or published until Geoff says.

## Verdict, spread-pointer-1, round 1

- Tree: 0f88c752fe8cfe04a254adb4ebe14df9e60a44ef
- Verified the tree excluding the handoff and reverse-checked the diff. All 22 cities have distinct matching folder names. Reversing the 22 suffix substitutions reproduces the base cities.yaml blob 5b4bdd6. No other configuration changed.
- The site loader passed with directory existence mocked because the output folders are outside the snapshot. I could not independently check their contents or the build totals. No findings. Merge and publication remain on hold until Geoff says to proceed.
- Verdict: accepted
