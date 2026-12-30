# Review: route-maps-priority-places

Reviewed under the name `route-maps-wording`, which an earlier record already had; moved here afterwards.

## Current state

- Status: complete, accepted in round 1
- Next action: none
- Base commit: `780928544494380aa2b129b1c1ac4598c0a57051`; snapshot: `/tmp/bsc-review/route-maps-wording-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `route-maps-wording-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wG:p7`, worktree `/home/geoff/Projects/personal/bike-safety-ca-route-maps`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-31 00:36`

## Handoff, round 1

- Tree: `a527e0cff87d3e949e1f2f69816dba2265acce57` (the merge script checks the pushed commit against it)
- Tier: Small. One label's words, a guide's text and two pictures; no guard is added, removed or loosened.
- Intended behavior and acceptance criteria: the redrawn route maps (walkbike-routes #232 and #233)
  call their layer and list "Priority places", have the layer on when they open, open at the
  longest trip the study counts, and list barriers under "Changes that would open new routes".
  The city page's two lists under a route study now read "Priority places for walking (5)" and
  "Priority places for biking (5)", and How to use says what the new maps show.
- Changed areas and affected producers and consumers: `site/build.py` (`_study`, the summary
  line only: the lists, their order, links and addresses are as before), `site/how-to.md`
  (the headings are unchanged, so every address into the page still works), its two route map
  pictures, one test.
- Pattern inventory (class-level fixes): `git grep -niE "walking priorities|biking priorities|cycling priorities|meet traffic danger"`
  over `src`, `site`, `docs`, `scripts` and `tests` finds none left. In a trial build with the new
  exports the first three appear nowhere; "Where routes meet traffic danger" stays as a heading of
  the route maps' own guide and of their method pages, which walkbike-routes writes.
- Verification: `make check` | the staged files | 3,656 passed, 1 skipped, coverage 93.09% | run by the implementer.
  A whole trial site with the new route exports built with its own checks; the Berkeley page and the
  two pictures were looked at, the page at 1200 and 390 px.
- Settled decisions (do not re-report):
  - `site/cities.yaml` is left alone on purpose. The pull request that points the site at the new
    exports remakes the crash maps with them and comes from another session. This one is to be merged
    just before it, and not published without it: today's exports have the old names.
  - The two pictures are of the new export of Berkeley High, for that reason.
- Known limitations and out of scope: the wording of walkbike-routes' own guide and method pages.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, route-maps-wording-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: a527e0cff87d3e949e1f2f69816dba2265acce57
- No blocking findings. With seven synthetic entries per mode the city page shows “Priority places for walking (5)” followed by “Priority places for biking (5)”. Single-mode and empty studies show only the applicable lists. The guide keeps its headings, and the two staged Berkeley pictures match the revised layer and list instructions.
- Verification: 30 focused site tests passed. The new route exports are outside this snapshot, so I could not independently exercise their defaults or barrier sorting. The handoff's publication dependency still applies.
- Verdict: accepted
