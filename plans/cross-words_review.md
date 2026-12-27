# Review: cross-words

## Current state

- Status: complete
- Next action: open the pull request; the merge waits for the user
- Base commit: `f231502`; snapshot: `/tmp/bsc-review/cross-words-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `cross-words-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-cross-words`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-27T15:00:54Z`

## Handoff, round 1

- Tree: `4c6b1327695df44ad9afbeec1ac916250bdb86fa`
- Tier: Small
- Intended behavior and acceptance criteria: a reader asked whether "the cyclist was going
  straight and a car or truck was going straight, coming from the cyclist's right" means the
  driver was crossing at a right angle. Pages now say "a cyclist and a driver whose paths crossed
  at a right angle were both going straight; the driver came from the cyclist's right". A line
  about one intersection says "on cross streets" in place of "whose paths crossed at a right
  angle". About 1 in 8 of these crashes is between corners, where the other party may have left a
  driveway, so citywide lists and single crashes never say "cross streets".
- Changed areas and affected producers and consumers: words only. The recorded kind stays the key
  for grouping, filters and shared links (`SAID` maps it to words).
- Pattern inventory: every caller of `movement.plain` for a kind: `movement.render`'s `SAID`
  (shared words); `ranking` table, `site/build` ranked table, `site/deck` (two) say it at a
  corner. On the map page `inWords` is swapped in `sitePopup` and `kindsTable`, the two places
  about one intersection; the picked kind, the list of kinds and print's causes keep the shared
  words. `conflict` words ("crossing") do not hold this line and are unchanged.
- Verification: `make check` | the staged files | 2992 passed, 1 skipped | implementer. Looked at
  in a browser on a copy of a city's map with this change applied: 390 px, a shared link to a crash
  (its card reads the parties' own directions, unchanged), print (right-angle wording), and an
  intersection's pop-up ("on cross streets"); no page errors.
- Settled decisions (do not re-report): drivers turning, and cyclists turning, keep the old form.
  Other parties (pedestrian, other vehicle) keep it too. The two phrases reach the page as data
  (`CROSS`), so the Finnish table, which translates the recorded kinds, needs no new text.
- Known limitations and out of scope: no map is redrawn and nothing is published here.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, cross-words-1, round 1

- Tree: 4c6b1327695df44ad9afbeec1ac916250bdb86fa
- No blocking findings. I verified in the generated map with a synthetic crash that the recorded pattern key stays intact, the shared wording says “at a right angle” and the intersection pop-up says “on cross streets”. The existing conflict grouping still combines both sides as “crossing”.
- All 22 tests in test_cross_words.py and test_map_languages.py passed serially. I ran the map probe in Node and did not independently repeat Chrome or the full suite.
- Verdict: accepted
