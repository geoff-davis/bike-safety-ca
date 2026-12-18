# Review: cities-merged-folders

## Current state

- Status: complete (accepted round 1)
- Next action: merge when Geoff says
- Base commit: `64c2f83`; snapshot: `/tmp/bsc-review/cities-merged-folders-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `cities-merged-folders-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-cities-merged`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-18T06:13:04Z`

## Handoff, round 1

- Tree: `167bb6b60034e47145c35059936e5b96e8113940`
- What: `site/cities.yaml` points five cities (Berkeley, Cupertino, Los Altos, Oakland,
  Palo Alto) at their `output/*_merged_2026-12-17` folders in place of
  `*_r3_2026-12-14`. The new folders are copies of the old ones with the change screen and
  crash map rerun on main after #418-#428 (the maps with the change marks, `--ranking`).
  Nothing else changes. The folders themselves are record-derived and outside the snapshot:
  please do not open them; the change is the five paths.
- Checks seen: a full site build from these folders with `--reports` gave 308 pages, 0
  warnings; a plain build gave no report pages.
- Verification: `make check` on the staged tree: 2183 passed.

## Verdict, cities-merged-folders-1, round 1

- The diff reversed cleanly. Replacing the five new suffixes with the old suffix reproduced the original file’s blob hash exactly. Only the Berkeley, Cupertino, Los Altos, Oakland and Palo Alto folder paths changed.
- With directory existence mocked under a synthetic root, the site loader resolved all five expected paths, preserved distinct city folders and kept reports enabled for each. All 178 site and changed-mark tests passed.
- I did not access the record-derived folders. I relied on the implementer’s builds for their existence and contents. No open findings.
- Verdict: accepted
