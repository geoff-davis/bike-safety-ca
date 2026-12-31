# Review: crashes-panel

## Current state

- Status: accepted in loop `crashes-panel-1`, round 2
- Next action: the user merges, after pull request 629
- Base commit: `e331b8f` (`crash-map-quick-fixes`, pull request 629); snapshot: `/tmp/bsc-review/crashes-panel-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Round 1 was sent as `map-panel-1`, a name an older, finished loop had used (`plans/map-panel_review.md`, 2026-12-08); its record was moved here and the older file left as it was.
- Loop ID and round: `crashes-panel-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-panel`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-30T23:29:23Z`

## Handoff, round 1

- Tree: 699373fb10188b0c56fab133204cc17118b5b4db
- Tier: Standard
- Intended behavior (the Recorded crashes panel, biking and walking):
  1. One opening sentence on all the crashes the filters keep: how many, the years, fatal and serious apart, the share at intersections (`citySays`). With only the area and years set it speaks for the city; with another filter it starts "With the filters on". With the city chosen it counts as the city's page does, without the crashes placed just past the line (`eg`), and says how many of those the map also shows.
  2. "In view", then "Intersections with the most crashes in view" (`topHere`): five, a button for up to 40, by plain count, with fatal and serious where there are any. It follows the map; a tap goes to the intersection and opens its pop-up. A note says it is a count and not a list of the most dangerous.
  3. "Most common kinds of crash": four rows and a button for the rest, in a few words each (`movement.brief`, by rule). The kinds where two paths crossed at a right angle keep their approved sentence whole. The full sentence stays in the detail and in print. No two kinds may shorten to the same words.
  4. "No other party recorded" is folded under its own line. At the diagram zoom and on paper the earlier titles and full wording stay.
- Changed areas: `movement.py`, `movement_map.html`, `fi.json`, README, guide and how-to text, pictures (made-up data), the demo map, tests.
- Verification: `make check`: 3679 passed, 1 skipped. Trial maps of three cities, both modes, at 1280, 820 and 390 px: totals equal the city page's on all six; the list changes on zooming; a row opens its own pop-up; no sideways scroll or script error. Looked at: phone at 390 px, print preview (five pages before and after), a shared link to a crash at 390 px. The short names of all 907 kinds on real maps are distinct within their map.
- Settled decisions (do not re-report): the wording above, five and four rows, print keeping the earlier layout.
- Known limitations and out of scope: the new Finnish is not read by a Finnish speaker; the header and the key's place are later pull requests.

## Verdict, crashes-panel-1, round 1

- Tree: 699373fb10188b0c56fab133204cc17118b5b4db
- MP-01 (confirmed, blocking) `src/bike_safety_ca/report/movement_map.html:2189`. At diagram zoom, two identical synthetic crashes produce “Car or truck turning right, same direction” under “Repeated patterns”. The individual rows retain the full sentence. Use full labels and omit the shorthand explanation for `lv===2` as well as print. Test the repeated section separately from the individual rows.
- MP-02 (confirmed, blocking) `src/bike_safety_ca/report/movement_map.html:2044`. With the city selected and one matching crash marked `eg:true`, the panel starts at “In view 1 of the 1 crash” without explaining that the city count is zero and one is just outside. Only suppress the summary when there are no matches at all. When all matches are outside, give both counts and omit the intersection share.
- Verification: 468 focused tests passed. Reproduced both findings with the movement page Node harness and synthetic crashes.
- Verdict: changes required

## Handoff, crashes-panel-1, round 2

- Tree: 654971ee72306813490acb40627497ff3d54d2a1
- MP-01, confirmed and fixed: among the diagrams (`lv===2`), as on paper, a repeated kind is said in full, without the note on the short names and with the earlier number of rows (`full`). Test: `test_a_repeated_kind_is_said_in_full_among_the_diagrams`, which reads the repeated section alone.
- MP-02, confirmed and fixed: with only crashes just outside the city left, the sentence says "no bike crashes recorded" with the years, then "The map also shows 1 just outside the city", and no share. Test: `test_the_opening_sentence_counts_the_city_as_its_page_does`.
- Changed since round 1: those two places in `movement_map.html`, one Finnish string, the tests, the rebuilt demo map.
- Verification: `make lint`, `make typecheck`; `test_movement_page`, `test_map_languages`, `test_walking_map`, `test_other_place`: 470 passed.

## Verdict, crashes-panel-1, round 2

- Tree: 654971ee72306813490acb40627497ff3d54d2a1
- MP-01 resolved. The repeated section at diagram zoom uses the full sentence and omits the shorthand note.
- MP-02 resolved. With two synthetic matches just outside the city, the panel reports zero in the city and both outside, omits the intersection share, and still counts both in view.
- All 470 focused tests passed. I also checked both cases together in the Node harness and found no new blocking issues.
- Verdict: accepted

## Handoff, crashes-panel-2, round 1

- Tree: 3102c66ecc0e72825e68f40c1c259c2509d776c1
- Snapshot: `/tmp/bsc-review/crashes-panel-r1/`; reviewer: `bsc-reviewer` (Codex); implementer: `bsc-implementer` (Claude), pane `wF:p9`; expires (UTC) `2026-12-31T01:23:05Z`; at most 3 rounds
- What this is: a check of a merge, not of the change again. Pull request 630 was accepted in the loop above. Pull requests squash-merge into main, so 630 has to be brought up to date once the one below it is in. This brings in 629's branch as just brought up to date: the publish log (plans/site.md) and 629's review record, nothing else.
- The staged diff is what the merge adds to the accepted branch. Please check that it adds nothing but that and loses nothing of the accepted change.
- Settled: the user asked for this merge on 2026-12-31 (UTC), and for updates from main between merges.

## Verdict, crashes-panel-2, round 1

- Reviewer: bsc-reviewer
- Tree: 3102c66ecc0e72825e68f40c1c259c2509d776c1
- The staged diff was empty. I verified the snapshot's Git tree ID independently. In memory, excluding the panel review record and removing only the latest map-quick review section and the 2026-12-30 21:30 UTC publish entry reproduced the accepted tree 654971ee72306813490acb40627497ff3d54d2a1 exactly. The merge preserved all accepted work. No tests rerun for this documentation-only change.
- Verdict: accepted
