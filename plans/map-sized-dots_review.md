# Review: map-sized-dots

## Current state

- Status: accepted (loop 2, round 1)
- Next action: merge waits for the user
- Base commit: `e3e6ece` (main); snapshots deleted
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-sized-dots-2`, round 1 of at most 3 (`map-sized-dots-1` was accepted in round 2)
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634F9rVwmTfQAvkQg28K`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T18:32:28Z`

## Handoff, round 1

- Tree: `d048ae465139f6d536f9f9be55ee8e9a00da9ef4`
- Tier: Standard
- Intended behavior and acceptance criteria: among the recorded crashes, the crash map's
  neighborhood view (level 1, zoom 15 and 16) draws each intersection as one filled dot sized by
  its crashes, with the count on it for two or more. It drew a hollow circle, a count above it and
  a dot per crash. The city view (level 0) and the collision diagrams (level 2) are drawn exactly
  as before.
  - The dot has the worst injury's colour, edge, fill opacity, dimming and look beyond the city
    line of the city view, and the child ring; its radius is 1.2 times the city view's (`dotR`).
    The biggest are drawn first. Mid-block crashes keep their own dot.
  - The count is white on fatal and serious at full strength, dark otherwise (a faint fill too).
  - `drawnPx`, `drawnAt` and `markAt` use the corner below level 2, so the in-view counts, the
    pop-ups and "beyond the city boundary" go by what is drawn.
  - A crash at a corner has no mark at level 1. Its pop-up from `crash=` opens at the corner at
    the address's zoom; zooming from its diagram to level 1 keeps it open there, and back to level
    2 it moves to the diagram, also when the map changes size on the way (a phone's header).
    The city view with `crash=` still gives way to zoom 18, as before.
  - `crash=` is now in the address for any one crash's open pop-up, also one opened from a row of
    the list (`pick`), as the comment above `state` already said.
  - Rings, squares, diamonds, ticks and the still-watching ring go round the sized dot (`seat`,
    `base`, `chRingR`), and a square or diamond goes outside a still-watching ring. In the other
    views the recorded crashes are the small dots of `makeOv`, unchanged at every zoom, so the
    fixed sizes stay there (`sized`).
- Changed areas: `report/movement_map.html`, `report/words/fi.json` (two new pieces, one gone),
  `docs/guide.md` (one sentence), `tests/test_movement_page.py`. Every city's map file changes.
- Tests whose expected values changed, and why: the key's text at level 1; a pop-up at level 1 for
  a corner crash is at the corner (was the recorded point); a corner's child ring is drawn at
  level 1 too; the edge colour's source text. All follow from the new drawing.
- Verification:
  - `make check` passed on these files (2836 tests).
  - San Francisco, Los Altos and Berkeley maps rebuilt from this code and from main, opened in
    Chrome at 390 and 1200 px with rings, squares, diamonds and watched rings on: at zooms 14, 17
    and 18 the drawn marks are the same as main's in all six; at 15 and 16 looked at.
  - In Chrome at 390 and 1200 px: a shared link to a crash at a corner at zoom 15 opens its pop-up
    inside the map; it follows the crash through zooms 17, 18, 16 and 15. Print at zoom 16 reads well.
- Settled decisions (do not re-report): the design above (the user's and the coordinator's); in
  places that record only deaths, a corner of several crashes has its black dot on the edge at
  level 1, since the count is in the middle; dense downtown San Francisco overlaps at zoom 15.
- Known limitations and out of scope: publishing and redrawing the site's maps.

## Verdict, map-sized-dots-1, round 1

- Tree: d048ae465139f6d536f9f9be55ee8e9a00da9ef4
- MSD-01 (confirmed, blocking) in `report/movement_map.html:1466–1468`. Open `?crash=two#34.05,-118.05,15` with two otherwise identical `_crash` rows at CORNER (si=7), first in 2021 and second in 2022. Zoom to 18, then set the first year to 2022. The second diagram moves from offset (−2, 29) to (21, 8) when the first disappears, but its pop-up stays at the old point because the zoom has not changed. This affects the new shared-link pop-up carried from the sized dot. Reposition it when the drawn location changes, including after filtering at the same zoom. Test that the open pop-up matches drawnAt(DATA[1]) after filtering.
- MSD-02 (confirmed) in `report/movement_map.html:1692` and the corresponding Finnish text. The neighborhood key says “Each dot is an intersection” even though the new SIZED fixture draws AWAY as a separate mid-block dot at zooms 15 and 16. Distinguish the small dots away from intersections from the sized intersection dots, and update the key assertion that currently requires the incorrect claim.
- All 389 selected tests in test_movement_page, test_map_languages, test_other_place and test_map_terms passed. The staged diff passed the reverse application check. I reproduced MSD-01 with synthetic rows in the Node harness. I did not repeat browser, print or city build checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `b0cd09e0519ccc9975b24f55183da419488c8f84`
- MSD-01 fixed: a hand-placed pop-up of one crash is placed again whenever its crash is drawn more
  than 1.5 pixels from where the pop-up was put, at any zoom. Test:
  `test_a_shared_crash_s_pop_up_follows_its_diagram_when_a_filter_moves_it`.
