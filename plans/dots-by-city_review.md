# Review: dots-by-city

## Current state

- Status: accepted in round 2
- Next action: merge waits for the user
- Base commit: `4409582`; snapshots deleted
- Open findings: none
- Decisions needed from the user: none for the review; merging waits for their word

## Loop

- Loop ID and round: `dots-by-city-1`, round 2 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`
- Reviewer (every round): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T20:19:18Z`

## Handoff, round 1

- Tree: `56bf5d30da952e7a185496e60e0000c8c1fe55d3`
- Tier: Standard
- Intended behavior and acceptance criteria. In the recorded-crashes view, at the city view and the
  neighborhood view, dots are drawn at a share k of full size (`4+3*sqrt(n)` for an intersection of
  n crashes; 4.5, or 5.5 for a child's, for a crash away from one, never under 1.5 px):
  - `CROWD`, one number for the map from every crash on it: the full-size dots' area in 1 km squares,
    the square holding the crash at the 75th percentile in order of area. No filter, move or window
    changes it.
  - `dotK`: `min(1, sqrt(T*(pixels per km)^2/CROWD))`, T 0.35 up to zoom 14.5 and 0.17 above, at one
    latitude; never under 0.30, 0.39, 0.53, 0.71 (zooms to 12.5, 13.5, 14.5, 15.5) or 0.97.
  - Neighborhood view: a count on a dot of 2 or more crashes that is 8 px or more; none at the city view.
  - Below zoom 14 the outline is 0.6 px and the child ring 1 px, 1 px outside the dot.
  - Rings, squares and diamonds go round the drawn dot; still-watching rings keep 9 px at the city view.
  - The key's samples are drawn at the zoom's size and its words are true at each zoom (`COUNTS`).
  - A touch that hits no mark opens the nearest dot within 8 px; no dot takes another's touch.
- Unchanged: the diagrams, the model views and the crashes drawn under them, the lists.
- Changed areas: `movement_map.html`, `fi.json`, the guide, tests.
- Verification, run by the implementer. `make check` passed (2,843 tests). In Chrome, San Francisco,
  Berkeley, Los Altos and Fairfield at zooms 12 to 16, at 390 and 1200 px: k is .30 .39 .56 .78 1 for
  San Francisco and .52 1 1 1 1 for Los Altos. Two cities' diagrams and model views, with the crashes
  shown, are drawn exactly as before. A printed city view reads well; a shared crash link's pop-up
  follows through zooms 15, 13, 16, 18, 15; touches 0 and 7 px from a 2.7 px dot open it, 13 px nothing.
- Settled decisions (do not re-report): the sizes, shares and floors are the user's choice from a
  comparison; k may step at a floor's zoom limit; a death's black dot shrinks with a small dot.
- Known limitations and out of scope: redrawing the maps, publishing, the model views' own sizes.

## Verdict, dots-by-city-1, round 1

- Tree: 56bf5d30da952e7a185496e60e0000c8c1fe55d3
- DBC-01 (confirmed, blocking the key accuracy criterion) in `report/movement_map.html:1711` and `report/words/fi.json`. The city key says the smallest dots are away from intersections. In the new dense fixture `_grid(20,9,.0005)`, replace the crashes at site 0 with one crash and add one mid-block crash of the same severity, both without children. At zoom 12, k = 0.30 gives radii 2.1 and 1.5. I ran both through the vendored Leaflet SVG renderer’s _updateCircle. It rounds both to 2 px and emits identical paths with the same 0.6 px outline and fill. The smallest visible dot can therefore be an intersection. Keep the chosen sizes and change both city keys to explain that small dots may also be individual crashes away from intersections. Test the wording at the low floor.
- All 396 selected tests in test_movement_page, test_map_languages, test_other_place and test_map_terms passed. The staged diff passed the reverse application check. The additional probe used synthetic data in Node. I did not repeat browser, print or city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `7adcf5eaed3bee02d1a13095ceb9b4c5dffe5725`
- DBC-01 fixed: both city keys, and the Finnish, now say "A small dot may also be one crash away from
  an intersection." The new test uses the reviewer's case. The neighborhood keys keep "the smallest":
  their least shares draw the two kinds at different whole pixels (4 and 2 at 0.53, 5 and 3 at 0.71).
- Changed since round 1: that wording and its test only.
- Verification: `make lint`, `make typecheck` and the four test files named in the verdict.

## Verdict, dots-by-city-1, round 2

- Tree: 7adcf5eaed3bee02d1a13095ceb9b4c5dffe5725
- DBC-01 verified fixed. At zoom 12 and a 0.30 size share, the vendored Leaflet SVG renderer still draws the one-crash intersection and the mid-block crash with identical 2 px radii. The English and Finnish city keys now explain that a small dot can also represent a crash away from an intersection.
- All 397 selected tests in test_movement_page, test_map_languages, test_other_place and test_map_terms passed. The staged diff passed the reverse application check. I used synthetic Node probes and did not repeat browser, print or city builds.
- No open findings. The merge remains on hold for the user's word.
- Verdict: accepted
