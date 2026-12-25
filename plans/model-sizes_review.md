# Review: model-sizes

## Current state

- Status: complete, accepted in round 3
- Next action: merge waits for the user
- Base commit: `3026fab` (main with pull request 533 merged)
- Open findings: none
- Decisions needed from the user: none for the review; merging waits for their word

## Loop

- Loop ID and round: `model-sizes-1`, round 3 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p9`
- Reviewer (every round): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-25T20:57:33Z`

## Handoff, round 1

- Tree: `a16a3a3f8721207bc3fccd2a15a557bb4b253894`
- Tier: Standard
- Intended behavior and acceptance criteria, in the Risky and Stand-out views of the crash map:
  - `modelK`, the share k of full size: `min(1, sqrt(T*(pixels per km)^2/M))`, M the full-size circles'
    area in 1 km squares, the square holding the circle at the 75th percentile (each circle counts
    once). Risky: every modelled circle, T 0.25, never under 0.35. Stand-out: T 0.14, never under
    0.40, and 1 at every zoom when the city has 20 or fewer.
  - Radius k times today's. Risky: a listed corner's never under 5 px, another's never under 1.1.
    The grey context dots of Stand-out: `max(1, 3k)`.
  - Order: listed corners over the others, number 1 on top; the numbers' placement reads the same
    order. It holds after a phone's Top 10 / All choice lays the circles again under an open pop-up.
  - While k is under 0.8, unlisted Risky circles have a 0.4 px edge and opacity 0.7 (else 1.2 and
    0.85) and Stand-out circles a 1 px edge (else 1.8).
  - Numbers on the map: the first 10 while k is under 0.5, 20 while under 0.85, else all (Stand-out
    stops at 50, as before). A corner whose pop-up is open has its number whatever its place.
  - Rings, squares, diamonds and ticks follow the drawn radius. The key's samples are drawn at the
    zoom's size, and it says when only the first 10 or 20 are numbered.
  - Paper and a report's pictures keep full size, opacity and numbers; the new order applies there too.
- Unchanged: the recorded-crashes view, the side lists, the pop-ups' words.
- Changed areas: `movement_map.html`, `fi.json`, the guide, tests.
- Expected values changed in seven older tests: the drawing order (number 1 is now on top, as asked) and
  20 numbers in place of 50 at a zoom where the circles are small.
- Verification, run by the implementer. `make check` passed (2,851 tests). In Chrome, San Francisco, Berkeley, Los
  Altos and Oakland at zooms 12 to 16, both views, at 390 and 1200 px, no page errors. k at zooms 12 to
  15: San Francisco Risky .35 .51 1 1, Stand-out .40 .40 .72 1; Berkeley .35 .44 .89 1 and .40 .40 .69 1;
  Los Altos .39 .78 1 1 and 1 throughout; Oakland .35 .62 1 1 and .40 .65 1 1. The recorded-crashes view
  is drawn as at the base commit, apart from the order of equal circles, which varies from one run to the
  next. A list row opens its pop-up by click and by keyboard, "See this
  intersection's crashes" works, Top 10 / All works on a page built with the calm setting, and prints
  have full-size circles.
- Settled decisions (do not re-report): the shares, floors, limits and order are given; where the 1 km
  squares start is arbitrary and moves k by up to about a fifth.
- Known limitations and out of scope: redrawing the maps, publishing.

## Verdict, model-sizes-1, round 1