- MSD-02 fixed: the key says "Dots are intersections, sized by their crashes, with the count on
  each. Dots with no number are single crashes; the smallest are away from an intersection."; the
  Finnish too, and the test.
- Verification: `make lint`, `make typecheck`, and `test_movement_page.py`, `test_map_languages.py`,
  `test_map_terms.py`, `test_other_place.py` pass.

## Verdict, map-sized-dots-1, round 2

- Tree: b0cd09e0519ccc9975b24f55183da419488c8f84
- MSD-01 verified fixed. In the two-crash reproduction the pop-up followed the second diagram when I applied and removed the year filter at zoom 18. It returned to the corner at zoom 16 and the address retained crash=two throughout.
- MSD-02 verified fixed. The rendered English and Finnish neighborhood keys both explain that the smallest dots represent crashes away from intersections.
- All 390 selected tests in test_movement_page, test_map_languages, test_other_place and test_map_terms passed. The staged diff passed the reverse application check. I used synthetic Node probes and did not repeat browser, print or city build checks.
- No open findings.
- Verdict: accepted

## Handoff, loop map-sized-dots-2, round 1

- Tree: `33f1cc6116ac862bc0321ee6190a2b90245696b0`
- Expires (UTC): `2026-12-25T19:50:24Z`; round 1 of at most 3; same implementer and reviewer.
- The user asked for the smallest dots shown to them in a comparison. In the neighborhood view at
  zoom 15 or less a dot's radius is `3+2*sqrt(n)`, with the count only where that is 8 px or more
  (7 crashes); above 15 it is unchanged: `1.2*(4+3*sqrt(n))`, a count on 2 or more. The city view and
  the collision diagrams are unchanged.
- Rings, squares, diamonds and still-watching rings take the dot's radius (`dotR`) at each zoom.
- The key at zoom 15 has its own words (a one-crash corner is now 5 px and a mid-block dot 4.5, so
  size cannot tell them apart), and is redrawn between 15 and 16. "Click a dot" is not printed.
- Settled: where one death is marked by a black dot (pages that colour by deaths only), it is in the
  middle of a dot with no count and on the edge of one with a count, as its comment says.
- Base commit: `32ba6e9`, so `staged.diff` is just this change.
- Verification: `make check` passed on these files. Seen in a browser, on three cities' maps at
  390 and 1200 px with rings, squares and diamonds on: zooms 14, 16, 17 and 18 draw exactly what the
  pull request drew before, only 15 differs; 15.25 and 15.5 draw as 16, 14.25 as 15; a printout at
  zoom 15 has the smaller dots and a key with no "click"; a shared crash link at phone width keeps
  its pop-up through zooms 15, 17, 15, 16, 15.

## Verdict, map-sized-dots-2, round 1

- Tree: 33f1cc6116ac862bc0321ee6190a2b90245696b0
- No blocking findings. In a synthetic seven-crash corner, filtering out one crash hid the count at zoom 15. Zooming to 15.25 showed six, and returning to 15 and clearing the filter restored seven. The English and Finnish keys switched correctly in both directions. The print styles hide the click instruction.
- All 392 selected tests in test_movement_page, test_map_languages, test_other_place and test_map_terms passed. The staged diff passed the reverse application check. I used the Node harness and did not repeat browser, print or city build checks.
- Verdict: accepted
