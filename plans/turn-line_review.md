# Review: turn-line

## Current state

- Status: complete
- Next action: none; the merge waits for the user
- Base commit: `82a37f3e215c1afcfe36884c938471147982c6fb`; snapshot: `/tmp/bsc-review/turn-line-r2/`
- Open findings: none; TL-01 fixed
- Decisions needed from the user: the merge, a redraw and any publish (not asked for)

## Loop

- Loop ID and round: `turn-line-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-turn-line`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T02:15:55Z`

## Handoff, round 1

- Tree: `ec6ebf9b37f12d9055d73c1f0e32e3743d857166` (this handoff file is not in it)
- Tier: Standard
- Intended behavior and acceptance criteria: in the crash map's collision
  diagrams a turning party's arrow ends at the crash, so a turn cut off early
  reads as going straight. The rest of the turn, and 16 pixels of the street it
  leads into, is now drawn as a thin dashed line in the party's color, under the
  drawing's arrows and dots, with no arrowhead. Only for a right, left or U-turn
  whose arrow, as drawn, shows less than 45 degrees of the turn. Under a count at
  least 24 pixels of the line are clear of the count's edge. A map without
  directions gets no such code. Crash points, arrows, sorting and counts do not
  change.
- Changed areas and affected producers and consumers: `movement_map.html`:
  `plan` returns `after` (party to the rest of its route, null once the turn is
  made), new `onto`, `onward` (the points) and `onwardLine` (the SVG), called
  in `cornerMarks` and `diagram`; the key's sentence and a row in "How to read a
  diagram". `docs/guide.md`, tests, and the demo map rebuilt from the template.
- Pattern inventory: both places that draw a plan's arrows (`cornerMarks`,
  `diagram`) draw the line. A map that keeps left mirrors `after` as it does
  `paths`.
- Verification: `make check` | base plus this change | 3,340 passed | 1 skipped |
  implementer. Looked at trial maps in a browser at computer width, 390 px, in
  print and from a shared link to a crash: the line shows in each, the key's row
  reads apart from the backing row, and a crash away from an intersection is not
  cut off (`.cr svg` has overflow visible).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | early turn gets the line, ending on the street turned into | early right turn | exercised | |
  | 45 degrees shown, or going straight: none | oncoming cyclist, straight cyclist | exercised | |
  | clear of a count | three turns, three counts, three zooms | exercised | |
  | a cyclist alone | left turn alone | exercised | the crash point is on the approach |
  | rear end, arrow shortened | turning cyclist | exercised | the line starts at the arrow's end |
  | traffic keeps left | mirrored turn | exercised | |
  | no directions | page text | exercised | |

- Settled decisions (do not re-report): the 45 degree cut, the thin dashed look
  and the line's greatest width of 3 pixels; a line partly under another party's
  arrow stays there; the line shows the reported turn, not where the party went.
- Known limitations and out of scope: walking maps have no directions, so no
  line; the room a drawing is given does not count the line; the tour decks.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| TL-01 | important | yes | `movement_map.html`, `onward` | fixed | the count's center is passed in; the clearance test now measures from the crash point and has a car's line that starts beside it |

## Verdict, turn-line-1, round 1

- Tree: ec6ebf9b37f12d9055d73c1f0e32e3743d857166
- TL-01 (confirmed, blocking) — `report/movement_map.html:555–568,741`. `onward` measures clearance from the start of the party’s dashed line. The count is centered at the plan’s crash point, which can differ from the car’s arrow tip. With `[bike("D", 0), car("D", 0)]`, k=1.05 and count 11, the car’s line starts at (6.825, 15.025) and the count is centered at (12.925, 15.025). Only about 20.3 pixels of the line are outside the circle of radius badge(11) − 1.5, below the required 24. At k=4 and count 40 the same case leaves about 16.2 pixels. Pass the actual count center (q.x, q.y) to the clearance calculation. Test the other party’s line against that center, since the existing single-cyclist test measures from line[0] and cannot catch this.
- Verification: Reverse diff check and all 725 tests in test_movement_diagram, test_corner_marks and test_movement_page passed. I reproduced TL-01 by sampling the template’s JavaScript paths with Node on synthetic movements. I did not inspect real maps.
- Verdict: changes required

## Handoff, round 2

- Tree: `8a874fcc682ca1b85cd739f05f10dee07c063e02` (this handoff file is not in it)
- TL-01 confirmed and fixed: `onward` takes the count's center (`q.x`, `q.y`) and
  measures the 24 pixels from its edge. The clearance test measures from the
  crash point, at four zooms, and has the reviewer's case of a cyclist and a car
  turning side by side. The demo map is rebuilt.
- Verification: `make lint` and `make typecheck` pass; `test_movement_diagram`,
  `test_corner_groups` and `test_movement_page`: 747 passed.

## Verdict, turn-line-1, round 2

- Tree: 8a874fcc682ca1b85cd739f05f10dee07c063e02
- TL-01 resolved. The template and rebuilt demo pass the actual count center to `onward`. For the side-by-side turns from round 1, the car’s line now clears the count by about 26.3 pixels at k=1.05 with count 11 and 25.1 pixels at k=4 with count 40. Both exceed the 24-pixel minimum. No new blocking findings.
- Verification: 768 tests passed across test_movement_diagram, test_corner_marks, test_movement_page and test_corner_groups. I independently sampled the JavaScript paths with Node using synthetic movements at four zooms. I did not inspect real maps.
- Verdict: accepted
