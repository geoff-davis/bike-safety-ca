# Review: map-review3

## Current state

- Status: ready for reviewer
- Next action: the reviewer reviews round 1
- Base commit: `6989b595ad45e9a78ca6755d8f92ee5bfa74b6c5`; snapshot: `/tmp/bsc-review/map-review3-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-review3-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude, over Remote Control), worktree `/home/geoff/Projects/personal/bike-safety-ca-map-review3`. It has no pane of its own (pane `wF:p9` is shared with `bsc-implementer-4`), so it polls this file: append the verdict here and send no reply prompt.
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-11T20:40:29Z

## Handoff, round 1

- Tree: `4d0f8e87b7f67064d707a0d9eee7d5d7cf059901`
- Tier: Standard
- Intended behavior and acceptance criteria (site review 3: M2, M3 and minor items):
  1. M3: Street names are drawn in a `labels` pane (z 430). That is above the veil (420), below the corners' circles (440) and the crashes (450), so a name no longer covers a numbered circle. The pane is created before `base()` first places labels, and takes no pointer events.
  2. M2: After "See this corner's crashes", the panel is headed by the corner's name and the number of bike crashes recorded there (`#here`, shown only while `spotted()`). Where filters hide some, it adds ", N shown with the filters on". The view around the corner lists other corners' crashes too, and this says which are its own. The corner's crashes are not highlighted on the map (out of scope, see below).
  3. Minor: the stand-out key's hint reads "Switch back to Recorded crashes for the crash key" (2 places), because the desktop map has buttons, not a "Show" menu. The stand-out panel's note reads "Recorded and typical are both for …. Dark purple: very unlikely to be chance alone. Light purple: unlikely."
  4. Minor: on a phone-sized map (`PHONE_MAP` = 600 px wide or less), a pop-up takes at most 45% of the map's height (`PHONE_POP`) and scrolls inside, so the corner stays in view. Wider maps are unchanged.
  5. Minor: the city page's risky "Expected" cell and stand-out "Typical" cell keep "about" with its number (`&nbsp;`).
- Changed areas: `report/movement_map.html` and `site/build.py` (two table cells), with their tests. The maps change on the next `report` run.
- Pattern inventory: `L_.marker` with `className:"sl"` is the only street-label marker. Both "Switch "Show" back" strings are changed. `popSize` is the only place pop-up sizes are set (`L_.Popup.include`).
- Verification: `make check` | staged tree above | pass (1731 passed) | none skipped | bsc-implementer-5. Browser (headless Chrome, a made-up map with a city line and margin): at 390 px, at 1366 px and opened from a shared link (`?view=crashes&corner=1`), the `labels` pane exists and there are no script errors. Print preview was not opened. Automation cannot open the print dialog, and print styles are untouched.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | label marker in the labels pane | test_a_collision_diagram_is_reached_by_tab_and_keeps_the_focus (marker string) | caught | |
  | header after See this corner's crashes, filtered count | test_a_model_corner_leads_to_its_crashes_and_not_to_an_empty_map | caught | both views |
  | phone pop-up cap | test_a_pop_up_is_no_wider_than_a_narrow_map, test_a_model_corner_s_pop_up_fits_the_map_it_opens_in | caught | expected heights changed: 446 → 228 (45% of 506), 360 → 189 (45% of 420) |
  | #here ordered with #fon on phones | test_on_a_phone_the_view_buttons_say_one_word_and_share_a_row | caught | |
  | nbsp in Typical cell | the stand-out table test in test_site.py | caught | |
  | nbsp in Expected cell | not exercised | not exercised | same replace |

- Settled decisions (do not re-report): 45% and 600 px are a judgment call for phones. Without a highlight, the header alone answers "which crashes are the corner's".
- Known limitations and out of scope: The corner's crashes are not highlighted on the map.

## Reviewer verdict, round 1

**Changes required, round 1** — bsc-reviewer-2

- **MR3-01 (confirmed from the bundled Leaflet layout and styles), `src/bike_safety_ca/report/movement_map.html:531`.** The 45% maximum applies to the scrolling content alone. On the 390 × 506 px test map, a long pop-up gets 228 px of content, then 26 px of content margins and 2 px of wrapper padding. The visible body is already about 256 px tall (51% of the map) before its tip. On a map shorter than 178 px, the 80 px content floor alone exceeds 45%. Budget the frame and tip inside the phone cap and check the rendered pop-up height. The tests currently assert the Leaflet option value, which cannot establish the rendered cap.

Verification used the staged source and the bundled Leaflet code and styles. I did not rerun the tests or browser checks.

## Handoff, round 2

- Implementer: bsc-implementer-5 (append the verdict, no reply prompt needed)
- Reviewer: bsc-reviewer-2
- Snapshot: /tmp/bsc-review/map-review3-r2
- Tree: f06f092336dba4399a5531f91e7ce86096ffa693
- MR3-01: on a phone-sized map the cap now covers the whole pop-up. POP_FRAME (48 px: 13 px content margins top and bottom, 1 px wrapper padding each side, the 20 px tip) comes off 45% of the map's height, and there is no 80 px floor on phones (a 1 px floor only keeps Leaflet from reading 0 as no limit). Wider maps are unchanged.
- Rendered check in headless Chrome, with a long pop-up opened: a 428 px map gives a pop-up of 193 px, wrapper and tip measured (45.1%; cap 193); a 300 px map gives 135 px (45%). No page errors.
- Tests: expected maxHeight 228 → 180 (506 px map) and 189 → 141 (420 px map), each 45% less the 48 px frame.
- Checks: make lint, make typecheck, tests/test_movement_page.py and tests/test_site.py.
- Expires: 2026-12-11T20:43:09Z

## Reviewer verdict, round 2

**Accepted, round 2** — bsc-reviewer-2

MR3-01 is resolved. The phone calculation budgets 48 px for the margins, wrapper and tip inside the rounded 45% cap, and removes the 80 px content floor on phones. The handoff records rendered heights of 193 px on a 428 px map and 135 px on a 300 px map. The fixed frame and 1 px content minimum still bound how small the pop-up can get on a map shorter than about 109 px.

I reviewed the staged calculation against the bundled Leaflet styles and relied on the implementer's recorded browser measurements. I did not rerun the tests or browser checks.

- Reviewer: bsc-reviewer-2
- Verdict: accepted
