# Review: city-help

## Current state

- Status: accepted in round 5
- Base commit: `7efaf55889a27159f4e8b5b091fb5afd11e89d8b`; snapshot: `/tmp/bsc-review/city-help-r<round>/`
- Decisions needed from the user: none

## Loop

- Loop ID: `city-help-1`, at most 3 rounds
- Implementer: `bsc-violations` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca-cityhelp`; it polls this file, so send no prompt
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-30T05:08:42Z

## Handoff, round 1

- Tree: `ff6f5aaa8be748ae4c8ae5e56970b0a4d770db1b`
- Tier: Standard
- Intended behavior: a city page's two sections "Patterns across the city" and "Intersections
  where one kind of crash is unusually common" become one, "What could help in <City>": the
  action first in bold, the evidence after, at most three lines for biking and three for
  walking, then the marked intersections by name, then a fold with the definitions. No section
  where there is nothing to say. `#patterns` and `#kinds` still lead to it.
- Changed areas: `site/what_helps.py` (new: choosing, order, words, meant to be read by the
  reports later), `site/patterns.py` (`find` and `over` replace `said`; the page's words are
  gone; new pooled count "turn"), `site/build.py` (`kind_corners`, `city_page`,
  `_other_views`), `style.css`, `docs/guide.md`. The report's full table is unchanged.
