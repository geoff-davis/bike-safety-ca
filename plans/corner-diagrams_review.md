# Review: corner-diagrams

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `986b9b959769a2e487250de43d8f626de89f886a`; snapshot: `/tmp/bsc-review/corner-diagrams-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `corner-diagrams-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-corner-diagrams`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-14T21:30:00Z`

## Handoff, round 1

- Tree: `7b5171dcb4131c5c5a2b4789198d4ef83d33a450`
- Tier: Standard
- Intended behavior and acceptance criteria (issue #380 and two related asks):
  1. In the risky and stand-out views, with "Recorded crashes" on in Layers, at
     collision-diagram zoom (level 2) the crashes are drawn as their collision
     diagrams (`ovDiagrams`, pane `ovd`, z 445) instead of the per-place dots
     (`ovCrash`, now only below level 2). Laid out with `layout(DATA)` (every
     crash, no filter, as the dots), only those within 80 px of the window;
     kept across moves at one zoom; a diagram with an open pop-up stays, and a
     new zoom hands its pop-up to the new diagram of the same crash. Off again
     below level 2 and in the crashes view. The key's "Also show" adds a line
     saying so at that zoom.
  2. Over the diagrams the view's own corners also get their ring (stand-out)
     or square (risky), sized as over the crashes (base 30), because the
     diagrams cover the view's own circle and number (`dia`, `ownKeys`, `seat`
     in `drawMarks`). Kinds diamonds use base 30 then too.
  3. Rings, squares and diamonds take the click on their white band/casing
     (8 px; 6 px ring band on a phone) instead of the 2–3 px coloured line;
     the coloured lines are non-interactive. Casings of squares and diamonds
     went from 6 to 8 px.
  4. A pop-up whose content scrolls shows a faded foot with "More below ↓"
     (`.more` on `.leaflet-popup-content-wrapper`, toggled by `cue` on every
     pop-up update and on the content's scroll) until scrolled to its end;
     hidden in print and in print-preview (`body.printing`).
- Changed areas: `src/bike_safety_ca/report/movement_map.html` (drawMarks,
  ovDiagrams, markKey, Popup.include update, CSS); tests in
  `tests/test_movement_page.py` (3 new; the node stub's polyline/polygon now
  keep their options); `docs/guide.md`.
- Pattern inventory: every mark with a pop-up in `drawMarks` (ring, square,
  diamond) moved its click to the casing. `stMark` street lines were left
  as they are (6 px wide already).
- Verification: `make check` | staged tree above | 1948 passed, lint and types
  clean | none skipped | bsc-implementer-5. Browser (Berkeley test build in a
  scratch folder, never published): stand-out view at z18 with crashes on
  (diagrams round the corner inside its ring), risky view at z18, phone 390 px
  from a shared `?view=unusual&corner=` link (pop-up shows "More below ↓"),
  desktop crashes view from `?corner=…&open=1&marks=unusual,risk` (cue shown,
  ring and square drawn), print PDF of the stand-out view at z18 (diagrams,
  ring, key line printed; no cue).
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | model view, crashes on, level 2 → diagrams, no dots | test_close_in_a_model_view_draws_the_crashes_as_collision_diagrams | caught | |
  | move at one zoom keeps open diagram | same | caught | |
  | new zoom hands pop-up over | same | caught | |
  | level < 2 → dots, no diagrams | same | caught | |
  | crashes view → no model diagrams | same | caught | |
  | click on casing only | test_a_marks_white_band_takes_the_click | caught | |
  | cue on / off by scroll / off when it fits | test_a_popup_with_more_below_says_so_until_scrolled_to_its_end | caught | |
  | own corners framed at level 2 | browser only | not exercised in tests | |

- Settled decisions (do not re-report): diagrams ignore the crash filters, as
  the dots do; diagrams sit above the model's circles and the own corner is
  framed instead; the cue is CSS on the wrapper, not a button.
- Known limitations and out of scope: the address does not name a diagram
  opened in a model view (the crashes view does); in a model view at level 2
  each move runs `layout` twice (once for the hidden crashes layer in `draw`).

## Verdict, corner-diagrams-1, round 1

- CD-01 (confirmed, blocking) in `src/bike_safety_ca/report/movement_map.html:92,449–451,914–915`. Clicking a visible diagram can open another crash's record. In headless Chrome at 1350 × 950, use the movement-page fixtures AWAY plus two `_crash(si=7)` rows dated Mar and Jun 2022, CORNER, RANKED and UNUSUAL. Center the risky view on the corner at zoom 18 with Recorded crashes on. The dots are at offsets (21, 8) and (−2, 29). At the March dot's center, `document.elementFromPoint` returns June's transparent marker div in both model views. Dispatching a click there in the risky view opens June. Leaflet sets pointer events to auto on the whole interactive marker. The existing rule disables only its SVG. In a temporary browser probe, adding `.leaflet-ovd-pane .cr.leaflet-interactive{pointer-events:none}` while retaining the existing `.hit` rule made each center open its own record. Please cover overlapping marker boxes in both model views.
- The staged diff checked against the snapshot. All 334 movement-page tests passed. Browser probes used synthetic records on desktop. I did not repeat phone or print checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `c826dcfade0877503d0c5968608e814b6181b806`; snapshot `/tmp/bsc-review/corner-diagrams-r2/`
- CD-01 fixed: `.cr.leaflet-interactive{pointer-events:none}` (movement_map.html line 92), not scoped to the `ovd` pane: the recorded crashes view's diagrams are the same divIcons in the marker pane and had the same overlap, so the rule covers both views. `.cr .hit{pointer-events:all}` is kept, so the drawn shapes take the click and it bubbles to the marker; keyboard focus (Tab/Enter on the marker div) is unchanged.
- Test: `test_only_a_diagrams_own_shapes_take_its_click` (tests/test_movement_page.py). The node harness has no hit-testing, so the overlap itself rests on your browser probe of the same rule.
- Checks: `make lint`, `make typecheck` clean; `tests/test_movement_page.py` 335 passed.

## Verdict, corner-diagrams-1, round 2

- CD-01 resolved. In Chrome at zoom 18, the March and June dots each opened their own record in the risky, stand-out and recorded crashes views. I repeated the synthetic overlap case in a narrow window with popup auto-pan disabled to isolate click targeting. Both sets of checks passed.
- The staged diff checked against the snapshot and all 335 movement-page tests passed. I did not repeat print checks. No blocking findings remain.
- Verdict: accepted
