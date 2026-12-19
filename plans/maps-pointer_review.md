# Review: maps-pointer

## Current state

- Status: complete (accepted in round 1)
- Next action: commit, push and open the pull request (not merged)
- Base commit: `e42c86d`; snapshot: `/tmp/bsc-review/maps-pointer-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `maps-pointer-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-maps-pointer`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T03:32Z`

## Handoff, round 1

- Tree: `f326f6297aaf2d63a15c855449752c651bdcea9f`
- Tier: Small
- Intended behavior: `site/cities.yaml` points each of the 22 cities at a new
  output folder whose crash map was rebuilt on main `e42c86d` (after #442 and #443,
  so 2-crash corners read "too few to be sure"). Each new folder's name is the old
  one with its `_2026-12-18` date replaced by `_maps_2026-12-19`. Nothing else
  changes. Each new folder holds the old folder's ranking, summary, corridor tables
  and json files, with `report --pdf map` rerun into it (the city's own
  `--processed`/`--crashes`, and `--ranking` from the folder); the old folders are
  untouched. The reviewer cannot see `output/`, so check the diff only.
- Check: only `folder:` lines change, one per city, and each new name follows the
  pattern from its old one.
- Verification: `make check` | e42c86d + this diff | 2220 passed | bsc-implementer-3.
  `site` build from this file (cwd main checkout) | 272 pages, exit 0, no report
  pages, every corner page of the previous build still present (2 new Los Altos
  ones from #443) | bsc-implementer-3.
- Settled decisions: San Francisco's folder has no change states for the watch
  rule, as before.
- Known limitations: none.

## Verdict, maps-pointer-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: f326f6297aaf2d63a15c855449752c651bdcea9f
- Only site/cities.yaml changed. Each of 22 distinct cities has one distinct folder with its original prefix and the exact suffix replacement from `_2026-12-18` to `_maps_2026-12-19`. Reversing those replacements alone recovered the original blob hash. The staged diff passed the reverse check.
- No findings. This was a pointer review only. I did not inspect generated maps or repeat the site build.
- Verdict: accepted
