# Review: cities-1228

## Current state

- Status: complete
- Next action: none; the merge waits for the user
- Base commit: `f8743679e238d2b4359234aeb84130a1c44d6fa5`; snapshot: `/tmp/bsc-review/cities-1228-r1/`
- Open findings: none
- Decisions needed from the user: the merge and any publish (not asked for yet)

## Loop

- Loop ID and round: `cities-1228-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-redraw-1228`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T17:45:54Z`

## Handoff, round 1

- Tree: `4d73d18144351358ac4869f8826fa3062e02ab4a` (this handoff file is not in it)
- Tier: Small
- Intended behavior and acceptance criteria: the site's city list points each of
  the 22 cities at its map folder redrawn on 2026-12-28 with the street rule of
  #577, in place of the 2026-12-27 folder. Only the date at the end of each
  `folder:` changes; no other key, city or order does.
- Changed areas and affected producers and consumers: `site/cities.yaml` only,
  read by `site.build`, `site.redraw` and the checks on the site.
- Pattern inventory: all 22 `folder:` lines; written by the `config` step of
  `python -m bike_safety_ca.site.redraw --date 2026-12-28`.
- Verification: `make check` | base plus this change | 3,256 passed | 1 skipped |
  implementer. Each new folder exists and holds the crash map and the walking
  map; `redraw compare` found the same crashes, rankings and lists as in the old
  folders, other than the drawing data and wording #574 to #577 change. Those
  folders hold real records, so they are not in the snapshot.
- Settled decisions (do not re-report): the folders are on the user's computer and
  not in the repository, as for every earlier date. Saved guide and share
  pictures are retaken by another thread. No merge or publish is asked for yet.
- Known limitations and out of scope: the street rule itself (#577).

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, cities-1228-1, round 1

- Tree: 4d73d18144351358ac4869f8826fa3062e02ab4a
- No findings. The staged diff covers only `site/cities.yaml`. All 22 unique cities have distinct folders ending in 2026-12-28. Reverting just those date suffixes in memory reproduced the base blob ID in the diff, confirming that all other text and ordering are unchanged.
- Verification: YAML parsing, both blob ID checks and the reverse diff check passed. The generated maps were outside the snapshot and were not inspected.
- Verdict: accepted
