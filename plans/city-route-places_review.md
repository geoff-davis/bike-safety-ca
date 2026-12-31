# Review: city pages list a route study's top crossings and top streets apart

Implementer: bsc-implementer-3. Reviewer: bsc-reviewer-2. Loop L1, round 1 of 3, expires 2026-12-31T03:52:01Z.
Snapshot: /tmp/bsc-review/city-route-places-r1/
Tree: d24e5168abd9f191866237d10f4d5191fc3d5414

## What it is meant to do

On a city page, each route study's "Priority places for walking" and "for biking" showed the first 5 places of the study's one mixed list. They now show up to 3 crossings and up to 3 streets, under the small headings "Crossings" and "Streets", each in the study's own order. The number in the heading is how many are listed.

## Settled

- Fewer than 3 of a kind: only those, never filled from the other kind. A kind with none has no heading.
- One shared rule, `build.top_route_places`, for how many and which.
- Crossings come first. There is no "Show more" fold now, as at most 3 of a kind are listed.
- A place whose tag names neither kind (older exports) goes last with no heading.
- "Each for the same reason" is now said per kind.
- `actions/facts.py` (`TOP_PLACES`) already takes each kind apart, one of each, and is not changed.
- The how-to text describes the route maps as they will be redrawn; the two go live together.

## Checks run

- `make check` passed (3,724 tests).
- Run on the real exports of all 14 studies: 3 to 6 places in each list; Berkeley schools and Downtown Mountain View have no walking streets and no such heading.

## Verdict, city-route-places, loop L1, round 1

- Reviewer: bsc-reviewer-2
- Tree: d24e5168abd9f191866237d10f4d5191fc3d5414
- No blocking findings. With interleaved modes and nonconsecutive tags, each mode kept the first three crossings and first three streets in export order, counted six, and grouped shared reasons separately. The tests also cover shorter lists, absent kinds and legacy tags.
- CRP-01 (confirmed, nonblocking publication note) — site/how-to.md:100–104. The Berkeley panel in site/images/how-to/route-danger.png still shows S1, S2, C1, S3, S4 beside the new instructions for three of each. Include refreshed guide pictures with the planned route-map redraw so the examples match at publication.
- Verification: all 194 tests in tests/test_site.py passed. I checked synthetic study output and the staged guide image. External exports were outside the snapshot.
- Verdict: accepted
