# Review: cities-share-folders

## Current state

- Status: complete (accepted round 1)
- Next action: merge when Geoff says
- Base commit: `fcc1a18`; snapshot: `/tmp/bsc-review/cities-share-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `cities-share-folders-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-cities-share`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-18T15:53:29Z`

## Handoff, round 1

- Tree: `9856295eb23ed6f44a39afddb5f580b60d667198`
- What: `site/cities.yaml` points five cities (Berkeley, Cupertino, Los Altos, Oakland,
  Palo Alto) at new `output/*_share_2026-12-18` folders in place of
  `*_merged_2026-12-17`. The new folders are copies of the old ones with the change screen
  (`checks.rough_change`, now judging by share with the 10% margin, #431), crash map and
  report rerun on main fcc1a18. Nothing else changes. The folders are record-derived and
  outside the snapshot: please do not open them; the change is the five paths.
- Checks seen: a plain site build (main's cities.yaml) gave no report or slides pages; the
  full `--reports` build from these folders is running for the local preview.
- Verification: `make check` on the staged tree: 2204 passed.

## Verdict, cities-share-folders-1, round 1

- The snapshot tree matches 9856295eb23ed6f44a39afddb5f580b60d667198. The diff reverses cleanly and undoing the five folder suffix changes restores the original cities.yaml blob exactly.
- With directory existence mocked under a synthetic root, the site loader resolved the expected distinct paths for Berkeley, Cupertino, Los Altos, Oakland and Palo Alto with reports enabled. All 181 site and changed-mark tests passed.
- Review covered the path changes only. I did not access the record-derived folders or verify the full preview build. No open findings.
- Verdict: accepted

## After the verdict

- The full `--reports` build from these folders (the :8012 local preview) finished: 309
  pages.
