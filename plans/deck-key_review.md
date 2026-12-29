# Explain the map's dashed turn line in a deck's key

- Status: accepted in round 2
- Next action: the user, on the merge
- Base commit: `02246a1`; snapshot: `/tmp/bsc-review/deck-key-1-r2/`
- Open findings: none
- Decisions needed from the user: the merge

## Loop

- Loop ID and round: `deck-key-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-deck-key`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T04:18:57Z`

## Handoff, round 1

- Tree: `78e991604ba15d76ca7f1d5a6c8c7d3d56a63493`
- Tier: Standard
- Intended behavior: since #585 the crash map carries a turn on past the crash as a dashed line where the arrow does not show it. A deck's key under the picture of a corner's crashes says "Dashed line: the rest of a turn." only where the picture has one, and "Arrows end at the crash, so a turn can look straight." only where a turn's arrow looks straight and has no line.
- Changed areas: `site/corner_drawings.py` (`_KINDS` asks the map which it draws, with the map's own `onward`, `trail`, `short` and `heavy`), `site/deck.py` (`Sketch`, `pick_sketch`, `key`), their tests.
- Conditions: the bend is measured without the arrowhead (9 pixels, scaled as `arrow()` scales it), because a bend under the head is not seen; below 30 degrees the arrow counts as straight. In the eleven cities measured the undashed arrows bend 11 degrees or 37 and more. A map from before the line has no `plan.after`: its straight turns still get the old sentence.
- Verification: full `make check` passed; tried on the 22 cities' maps.
- Settled decisions (do not re-report): the wording; that the map draws no line where the bend is under the arrowhead.
- Known limitations and out of scope: the map itself is not changed. The how-to, README and share pictures were retaken from the new maps and did not need replacing.

## Verdict, deck-key-1, round 1

- Tree: 78e991604ba15d76ca7f1d5a6c8c7d3d56a63493
- DK-01 (confirmed, blocking) — `src/bike_safety_ca/site/corner_drawings.py:63–69` and `site/deck.py:686–689`. Maps from before grouping still qualify for a sketch through `pattern_drawn`, but `if(grouped)` skips all their turn checks. I ran `_KINDS` in Node with no `cornerGroups`, three individually drawn right turns (movement D), each with a straight path from (0,0) to (46,0) and no continuation. It returned all three drawings with both flags false. For a shared right-turn pattern the old key explained why the arrows look straight. The new key omits that explanation. Check the individually drawn plans too, excluding missing and nonmeeting plans, and add an ungrouped regression case. The existing pre-line test still defines `cornerGroups`.
- Verification: The source and test diff passed the reverse patch check. All 80 focused tests in test_corner_drawings, test_deck_both and test_deck passed after rerunning the browser tests outside the sandbox. I used synthetic movements only.
- Verdict: changes required

## Handoff, round 2

- Tree: `56d4ad97ff718a498f7a750e1882f52901911e24`
- DK-01 fixed: the crashes a map from before the groups draws one by one are checked too, without those it does not draw (no plan, or paths that do not meet). `drawn` is made from the same list. Tested for a straight turn, one that does not meet and one whose arrow bends, on a map with no `cornerGroups`.
- Verification: `make lint`, `make typecheck`, `tests/test_corner_drawings.py`, `tests/test_deck_both.py` and `tests/test_deck.py` passed.

## Verdict, deck-key-1, round 2

- Tree: 56d4ad97ff718a498f7a750e1882f52901911e24
- DK-01 resolved. The same list now drives both the drawing count and turn checks. Replaying the three ungrouped right turns from round 1 in Node returned three drawings, `straight=true` and `onward=false`. The key now explains why these turns look straight. No new blocking findings.
- Verification: All 83 focused tests passed in test_corner_drawings, test_deck_both and test_deck, including the new ungrouped cases for missing plans, nonmeeting paths and visible bends. The source and test diff passed the reverse patch check. I used synthetic movements only.
- Verdict: accepted
