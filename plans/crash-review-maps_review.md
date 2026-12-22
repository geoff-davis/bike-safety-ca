# Review: crash-review-maps

## Current state

- Status: complete (accepted in loop 2, round 1)
- Next action: none for the reviewer
- Base commit: `82dff9c` (main); snapshot: `/tmp/bsc-review/crash-review-maps-r2/`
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

## Loop 2

- Loop ID and round: `crash-review-maps-2`, round 1 of at most 3 (the folders were made again after #483, #485 and #486 merged)
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`; reviewer: `bsc-reviewer` (Codex)
- Expires (UTC): `2026-12-22T09:22:17Z`

## Handoff, crash-review-maps-2, round 1

- Tree: `1c1aaeb79188f286be6c5b6daaa852a2fdeab196`
- Tier: Small
- The snapshot's diff is against main (`82dff9c`), not against this branch's last commit.
- Intended behavior: `site/cities.yaml` points each of the 22 cities at its folder made again
  with main's code (road size in the background, #486), named as in loop 1 but ending
  `_watch_2026-12-21d`; and each of the 14 `routes:` lines at the same study made again, whose
  folder ends `_2026-12-21b` in place of `_2026-12-21`. One sentence of
  `docs/forecasting_model.md` 12.7 takes its counts from the rankings as built (554 listed:
  522 stay, 79 leave, 32 join, from 601) in place of the analysis's 553, 521, 80 and 32.
- Check: only `folder:` lines (one per city) and `routes:` entries change in `site/cities.yaml`,
  each new name following from the old as above. The reviewer cannot see `output/` or the
  route studies, so check the diff only.
- Verification (run by bsc-implementer on this tree): `make check`, 2354 passed. A `site` build from
  this file, without `--reports`, into a temporary folder: exit 0, 327 pages; the 22 city pages
  quote 2.7 times, none quotes 2.6 and none has the old chance wording. Every folder and study
  exists. Crash counts are the same in all 22 as in the 21c folders.
- Settled: the older folders stay on disk. Publishing is a separate decision.

## Verdict, crash-review-maps-2, round 1

- Tree: 1c1aaeb79188f286be6c5b6daaa852a2fdeab196
- No blocking findings. All 22 distinct city folders follow the requested naming pattern, including 15 with `_dedup`. All 14 route paths preserve the study, host city and order and change only the date suffix to `2026-12-21b`. No other YAML changes.
- The section 12.7 counts reconcile. Of 601 corners, 79 leave and 522 stay. Adding 32 gives 554.
- The reverse patch check passed. This was a diff-only review. I relied on the implementer's checks for the external folders, rebuilt rankings and site.
- Verdict: accepted