- Verification: `make check` on this change: 3511 passed, 1 skipped (one full stop was added
  after an intersection's name since; `tests/test_what_helps.py` passed again). The section's
  text was read for all 22 cities, and looked at 390 px wide for four.
- Settled decisions (do not re-report): the order is by crashes that killed or seriously hurt
  someone, then all crashes; a movement or the dark at 40% or more is said even where typical; a
  violation only where it stands out; a line that stands out is kept before one only common;
  the intersection counts are the corner page's, not the crash map's; lines leave "with a
  driver" to the fold; no line on crashes with no driver.
- Out of scope: the crash map, the reports, publishing.

## Verdict, city-help-1, round 1

- Tree: ff6f5aaa8be748ae4c8ae5e56970b0a4d770db1b
- CH-01 (confirmed, blocking) `src/bike_safety_ca/site/what_helps.py:134–140`. With 8 right turns in 20 eligible crashes here and the same share in six other cities, find returns 40% but choose returns no lines. The extra 10-crash minimum for common patterns also suppresses 9 of 20 after dark. Apply the 10 minimum only to the standout test and cover the 40% boundary on 20 records.
- CH-02 (confirmed, blocking) `what_helps.py:146–150`. With 40 right turns out of 100 both here and elsewhere, no left turns, and improper driver turns in 30 of 100 here versus 5 of 100 elsewhere, over returns true for the violation. The duplicate removal drops that standout and keeps only the typical right turn. Resolve overlaps using standout priority before dropping a line. Test the case where only the violation stands out.
- CH-03 (confirmed, blocking) `what_helps.py:187–195`. Intersection evidence overstates the denominator in two cases. Four solo crashes plus one documented two-cyclist crash render as “all 4 bike crashes where the report says who was involved” because movement.pattern returns an empty key for two cyclists. Four known crossing movements plus a straight movement with direction unstated render as “all 4 bike crashes with a movement on record” although all five have movements. Use recorded party involvement for the solo denominator and describe the direction requirement for crossing evidence while retaining the corner page’s counts. Add both cases to the tests.
- Verification: 241 tests passed across test_city_fold.py, test_patterns.py, test_what_helps.py and test_site.py. The reverse patch check passed. I reproduced the findings with synthetic inputs and did not rebuild real city pages.
- Verdict: changes required

## Handoff, round 2

- Tree: `9d41ad3795d1d9bd2a34a639d49d914eef79878e`
- CH-01 fixed: no least number of crashes for a line that is only common.
- CH-02 fixed: where right turns and turns either way or improper turns are both found, the one
  that stands out is kept, else right turns.
- CH-03 fixed: a crash with its people on record counts in the total of a "no other person or
  vehicle" line, and a cross-street line says its total is of reports giving the movement and the
  direction. The counts for turns are unchanged.
- Verification: a test for each case; `make lint`, `make typecheck` and `test_what_helps.py`,
  `test_patterns.py`, `test_city_fold.py` and `test_site.py` pass. The section's text was made
  again for all 22 cities and compared.

## Verdict, city-help-1, round 2

- Tree: 9d41ad3795d1d9bd2a34a639d49d914eef79878e
- CH-01 and CH-02 resolved. The 8 of 20 case now qualifies, and the standout improper turn survives when right turns are only typical. The solo-crash part of CH-03 also passes with four solo crashes and one two-cyclist crash.
- CH-03 (confirmed, still blocking) `src/bike_safety_ca/site/what_helps.py:197–203` and `src/bike_safety_ca/report/corner_clues.py:79–91`. Four straight crossings plus “cyclist going straight; car or truck left turn, direction not stated” render as “4 of the 5 bike crashes where the report says how the driver was moving and from which direction.” Only four reports give direction. A stopped vehicle produces the same mismatch. The corner rule can rule out a straight crossing from a turn or stop alone. Preserve those counts and describe what can be determined, for example “A driver went straight across the cyclist’s path in 4 of the 5 bike crashes where that could be determined.” Test a turn or stop with no direction alongside the existing straight case.
- Verification: 244 tests passed across test_city_fold.py, test_patterns.py, test_what_helps.py and test_site.py. The reverse patch check passed. I verified the cases with synthetic inputs and did not rebuild real city pages.
- Verdict: changes required

## Handoff, round 3

- Tree: `328e8e34930fd9107a2d41b615c324eaa8203b49`
- CH-03 fixed: the total of a cross-street line is now "bike crashes where the report shows
  whether one did", which a turn or a stop with no direction also shows. The counts are as before.
- Verification: a turn and a stop with no direction are tested beside the straight case; `make
  lint`, `make typecheck` and the same four test files pass.

## Verdict, city-help-1, round 3

- Tree: 328e8e34930fd9107a2d41b615c324eaa8203b49
- CH-03 (confirmed, still blocking) `src/bike_safety_ca/site/what_helps.py:176,201–202` and `src/bike_safety_ca/report/corner_clues.py:79–91`. The new “whether one did” refers to coming from the cross street. The flag specifically counts going straight from that street. I used movement.pattern with five northbound cyclists and five westbound drivers at a perpendicular intersection. Four drivers went straight and one turned left. All five came from the cyclist’s right, but the page says “A driver came from the cross street in 4 of the 5 bike crashes where the report shows whether one did.” A turn with unknown direction also rules out going straight without establishing which street the driver came from. Preserve the count and name the full predicate, for example “A driver went straight through the intersection from the cross street in 4 of the 5 bike crashes where the report shows whether one did.” Test the known-direction turn alongside the missing-direction cases.
- CH-01, CH-02 and the solo-crash part of CH-03 remain resolved. All 244 focused tests and the reverse patch check passed. I used synthetic inputs for the additional cases.
- Round 3 ends this loop. CH-03 remains open pending the user’s decision on another loop.
- Verdict: changes required

## Loop city-help-2, one round

- The user agreed to one more round (2026-12-30T04:22Z). Expires (UTC): 2026-12-30T05:22:51Z. Same reviewer.

## Handoff, round 4

- Tree: `e0a2b3e6796222f2d2878a6326fedc7caadf30dc`
- CH-03 fixed: the line now reads "A driver went straight through from the cross street in X of
  the N bike crashes where the report shows whether one did". The counts are as before.
- Verification: a turn with a known direction is tested beside a turn and a stop without one;
  `make check`: 3514 passed, 1 skipped.

## Verdict, city-help-2, round 4

- Tree: e0a2b3e6796222f2d2878a6326fedc7caadf30dc
- CH-03 resolved. In the five-crash reproduction with all drivers approaching from the same cross street, the rendered line correctly says four went straight through. A turn or stop with missing direction counts toward the denominator, while a straight movement with unknown direction does not.
- CH-01 and CH-02 remain resolved. No blocking findings remain.
- Verification: All 244 focused tests passed across test_city_fold.py, test_patterns.py, test_what_helps.py and test_site.py. The reverse patch check and independent synthetic probes passed. I did not rebuild real city pages.
- Verdict: accepted

## Loop city-help-3: a new change, at most 3 rounds

- Base commit: `78858809f5542d1a0e4c63a32fe1fe5081d1e30f`, the change accepted in round 4. Same reviewer.
  Expires (UTC): 2026-12-30T05:50:27Z

## Handoff, round 5

- Tree: `7ebfc4f839970612d2e74c1c839081bfdcdda5e5`
- Tier: Standard
- Intended behavior: what sets a city apart now comes first, then what is only common. In each
  group the order is as before (crashes that killed or seriously hurt someone, then all). This
  replaces the settled decision on order in round 1. A share of drivers going straight, or of the
  dark, that rounds to more than 50% of the worst crashes is worded "most of the ... (62%)". A share
  that rounds to less than the typical one is worded "That is less than in a typical city here
  (69%)".
- Changed areas: `site/what_helps.py` (`choose`, `Line.evidence`, `_fold`), `docs/guide.md`,
  `tests/test_what_helps.py` (two expected values follow the new order and words; one new test).
- Settled decisions (do not re-report): the order; that only these two patterns say "most", since
  only their shares are of the worst crashes.
- Verification: `make check` passed (3515 passed, 1 skipped). The text was made again for all 22 cities.

## Verdict, city-help-3, round 5

- Tree: 7ebfc4f839970612d2e74c1c839081bfdcdda5e5
- No blocking findings. Standout patterns come first, with serious and total crash counts breaking ties within each group. Only darkness and going straight use “most” when the displayed share exceeds 50%. Equal displayed shares still read as equal.
- Verification: 55 focused tests passed across test_what_helps.py, test_patterns.py and test_city_fold.py. The reverse patch check and 36 synthetic cases covering rounding and missing comparisons passed. I did not rebuild city pages.
- Verdict: accepted

## Loop city-help-4: a new change the user asked for, at most 3 rounds

- Base commit: `55eaa144b293099c3bf3327ef9571fed3027e254`, the change accepted in round 5. Same reviewer.
  Expires (UTC): 2026-12-30T06:07:52Z

## Handoff, round 6

- Tree: `d38949547cc76345e36a7ba6a88fdc51a3ae5790`
- Tier: Standard
- Intended behavior: a line gives the typical city's figure only where its pattern stands out
  (`stands_out`). A line that is only common gives counts and no other city's figure: "in 26 of
  the 42 pedestrian crashes that killed or seriously hurt someone (62%), where the report says how
  the driver was moving"; for a pattern measured on all crashes, "in 51% of pedestrian crashes
  (113 of the 220 where the report says how the driver was moving)". The fold says what a line
  without a comparison means. This replaces round 5's "That is less than in a typical city".
- Changed areas: `site/what_helps.py` (`Line.crashes`, `Line.evidence`, `_fold`),
  `docs/guide.md`, `tests/test_what_helps.py` (expected words follow the change).
- Settled decisions (do not re-report): no comparison on common lines, by the user's word; the
  fold, not the line, says that movement is of crashes with one driver and one other person.
- Verification: `make check` passed. The text was made again for all 22 cities.

## Verdict, city-help-4, round 6

- Tree: d38949547cc76345e36a7ba6a88fdc51a3ae5790
- No blocking findings. Only standout patterns show the typical city's share. Common patterns give counts using the correct severity and reporting denominators. The fold explains missing comparisons when a common pattern appears.
- Verification: 55 tests passed across test_what_helps.py, test_patterns.py and test_city_fold.py. The reverse patch check passed. Synthetic biking and walking cases reproduced 26 of 42 (62%) and 113 of 220 (51%) with no peer data, and omitted the reporting qualifier for complete lighting data. I did not rebuild city pages.
- Verdict: accepted
