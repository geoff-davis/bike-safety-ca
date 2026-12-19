# Review: edith-change

## Current state

- Status: ready for reviewer
- Base commit: `e42c86de81bf9f53b6d1aef40022a30f85fd71aa`; snapshot: `/tmp/bsc-review/edith-change-r1/`
- Decisions needed from the user: none (Geoff chose to record this change dated March 2021)

## Loop

- Loop ID and round: `edith-change-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-edith-change`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T03:30:49Z`

## Handoff, round 1

- Tree: `e8bedf8094dfa88787309b212f8ddd77cc0135a1`
- Tier: Small (one entry in a data list)
- Intended behavior: `config/streets/changes.yaml` gains a confirmed physical change (`kind: signal`) at Foothill Expressway / West Edith Avenue, Los Altos, month 2021-03, from 2020-12: Santa Clara County's pedestrian sensors, signal poles with mast arms and replacement cameras. The county's project page scheduled the work for December 2020 to March 2021; a September 23, 2022 release calls it complete. March 2021 is the scheduled finish, as the comment and label say. Check: the entry parses and matches the corner (street keys `EDITH AVENUE`, `FOOTHILL EXPRESSWAY`; `at` within 40 m of the ranked corner at 37.38133, -122.12127), the label and map label say only what the sources say, and the watch rule reads it as physical.
- Verification: `make check` | staged tree | pass, 2220 tests | bsc-implementer-3. The watch rule run on Los Altos with this list (aggregates only) places the change (0 not placed) and gives the corner `cleared`, reason `not_since`, with 1 bike crash since.
- Settled decisions (do not re-report): March 2021 as the month (Geoff's decision); cutoff `confirmed` because a source confirms it was built; the project's other intersections are not recorded.

## Verdict, edith-change-1, round 1

- Tree: e8bedf8094dfa88787309b212f8ddd77cc0135a1
- Verified the snapshot tree and reverse-checked the one-file diff. The Los Altos entry parses once, normalizes to EDITH AVENUE and FOOTHILL EXPRESSWAY, and lies 4.26 m from the supplied ranked point, within 40 m.
- The timeline reads a December 2020 signal event. Both labels distinguish the scheduled March 2021 finish from confirmed completion. The watch rule uses March 2021 as a physical change. A synthetic check with one crash since and 60 months elapsed returned cleared with reason not_since.
- 62 focused tests passed. The labels agree with the handoff’s source summary. The county page and release were outside the snapshot, so I could not independently verify their wording or the pole size detail. No blocking findings.
- Verdict: accepted
