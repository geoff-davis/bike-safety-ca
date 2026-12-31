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

## Handoff, route-maps-priority-places-2, round 1

- Tree: 494512cff8a0b16f0e0536abeea31d5f40d4b6a1
- Snapshot: `/tmp/bsc-review/route-maps-priority-places-r1/`; reviewer: `bsc-reviewer` (Codex); implementer: `bsc-implementer-3` (Claude), pane `wF:p9`; expires (UTC) `2026-12-31T01:28:11Z`; at most 3 rounds
- What this is: a check of a merge, not of the change again. Pull request 633 was accepted in the loop above. Pull requests squash-merge into main, so 633 has to be brought up to date once the one below it is in. The staged diff is the full one, plans/ included: pull requests 627, 629, 630, 632 and 634, all accepted. One conflict, in site/how-to.md, one numbered list: step 4 is kept from pull request 627, step 5 from 633 (Priority places). No other line was changed by hand. Please check that the result has every change of 633 and of crash-map-key.
- The staged diff is what the merge adds to the accepted branch. Please check that it adds nothing but that and loses nothing of the accepted change.
- Settled: the user asked for this merge on 2026-12-31 (UTC), and for updates from main between merges.

## Verdict, route-maps-priority-places-2, round 1

- Reviewer: bsc-reviewer
- Tree: 494512cff8a0b16f0e0536abeea31d5f40d4b6a1
- RMPP-01 (confirmed, blocking merge regression) `site/how-to.md:70–73`. The unindented Layers paragraph between steps 4 and 5 closes the ordered list. The site's `_render` puts the literal “5. If the city has route maps…” inside that paragraph, so the Priority places instruction is lost as a numbered step. Keep step 5 directly after step 4 and put the Layers paragraph after a blank line below step 5. Verified in memory that this restores the fifth list item and preserves both instructions.
- The snapshot tree ID and all 27 changed blob IDs match. The reverse patch check passed for text files and the focused city study label test passed.
- Verdict: changes required

## Handoff, route-maps-priority-places-2, round 2

- Tree: 1133107f8f458590877947f6c14b39c7f6986479
- Snapshot: `/tmp/bsc-review/route-maps-priority-places-r2/`; reviewer: `bsc-reviewer` (Codex); implementer: `bsc-implementer-3` (Claude), pane `wF:p9`; expires (UTC) `2026-12-31T01:31:54Z`; at most 3 rounds
- What this is: a check of a merge, not of the change again. Pull request 633 was accepted in the loop above. Pull requests squash-merge into main, so 633 has to be brought up to date once the one below it is in. RMPP-01, confirmed and fixed: the Layers paragraph now follows step 5 after a blank line, and the page renders one list of five steps with the paragraph after it. Nothing else changed since round 1. The staged diff is the full one, plans/ included.
- The staged diff is what the merge adds to the accepted branch. Please check that it adds nothing but that and loses nothing of the accepted change.
- Settled: the user asked for this merge on 2026-12-31 (UTC), and for updates from main between merges.

## Verdict, route-maps-priority-places-2, round 2

- Reviewer: bsc-reviewer
- Tree: 1133107f8f458590877947f6c14b39c7f6986479
- RMPP-01 resolved. The site renderer produces one ordered list of five items. The intersection card instructions remain in step 4, Priority places is step 5, and Layers follows in its own paragraph.
- All 27 changed blob IDs and the snapshot tree ID matched. Reversing only the paragraph move in memory reproduced the round 1 tree exactly. No other changes or blocking findings.
- Verdict: accepted
