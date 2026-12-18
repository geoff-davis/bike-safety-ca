# Review: watch-folders

## Current state

- Status: complete (accepted in round 1)
- Base commit: `9f99299`; snapshot: `/tmp/bsc-review/watch-folders-r1/`
- Decisions needed from the user: whether San Francisco gets the watch rule (asked separately; not part of this change)

## Loop

- Loop ID and round: `watch-folders-1`, round 1 of at most 3
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-watch-folders`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-18T19:39Z`

## Handoff, round 1

- Tree: `25739be3c5c86c502d0f81856ed3c0b3a9d4e1ae`
- Tier: Small
- Intended behavior: `site/cities.yaml` points each of the 22 cities at its new
  output folder, rebuilt under #435's watch rule (`<old name with its date replaced by
  watch_2026-12-18>`). Nothing else changes. Each new folder is a copy of the old one,
  with the report rerun on main 9f99299. Five cities also had their change states
  (`rough_change.json`) rerun: Berkeley, Cupertino, Oakland, Palo Alto and Los Altos.
  I checked that every folder exists. The reviewer cannot see `output/`, so check
  the diff only.
- Check: only `folder:` lines change, one per city, and each new name follows the
  pattern from its old one.
- Verification: `make check` | 9f99299 + this diff | 2210 passed | bsc-implementer-3.
  `site` build from this file | 310 pages, exit 0 | bsc-implementer-3.
- Settled: San Francisco's folder has no change states, as before (separate decision).

## Verdict, watch-folders-1, round 1

- Tree: 25739be3c5c86c502d0f81856ed3c0b3a9d4e1ae
- Verified the snapshot hash and reverse-checked the diff. Only site/cities.yaml changed. All 22 unique city IDs have one folder replacement each, preserving the old prefix and replacing the date with watch_2026-12-18. All destinations are distinct.
- No findings. Folder existence and contents were outside this diff-only review.
- Verdict: accepted
