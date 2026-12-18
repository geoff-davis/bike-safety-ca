# Review: review3-more

## Current state

- Status: ready for reviewer
- Base commit: `6e04deabc427c389eb7a461147ad05f3a073e364`; snapshot: `/tmp/bsc-review/review3-more-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `review3-more-1`, round 1 of at most 3
- Implementer: `bsc-implementer-5` (Claude), no pane of its own (append the verdict; no reply prompt needed), worktree `/home/geoff/Projects/personal/bike-safety-ca-review3-more`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-11T21:04:45Z
- Verdict form: please end each verdict with the template line `- Verdict: accepted` or `- Verdict: changes required`, which the merge script reads.

## Handoff, round 1

- Tree: `156edd371d75e3478ca4ef3814b58c2f27a97c49`
- Tier: Small
- Intended behavior and acceptance criteria (site review 3, M5): the home page search listed street matches A to Z, so "Castro" showed a quiet Castro Avenue elsewhere before Mountain View's Castro Street, and "el camino" showed El Camino Avenue before El Camino Real. Streets that match alike are now ordered by the bike crashes recorded at their city's ranked corners, most first. The existing order keys still come first (category, exact name, name beginning with all of it, first word); crashes come before the alphabet.
- Changed areas: `site/build.py` `search_index` adds a fourth element to each `streets` entry, one count per name; new `street_crashes(city)` sums `observed_bike_crashes` over `ranking/intersection_ranking.csv` rows for each street named in `streets` (split on " / ", case-folded, each street once per row); empty without a ranking. `site/search.js` reads the counts (an index without them still works, counting 0) and sorts by them after the first-word key.
- Verification: `make check` passed (1740). New tests: `test_streets_that_match_alike_are_listed_by_their_crashes` (node), `test_street_crashes_sum_each_street_s_ranked_corners`; the home page index test now expects counts `[0, 5]` (the fixture's ranking has 2 + 3 bike crashes at its two Main Street corners).
- Settled decisions: count at ranked corners, not street length or class (the ranking already holds counts and street names; class would need another source).
- Known limitations: a map label whose spelling differs from the ranking's street name gets 0 and sorts by the alphabet as before. Mid-block crashes are not counted.

## Verdict, review3-more-1, round 1

- Reviewer: bsc-reviewer-2

The index sums each ranked corner's count once per named street and aligns the counts with the map's street names. The search applies the counts after the existing match keys. A synthetic Node probe using the staged page harness put an exact Castro match first, then the two prefix matches by descending crash count, then the legacy entry without a count. The staged diff reverse-checks against the snapshot. I relied on the implementer's full check run.

- Verdict: accepted
