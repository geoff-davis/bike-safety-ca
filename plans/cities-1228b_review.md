# Review: cities-1228b

## Current state

- Status: complete
- Next action: none; the merge waits for the user
- Base commit: `4518117a73977bc6967d2b3107e280524c746a4d`; snapshot: `/tmp/bsc-review/cities-1228b-r1/`
- Open findings: none
- Decisions needed from the user: the merge and any publish (not asked for yet)

## Loop

- Loop ID and round: `cities-1228b-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-redraw-1228`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T19:46:18Z`

## Handoff, round 1

- Tree: `b321f0d7c0f6054de26a2483359f5865f3c61680` (this handoff file is not in it)
- Tier: Small
- Intended behavior and acceptance criteria: the site's city list points each of
  the 22 cities at its map folder of the day's second redraw (`_2026-12-28b`), made from merged main
  with the street rules of #581, in place of the first (`_2026-12-28`). Only the
  end of each `folder:` changes; no other key, city or order does.
- Changed areas and affected producers and consumers: `site/cities.yaml` only,
  read by `site.build`, `site.redraw` and the checks on the site.
- Pattern inventory: all 22 `folder:` lines; written by the `config` step of
  `python -m bike_safety_ca.site.redraw --date 2026-12-28b`.
- Verification: `make check` | base plus this change | 3,307 passed | 1 skipped |
  implementer. Each new folder exists and holds the crash map and the walking
  map; `redraw compare` found the same crashes, rankings and lists as in the old
  folders, other than the directions, shared patterns and notes #581 changes. Those
  folders hold real records, so they are not in the snapshot.
- Settled decisions (do not re-report): the folders are on the user's computer and
  not in the repository, as for every earlier date. Saved guide and share
  pictures are retaken by another thread. No merge or publish is asked for yet.
- Known limitations and out of scope: the street rules themselves (#577, #581).

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, cities-1228b-1, round 1

- Tree: b321f0d7c0f6054de26a2483359f5865f3c61680
- No findings. All 22 distinct cities point to distinct folders ending in `_2026-12-28b`, a suffix accepted by `site.redraw`. Removing only those 22 trailing letters in memory reproduced the original YAML blob ID, confirming that all other content and ordering stayed unchanged.
- Verification: YAML parsing, both blob ID checks and the reverse diff check passed. The generated maps are outside the snapshot and were not inspected.
- Verdict: accepted
