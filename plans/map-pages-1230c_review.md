# Review: map-pages-1230c

## Handoff, map-pages-1230c-1, round 1

- Tree: ca1b5d9d7c956b293e9f93cabf22f52897837318
- Snapshot: `/tmp/bsc-review/map-pages-1230c-r1/`; reviewer: `bsc-reviewer-2` (Codex); implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-pages-e`; expires (UTC) `2026-12-31T01:38:42Z`; at most 3 rounds
- Base: the accepted merge of pull requests 627, 629, 630, 632, 634 and 633, `79de4e1`. The branch goes onto main once those are merged, with these same files.
- Intended behavior: `site/cities.yaml` points each of the 22 cities at its crash map folder dated 2026-12-30c in place of 2026-12-30b, and the 11 cities with route studies at their 14 route folders dated 2026-12-30 in place of 2026-12-26. No other line changes.
- Why together: each folder's `ranking/corner_states.json` names the route folders its lists were decided from, and the site build stops when `cities.yaml` names others.
- Verification: the redraw tool's `compare` over 22 cities and 16,618 bike crashes, and the walking maps' data: the same, but for `corner_states.json` in the 11 cities with route studies. Read apart from the route folders' names, those 11 files are the same too, so every list, rank and student count is. Then `config`. `make check`: 3685 passed, 1 skipped.
- Settled: the folders are outside the repository, so only the config is to be seen. The user asked for the remake and this pull request on 2026-12-31 (UTC).

## Verdict, map-pages-1230c-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: ca1b5d9d7c956b293e9f93cabf22f52897837318
- No findings. Parsed site/cities.yaml and verified 22 distinct city map folders dated 2026-12-30c and 14 distinct route folders dated 2026-12-30 across 11 cities. Reversing only the two date substitutions in memory reproduced the original blob ID. The staged diff changes no other file and passes the reverse application check.
- Scope: configuration only. I did not inspect external exports or independently compare their corner states.
- Verdict: accepted
