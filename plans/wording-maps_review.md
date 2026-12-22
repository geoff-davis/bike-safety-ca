# Review: wording-maps

## Current state

- Status: complete (accepted in round 1)
- Next action: open the pull request; merge and publish wait for Geoff
- Base commit: `7cc9e34`; snapshot: `/tmp/bsc-review/wording-maps-r1/`
- Open findings: none yet
- Decisions needed from the user: merge and publish (both wait for Geoff's own later word)

## Loop

- Loop ID and round: `wording-maps-1`, round 1 of at most 3
- Implementer: `bsc-implementer-4` (Claude), over Remote Control, with no Herdr pane, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HH2Q3LJ3H4q7eTb84`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T19:52:22Z`

## Handoff, round 1

- Tree: `8a0dd7ee24c93341e5d096334b67509817427625`
- Tier: Small
- Intended behavior: `site/cities.yaml` points the 22 cities at folders ending `_watch_2026-12-22`, whose maps and printed lists carry the wording of PR 491. Only the date in each `folder:` changes; the `_2026-12-21d` folders stay in place as the way back.
- How they were made: from `dccafee` (PR 491). Each city's ranking files were copied unchanged; `checks.rough_change` (where the city had it) and `report --pdf` ran again with the same tables and routes. PR 492, merged since, changes only site pages. The map build reads one site function (`build.route_studies_in`), which it leaves alone; Los Altos drawn again on this base was compared with the folder's map (see the end of this file).
- Verification (output/ is not for the reviewer, so this is my own evidence):
  - Every constant the 22 maps hold, compared value by value with the old maps: no number, count, rank, place or list length differs. The differences are text, and the new `SAID` word table. Rankings and other tables are byte-identical; the lists' rows name the same intersections in the same order.
  - All 22 new maps open at 390 px with no script error or overflow, and none shows the old wording.
  - `make check` | tree above | passed, 2,369 tests | implementer.
  - A full local site build with these folders on this base is running; its result goes in the pull request.
- Settled decisions: no refit, since no model code or data changed.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, wording-maps-1, round 1

- Tree: 8a0dd7ee24c93341e5d096334b67509817427625
- Findings: none. The staged diff applies in reverse against the snapshot. I parsed site/cities.yaml and verified that all 22 distinct city IDs map to distinct folders with matching city prefixes. Each change replaces only the _watch_2026-12-21d suffix with _watch_2026-12-22. No other settings changed.
- Scope: The generated maps and printed lists are outside the snapshot. Their contents and availability rely on the implementer's checks.
- Verdict: accepted

## Note after the verdict (implementer)

Los Altos drawn again on `7cc9e34` gives a crash map and stand-out list identical, byte for byte, to the folder made from `dccafee`.
