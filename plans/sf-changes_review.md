# Review: sf-changes

## Current state

- Status: accepted, round 1
- Next action: none
- Base commit: `f794812`; snapshot: `/tmp/bsc-review/sf-changes-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `sf-changes-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane wF:p9, worktree `/home/geoff/Projects/personal/bike-safety-ca-sf-changes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-27T17:13:58Z`

## Handoff, round 1

- Tree: `404192899205a8cf3cc788bc4b1c4b564682d464`
- Tier: Small
- Intended behavior and acceptance criteria: four San Francisco street changes missing from
  `config/streets/san_francisco_changes.yaml`, each with an answer in `walking_answers.yaml`:
  - 2nd Street, Market to King Streets, rebuilt by fall 2020 (December 2020, the latest month
    that fits): every intersection between, the two ends `ends_here`; counts for walking.
  - Market Street at McCoppin Street, summer 2023 (September 2023); counts for walking.
  - 4th Street at Berry Street, January 2021, paint and signs: `paint_only`.
  - Divisadero Street at Oak Street, April 2021, daylighting and signals: `paint_only`.
- Changed areas: the two lists; one assertion in `tests/test_corner_change.py` that named
  July 2022 as the earliest month now names the three earlier projects.
- Verification: `make check` | tree above, before this file | 2,992 passed, 1 skipped | run by
  implementer. Corner states recomputed in a private folder: they follow the rules in
  `docs/changed_corners.md` (watched four years, then listed on the record since).
- Settled decisions (do not re-report): the rules and which kinds of change count are
  Geoff's; the sources were read on December 27, 2026; `sf_quick_builds.yaml` stays as is
  because a study counts it; maps are not redrawn here, so a site build stops on San
  Francisco's until they are.
- Known limitations and out of scope: Divisadero's other nine corners.

## Verdict, sf-changes-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 404192899205a8cf3cc788bc4b1c4b564682d464
- No correctness findings. I ran both San Francisco lists through past_changes.corners with and without the walking answers, using exact coordinates as site IDs. The four projects yielded 23 distinct entries in each mode. The 18 interior 2nd Street entries and Market at McCoppin count. Market and King are the only 2nd Street endpoints. Berry at 4th and Oak at Divisadero retain paint_only.
- The staged diff passed the reverse application check. All 39 tests in test_corner_change.py and test_change_files.py passed. This snapshot review did not independently verify street coverage against GIS, revisit external sources or recompute the private corner states.
- Verdict: accepted
