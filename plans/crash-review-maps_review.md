# Review: crash-review-maps

## Current state

- Status: complete (accepted in round 1)
- Next action: none for the reviewer
- Base commit: `03f2846` (PR #482, accepted in `crash-review-fixes-1` and being merged); snapshot: `/tmp/bsc-review/crash-review-maps-r1/`
- Open findings: none
- Decisions needed from the user: his word to merge this pull request, and separately to publish

## Loop

- Loop ID and round: `crash-review-maps-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HkthVFQbiXhcn8646`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T01:28Z`

## Handoff, round 1

- Tree: `0921bd7a3bf00592cdf84a12b93f8aa84887773b`
- Tier: Small
- Intended behavior: `site/cities.yaml` points each of the 22 cities at its output folder
  rebuilt with #482's code (its wording) and, for the cities whose tables gained
  one or more pairs under #482's same-cyclist rule or share them, with the later report of
  each pair marked as a duplicate. The new name is the old one with `_watch_...` replaced
  by `_watch_2026-12-21c`; where the processed tables were copied to `<name>_dedup`, the
  processed name inside the folder name gains `_dedup` too. Nothing else changes.
- Check: only `folder:` lines change, one per city, and each new name follows from its old
  one as above. The reviewer cannot see `output/`, so check the diff only.
- Verification (run by bsc-implementer on this diff over 03f2846): `make check`, 2335 passed,
  93.33% coverage. `site --reports` build from this file into a temporary folder: exit 0,
  355 pages. Every folder exists. Old and new rankings compared for all 22: crash counts
  change at five corners, all from the marked pairs, and three corners leave the
  stand-out lists; no corner joins one.
- Settled: the older output folders stay on disk. Publishing is a separate decision.

## Verdict, crash-review-maps-1, round 1

- Tree: 0921bd7a3bf00592cdf84a12b93f8aa84887773b
- No blocking findings. The staged diff changes only one `folder:` line per city in `site/cities.yaml`. All 22 targets are distinct and preserve the city, processed name and `r3` or `share` designation. All end in `_watch_2026-12-21c`. Fifteen add `_dedup` in the specified position and seven retain the original processed name.
- The reverse patch check passed. This review covered the path changes only. I relied on the implementer's checks for folder contents, which cities needed deduplication and the rebuilt results.
- Verdict: accepted