- Reviewer: bsc-reviewer-2
- Reviewed the supplied snapshot for handoff tree a16a3a3f8721207bc3fccd2a15a557bb4b253894. The full snapshot including the handoff that quotes that ID hashes to 46c2b729c1a22f9f63a53a696b124b1044577809. The staged diff reversed cleanly.
- MS-01 (confirmed, blocking), movement_map.html:928,1221–1222. The limit is applied before the open-corner exception. With the tests' `_model(side=30, listed=60, unusual=60)` and calm enabled, at 390 px open ?view=risk&corner=34.05000,-118.03800#34.05,-118.05,12. Corner 25 has an open popup and a drawn circle but only 1–10 have numbers. The same happens in unusual. At 1200 px Stand-out #55 at 34.05050,-118.03800 is also missing its number while open. Apply the exception to the full list after calculating the normal Top 10, zoom and 50 limits. Include selection in the redraw key whenever a cap can hide a number. Test closing restores the cap.
- MS-02 (confirmed, blocking), movement_map.html:604,1985. On a fresh shared link in phone Top 10, reach appends the selected circle above #1. In the same fixture with gap=.0001, corner=34.05000,-118.04890 (number 12) and the same hash, both views initially draw 10 through 1 then 12. Only another draw restores 12 then 10 through 1. Restore order immediately when revealing a hidden circle. Check the initial shared-link ordering before any explicit draw in the test.
- MS-03 (confirmed, blocking regression), movement_map.html:832,888–892,1222. With two ranked circles at (34.050001, -118.05) and (34.050002, -118.05), both estimate 8, movement.page accepts the six-decimal coordinates used by ranking.markers. The five-decimal rankAt key maps both to #2. The new estimated set suppresses #1's fallback and switching to Risky throws TypeError at circleOf.get(k.c).getRadius(). Preserve a marker per rank even when address keys collide, including access from the list. Test both ranks and the view switch.
- All 388 movement_page and other_place tests passed. I ran the additional cases with synthetic pages in the Node harness and did not repeat the real-city browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `4f09963d38e4d3d97f3e61b7d3568b3b77410519`
- MS-01, fixed: `named` takes the list and the usual limit (10 on a phone's Top 10, 50 for Stand-out, and the
  zoom's own), and adds the open corner afterwards. The open corner is in `renumber`'s key wherever a limit
  can hide a number. Closing the pop-up restores the limit.
- MS-02, fixed: `reach` puts a circle it reveals under the listed ones before it at once, and numbers it if
  its pop-up is already open.
- MS-03, fixed: each listed corner takes the estimate at its exact point, or else one left over at its
  five-decimal place, or else an outline (`ranks`). `rkAll` and `unAll` hold every circle, so sizing and
  Top 10 / All reach both circles at a shared place. A shared place stands for the first in the list.
- New tests: `test_two_listed_corners_at_one_place_each_have_a_circle`,
  `test_the_open_corner_past_the_fiftieth_has_its_number_too` and
  `test_a_link_to_a_corner_past_the_first_ten_shows_it_in_its_place` (both views, checked before any later draw).
- Verification: `make lint`, `make typecheck`, `tests/test_movement_page.py` and `tests/test_other_place.py` pass.

## Verdict, model-sizes-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 4f09963d38e4d3d97f3e61b7d3568b3b77410519
- MS-01 through MS-03 passed their original reproductions. Shared links to 12 and 25 open below the first ten with a number immediately, closing restores the cap, Stand-out 55 gets its number while open, and colliding coordinates no longer crash Risky.
- MS-04 (confirmed, blocking), movement_map.html:600–603,937,1230–1231. The new per-circle arrays still use the five-decimal address for Top 10 membership and popup identity. In both views I used calm=true, 390 px, zoom 12, 30 corners at (34.05 + rank * .0003, -118.05), replacing #25's latitude with 34.050301 so it shares #1's address. Top 10 draws #25 too. Opening #1 adds #25's number as well. On draw(), trim keeps both as open, so it appends #10 through #2 above #1. The resulting order is 25, 1, 10, 9, …, 2. Use marker or rank identity for the top set, the single kept marker, the number exception and its redraw key. For an address alone resolve to the first matching marker. Test opening #1 and #25 separately and redrawing with the popup open in both views.
- The staged diff reversed cleanly. All 392 movement_page and other_place tests passed. I used synthetic pages in the Node harness and did not repeat the real-city browser checks.
- Verdict: changes required

## Handoff, round 3

- Tree: `1414c30dcd74e3c3b94bdc174619f6a792ca3755`
- MS-04, fixed: each circle carries its number in its view's list (`rank`). The first ten, the one circle kept
  under an open pop-up, the number exception and `renumber`'s key go by the circle or its number.
  `openCircle` is the mark the pop-up is bound to; for a pop-up opened from an address alone it is the first
  listed at that place.
- New test: `test_of_two_corners_at_one_place_only_the_one_opened_is_added_to_the_first_ten`, both views,
  opening number 1 and number 25 separately, before and after a draw and after closing.
- Verification: `make lint`, `make typecheck`, `tests/test_movement_page.py` and `tests/test_other_place.py`
  pass (394 tests).

## Verdict, model-sizes-1, round 3

- Reviewer: bsc-reviewer-2
- Tree: 1414c30dcd74e3c3b94bdc174619f6a792ca3755
- MS-04 resolved. I repeated the 390 px, zoom 12 case with ranks 1 and 25 sharing a five-decimal address and both carrying estimates. In Risky and Stand-out, opening 1 kept only the first ten. Opening 25 added its circle below those ten and its number. Redrawing kept 1 on top, closing restored the cap, and a shared link to the common address selected 1.
- MS-01 through MS-03 remain resolved. No open findings. All staged blob IDs matched, the diff reversed cleanly and all 394 tests in test_movement_page and test_other_place passed. I used synthetic pages in the Node harness and did not repeat the real-city browser checks. Merging still awaits the user's word.
- Verdict: accepted
