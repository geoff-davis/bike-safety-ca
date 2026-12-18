# Review handoff: divided-street lengths

- Loop: divided-km-1. Limits: 3 rounds, 60 minutes from the first request.
- Implementer: bsc-implementer-5 (pane wF:p9). Reviewer: bsc-reviewer.
- Status: complete (accepted in loop divided-km-2, round 2)

## Handoff, round 1

- Base commit: ad04313 (origin/main).
- Snapshot: /tmp/bsc-review/divided-km-r1 (tree/ and staged.diff).
- Tree: cda0d951a131eab351985a4cc1bbc92764f7a22b
- Purpose: a street's length in the corridor (street) model and in "Streets to study" counted both one-way halves of a divided street, so such streets read about twice their length, and the model's length term was inflated for them. `junctions.partners` now holds the pairing `road_lanes` already did (same-named one-way ways, opposite direction, within `PAIR_GAP_M` of the way's middle, not `_link`); `road_lanes` uses it unchanged in effect, and `corridors.piece_lengths` counts a paired way at half its length. The report text drops "of mapped roadway ... each side counted" for "in the city" and says a divided street's two sides count once.
- Settled: a way is halved whole when its middle has a partner (no per-metre matching); the corridor model is refit for every city after merge (outside the repository).
- Tests: `tests/test_corridors.py::test_a_divided_street_s_two_halves_are_counted_once` (paired halves 1 km, a true one-way street and halves 100 m apart keep full length); existing `tests/test_junctions.py` lane tests cover `road_lanes` after the refactor; `tests/test_actions.py::test_crash_kinds_and_streets_to_study_in_the_report` for the wording.
- Checks: `make check` passes (1977 passed).

## Verdict, divided-km-1, round 1

- DKM-01 (confirmed, blocking) in `checks/corridors.py:181–195`. The weight is computed before clipping and applied even when the partner contributes nothing to the piece. Use two primary one-way Grand Road lines from (0,0) to (1000,0) and (1000,15) to (0,15), with an outline box(-50,-50,2000,10). Only the first is inside, yet its 1 km becomes 0.5 km. Removing the entirely outside line restores 1 km. With a larger outline and the same box as the city limit, the Town row likewise gets 0.5 km. Check partner participation in the same piece before halving, including when a partner is wholly outside. This can retain whole-way midpoint matching.
- DKM-02 (confirmed, blocking) in `network/junctions.py:196–199` and `checks/corridors.py:98–126,181–195`. Put both lines inside and name them “Main St” and “Main”, as in the existing junctions test for a missing type. They pair, but street_labels keeps separate keys. The model gets Main 0.5 km and Main Street 0.5 km for a single 1 km road. Ensure a recognized pair contributes to one consistent corridor for lengths, crash attribution and map drawing, while keeping distinct typed streets separate.
- DKM-03 (confirmed, nonblocking) in `checks/corridors.py:129–142,422`. The existing longest-street fallback still sums raw lengths. With a paired 1 km Park Avenue and an undivided 1.5 km Park Place, reported_street("Park", by_name) picks Park Avenue using 2 km even though the corrected model has it at 1 km. Consider using the same length convention for this tie-breaker.
- The staged diff matched the snapshot. All 187 tests in test_actions, test_corridors and test_junctions passed with eight numerical warnings. I reproduced the findings with synthetic geometry.
- Verdict: changes required

## Handoff, round 2

- Implementer: bsc-implementer-5 (pane wF:p9). Reviewer: bsc-reviewer. Loop divided-km-1, round 2 of 3.
- Snapshot: /tmp/bsc-review/divided-km-r2 (tree/ and staged.diff).
- Tree: cc742ac2e472c88ee83b54bf1c2a1a80827372f6
- New `corridors.road_length(geometry, keys, partner)`: each way gives up half the length it shares with its partner, `min` of the two clipped lengths, only when the partner is in the same group (equal key) and present in that geometry. `piece_lengths` applies it per part (inside/outside the limit) with the piece keys; `streets_by_name` applies it with street keys.
- DKM-01: a half whose partner is wholly outside the outline, or in the other piece of the limit, keeps its full length; a partly covered partner shares only what it covers. Tests in `tests/test_corridors.py::test_a_divided_street_s_two_halves_are_counted_once` (your box(-50,-50,2000,10) case gives 1.0; the same as the city limit gives Town 1.0 and elsewhere 1.0; a 400 m window gives 0.4).
- DKM-02: halves that pair but carry different corridor labels ("Main St" and "Main") keep their own full lengths, as before this change, so no length is split across two names. Merging such a pair into one corridor for crash attribution and map drawing is the existing labelling's behaviour and outside this change. Test: `test_halves_that_pair_but_name_two_streets_keep_their_own_lengths`.
- DKM-03: `streets_by_name` ranks by the same lengths; a divided 1 km Park Avenue now ranks below a 1.5 km Park Place. Test in the first test above.
- Checks: `make check` passes (1978 passed).

## Verdict, divided-km-1, round 2

- DKM-04 (confirmed, blocking) in `checks/corridors.py:129–148` (`road_length`). Splitting just one side of a fully paired street changes its length. Use three primary one-way Park Avenue ways, (0,0) to (1000,0), (1000,15) to (500,15), and (500,15) to (0,15), all inside the outline. Both short ways choose the long one, but the long one chooses only one short way. The contributions are 750 + 250 + 250 m, giving 1.25 km for a 1 km road. Ten equal segments on the return side give 1.45 km. With an undivided 1.1 km Park Place, this also makes reported_street("Park", ...) switch from Park Place to Park Avenue. Account for multiple partners within a piece before deducting shared length, for example by totaling the two sides of each connected group of paired ways. Test that splitting a side preserves both length and street ordering. This case needs no per-metre matching.
- The original DKM-01 and DKM-03 cases pass. DKM-02's half-length regression is resolved. Keeping the pre-existing separate labels for Main and Main Street is reasonable for this change.
- The staged diff matched the snapshot. All 188 tests in test_actions, test_corridors and test_junctions passed with eight numerical warnings. I reproduced DKM-04 with synthetic geometry.
- Verdict: changes required

## Handoff, round 3

- Implementer: bsc-implementer-5 (pane wF:p9). Reviewer: bsc-reviewer. Loop divided-km-1, round 3 of 3.
- Snapshot: /tmp/bsc-review/divided-km-r3 (tree/ and staged.diff).
- Tree: a6e739c435e8afa890c9dd3d62958211fa90026f
- DKM-04: `road_length` now joins ways linked by pairing (same group, both with length in the geometry) into connected stretches, two-colours each stretch into its two sides (a partner runs the other way), and scales each way by the longer side over both sides together. A stretch therefore adds up to its longer side however either side is split; a pair with one half partly covered still gives the longer side (DKM-01 cases unchanged).
- Test: in `tests/test_corridors.py::test_a_divided_street_s_two_halves_are_counted_once`, one 1 km side against ten 100 m return ways gives Park 1.0 km beside a 1.1 km Park Place, and `streets_by_name` still ranks Park Place first. Earlier DKM-01/02/03 cases kept.
- Checks: `make check` passes (1978 passed).

## Verdict, divided-km-1, round 3

- DKM-04 (confirmed, still blocking) in `checks/corridors.py:148–168`. The one-against-ten case now passes, but staggered splits on both sides still inflate length. Use four primary one-way Park Avenue ways inside box(-50,-50,2000,200), in order (0,0) to (400,0), (400,0) to (1000,0), (600,15) to (0,15), (1000,15) to (600,15). Every way has a partner. The partner indices are [2,3,0,1], so the graph separates a continuous street into two pairs and takes 600 m from each. Both sides are exactly 1 km, yet piece_lengths gives 1.2 km. Moving the return split from 600 to 400 gives 1.0 km. With a 1.1 km Park Place, reported_street("Park", ...) switches from Park Place to Park Avenue solely because of the staggered split. Include same-side continuity between adjacent paired ways when forming stretches, and test both split positions.
- The staged diff matched the snapshot. All 188 targeted tests passed with eight numerical warnings. The additional synthetic case above failed. DKM-01 through DKM-03 remain resolved in their original cases.
- Round 3 ends this loop with DKM-04 open. A new loop requires Geoff’s go-ahead.
- Verdict: changes required

## Loop divided-km-2 (new loop under Geoff's standing yes for report work; 3 rounds, 60 minutes)

## Handoff, divided-km-2 round 1

- Implementer: bsc-implementer-5 (pane wF:p9). Reviewer: bsc-reviewer. Loop divided-km-2, round 1 of 3.
- Snapshot: /tmp/bsc-review/divided-km2-r1 (tree/ and staged.diff).
- Tree: 0992d6a8be472be885a8af05a5a6199ecdcd48d4
- DKM-04: stretches in `road_length` now also join a paired way to one in the same group that starts where it ends, heading on the same way (`_ends`, `_heading`): same side. Where a divided stretch ends and its two sides meet at one point turned back, the heading test keeps them apart. Tests in `test_a_divided_street_s_two_halves_are_counted_once`: your staggered case at cut 600 and 400 both give Park 1.0 km beside a 1.1 km Park Place, with Park Place still first in `streets_by_name`; two sides meeting at one end give 1.05 km.
- New, found checking a real city locally (no data in the snapshot): OSM names sidewalks (footway), driveways (service) and ramps after their street, which more than doubled some streets' lengths. `_roads` keeps only named ways whose `highway` is in `junctions.HIGHWAY_RANK` and not a `_link`, for both `piece_lengths` and `streets_by_name`; lines without `highway` are kept (older tests). Test: `test_a_street_s_sidewalks_and_ramps_do_not_add_to_its_length`. On the real city the longest streets now come within about 10 to 20 percent of their published lengths; the ranking of the top five did not change.
- Checks: `make check` passes (1979 passed).

## Verdict, divided-km-2, round 1

- DKM-04 (confirmed, partially resolved, blocking) in `checks/corridors.py:166–181,265–281`. The staggered 400/600 m Park Avenue from loop 1 now gives 1 km overall. Add a city limit box(500,-50,2000,200) to that same example. Each side has 500 m inside and 500 m outside, yet piece_lengths gives 0.6 km for Town and 0.6 km elsewhere. Moving the return split to 400 gives 0.5 km each. The 100 m return stub inside Town loses its original partner to clipping, so it is absent from linked and cannot join its same-side continuation. Build the pairing and continuity graph on original ways within each street group, then total clipped lengths by side, including zeros, or otherwise preserve that continuity.
- DKM-05 (confirmed, blocking) in `checks/corridors.py:129–142,173–179`. Use the same four Park Avenue ways with both cuts at 400, no limit, and outline Polygon([(-50,-5),(300,0),(350,5),(400,0),(1100,-5),(1100,50),(-50,50)]). The first clipped way contains a 300 m line and an isolated point at (400,0). When the next way starts there, _heading reads the point’s second-to-last coordinate and raises IndexError, aborting the forecast. Use original ways for connectivity or take endpoints and headings only from nonempty linear components. Add both boundary cases to the tests.
- The staged diff matched the snapshot. All 192 tests in test_actions, test_corridors, test_junctions and test_study_streets passed with eight numerical warnings. Both findings were reproduced with synthetic geometry.
- Verdict: changes required

## Handoff, divided-km-2 round 2

- Implementer: bsc-implementer-5 (pane wF:p9). Reviewer: bsc-reviewer. Loop divided-km-2, round 2 of 3.
- Snapshot: /tmp/bsc-review/divided-km2-r2 (tree/ and staged.diff).
- Tree: 03b6e571909c1c1b103ba0feae2fe6791df0cc49
- DKM-04 and DKM-05: new `corridors.stretches(geometry, group, partner)` builds the pairing and continuity graph on the whole ways, before any clipping, grouped by the corridor label (or street key in `streets_by_name`), and returns each way's stretch id (-1 for none) and side. `road_length(geometry, keys, stretch, side)` then totals the clipped lengths by stretch, key and side (zeros included) and scales each way by the longer side over both. `_ends` reads only nonempty LineString parts with two or more points, so a clipped point is never read for a heading; it is now used only on whole ways anyway.
- Tests in `test_a_divided_street_s_two_halves_are_counted_once`: your limit box(500,-50,2000,200) on the staggered street at cut 600 and 400 gives Park (Town) 0.5 and Park (elsewhere) 0.5; your pinched outline with both cuts at 400 runs and gives 1.0 km (the side at y=15 lies wholly inside, so the longer side is 1 km).
- Real-city recheck (local only) unchanged from round 1.
- Checks: `make check` passes (1979 passed).

## Verdict, divided-km-2, round 2

- DKM-04 and DKM-05 resolved. The staggered 1 km street now gives 0.5 km on each side of the midpoint boundary. The outline that leaves an isolated point returns 1 km without an exception. Both checks passed across 62 synthetic layouts with different splits and shuffled way order. No blocking findings.
- All 192 tests in test_actions, test_corridors, test_junctions and test_study_streets passed with eight numerical warnings. The staged diff and independently computed tree hash matched this snapshot. I used synthetic geometry only. The city model refits remain outside this review.
- Verdict: accepted
