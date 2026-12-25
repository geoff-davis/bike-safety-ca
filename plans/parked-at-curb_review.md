# Review: parked-at-curb

## Current state

- Status: accepted in round 3
- Next action: open the pull request; merge waits for the user
- Base commit: `03cc047` (main); snapshot: `/tmp/bsc-review/parked-at-curb-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `parked-at-curb-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-parked-at-curb`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T00:59:34Z`

## Handoff, round 1

- Tree: `9753a990d3c5a9609ab55346ab27d4cfca4fb230`
- Tier: Small
- `staged.diff` is the branch's one commit against main.
- Intended behavior and acceptance criteria: a parked car on the cyclist's side of the road is
  drawn outside the drawn cyclist, at the kerb. It was drawn on the traffic side, or over the
  cyclist, because the drawn cyclist is moved GAP pixels toward the kerb. Only the drawing moves:
  sorting (`plan` without `side`) and the stored `fit` stay as they were.
- Changed areas: `plan` in `report/movement_map.html`, and one test. California's pages change.
- Verification:
  - `make check` passed on this tree (2,679 tests).
  - All 22 site cities built from main and from this tree: the crash data in the pages is the
    same, only this line of the template differs, and no other file differs.
  - Browser, one real corner before and after, at 900 px, and at 390 px from a link to the
    crash: the cyclist, hidden before, shows between traffic and the parked car. No script
    errors. The page was printed without error; the print was not looked at closely.
  - Merged with branch `drive-on-left` in a scratch copy: no conflict, tests pass.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | parked, same way, three street widths and four scales | `test_a_parked_car_is_drawn_between_the_cyclist_and_the_kerb` | caught | |
  | parked facing the other way on the cyclist's side | none | not exercised | same formula, sign from the parked car |

- Settled decisions (do not re-report): the parked car may be drawn past the street's edge at
  low zoom; the drawing is a sketch.
- Known limitations and out of scope: stopped cars that are not parked.

## Verdict, parked-at-curb-1, round 1

- Tree: 9753a990d3c5a9609ab55346ab27d4cfca4fb230
- PAC-01 (confirmed, blocking) in `report/movement_map.html:393–397`. In the Node harness use `r={p:[{k:"bicycle",m:"B",b:0},{k:"car or truck",m:"O",b:190}],w:[[180,10],[10,10]],wc:false,ws:""}`. These are the two incoming headings on a street that bends 10°. `plan(r,1).inferred` is true, so the cyclist is on the west side with the parked car. In `q=plan(r,4.2,true)` the cyclist is at x = −39.70 but the parked path ends at x = −37.67, just 2.03 px toward traffic from the cyclist and 0.36 px away vertically. The crash dot covers the parked marker. At exactly 180° the car is correctly 9 px farther west. The offset is measured on the car's own axis, so the angle consumes the clearance. Check the final drawn positions in the cyclist's frame for skewed opposite headings and add a regression that keeps sorting unchanged.
- All 412 tests in test_movement_diagram and test_movement_page passed. The staged diff passed the reverse application check. I used synthetic Node probes and did not repeat browser checks or city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `cfc8903b9df6bcbffad5e01116d589f73ae06a4e`; snapshot: `/tmp/bsc-review/parked-at-curb-r2/`
- PAC-01 fixed another way: routes are as on main, and once the paths are cut the parked car's
  is moved straight out from the cyclist's line until its end, and what is drawn of it beside
  the cyclist's own path, are 9 pixels beyond them. Not done once the cyclist has turned.
- Tests: eight angles between the headings (PAC-01's 190 among them) on three streets at three
  scales, seen from the cyclist's heading; each also checks the sorting. The first test stays.
- Every diagram of the 22 cities drawn at 4 px a metre by main's code and by this: 706 parked
  cars' crashes drawn differently; no crash point, no other road user and no sorting changed;
  no parked car moved more than 20 pixels. `make check` passed on this tree (2,703 tests).

## Verdict, parked-at-curb-1, round 2

- Tree: cfc8903b9df6bcbffad5e01116d589f73ae06a4e
- PAC-01 verified fixed for the original 0°/190° case. The parked path now ends 9 pixels beyond the cyclist at scale 4.2.
- PAC-02 (confirmed, blocking) in `report/movement_map.html:434`. Run the new bent-street test with street 15 and skew 210 (bike 15°, parked car 225°, legs [[195,10],[45,10]]). Sorting infers the opposite side. At 4.2 px/m the test's signed clearance is −36.36 px, placing the car toward traffic. Rotate the same layout to street 285 and skew 210 and it clears by +9 px. At exactly 30° from parallel the absolute cosine for 210° is 0.8660254037844386, just below the cutoff 0.8660254037844387, so the drawing skips the adjustment. Use a tolerance in the drawing comparison or compare normalized degrees, and cover both rotations without changing sorting.
- All 436 tests in test_movement_diagram and test_movement_page passed. The staged diff passed the reverse application check. Synthetic Node comparisons against the base showed unchanged sorting, crash points and cyclist paths in the sweep. I did not repeat city builds or browser checks.
- Verdict: changes required

## Handoff, round 3

- Tree: `954da893e506f134972c9b5b6b70d586e9d9e712`; snapshot: `/tmp/bsc-review/parked-at-curb-r3/`
- PAC-02 fixed: both 30 degree comparisons in the new drawing code allow EDGE, as the page's
  other geometry tests do. The test adds both sides of 30 degrees and your two rotations.
- A sweep of all 360 bearings, 15 angles between -30 and 210, three street widths and three
  scales: 41,169 drawings, every car on the cyclist's side at least 9 pixels beyond.
- At exactly 30 degrees the sorting itself, on main too, can go either way with rotation. That is
  left alone, since sorting must not change here; so the test checks the sorting only inside it.
- `make check` passed on this tree.

## Verdict, parked-at-curb-1, round 3

- Tree: 954da893e506f134972c9b5b6b70d586e9d9e712
- PAC-01 and PAC-02 verified fixed. The 0°/190°, 15°/225° and 285°/135° cases each gave 9 pixels of clearance at 4.2 px/m.
- Across 360 rotations, sorting matched the base in all 12,960 synthetic cases. All 29,037 same-side drawings checked had at least 9 pixels of clearance within numerical tolerance, with unchanged crash points and cyclist paths. The pre-existing variation in sorting at exactly 30° remains outside this drawing change.
- All 472 tests in test_movement_diagram and test_movement_page passed. The staged diff passed the reverse application check. I did not repeat browser checks or city builds.
- No open findings.
- Verdict: accepted
