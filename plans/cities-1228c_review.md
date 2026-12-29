# Review: cities-1228c

## Current state

- Status: complete
- Next action: none; the merge waits for the user
- Base commit: `33dfb50cbe4cee1a82449556c9d2784d66ac0a63`; snapshot: `/tmp/bsc-review/cities-1228c-r1/`
- Open findings: none
- Decisions needed from the user: the merge and any publish (not asked for yet)

## Loop

- Loop ID and round: `cities-1228c-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-redraw-1228`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T03:44:42Z`

## Handoff, round 1

- Tree: `918e95bd7a1f13d9e843dab998a507d737b7c0f8` (this handoff file is not in it)
- Tier: Small
- Intended behavior and acceptance criteria: the site's city list points each of
  the 22 cities at its map folder of the day's third redraw (`_2026-12-28c`), made from merged main
  with the turn line of #585 and the neighbouring cities' names of #584, in place of the second (`_2026-12-28b`). Only the
  end of each `folder:` changes; no other key, city or order does.
- Changed areas and affected producers and consumers: `site/cities.yaml` only,
  read by `site.build`, `site.redraw` and the checks on the site.
- Pattern inventory: all 22 `folder:` lines; written by the `config` step of
  `python -m bike_safety_ca.site.redraw --date 2026-12-28c`.
- Verification: `make check` | base plus this change | 3,379 passed | 1 skipped |
  implementer. Each new folder exists and holds the crash map and the walking
  map; `redraw compare` found the same crashes, directions, ranks and lists as in the old
  folders, other than the neighbouring city's name (`shared_with`) #584 puts back, and file fingerprints. Those
  folders hold real records, so they are not in the snapshot.
- Settled decisions (do not re-report): the folders are on the user's computer and
  not in the repository, as for every earlier date. Saved guide and share
  pictures are retaken by another thread. No merge or publish is asked for yet.
- Known limitations and out of scope: the turn line and the names themselves (#584, #585).

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, cities-1228c-1, round 1

- Tree: 918e95bd7a1f13d9e843dab998a507d737b7c0f8
- No blocking findings. All 22 distinct folder entries change only from `_2026-12-28b` to `_2026-12-28c`. City order and all other keys are unchanged.
- The YAML reverse patch check passed. The only difference between the handoff in the diff and the snapshot is the filled-in tree ID. I did not inspect the external map folders or rerun the full suite.
- Verdict: accepted
