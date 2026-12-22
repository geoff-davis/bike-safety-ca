# Review: standout-summary

## Current state

- Status: complete (accepted in round 2)
- Next action: none for the reviewer
- Base commit: `482b933`; snapshot: `/tmp/bsc-review/standout-summary-r1/`
- Open findings: none
- Decisions needed from the user: his word to merge

## Loop

- Loop ID and round: `standout-summary-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HkthVFQbiXhcn8646`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T01:51Z`

## Handoff, round 1

- Tree: `14af1f401b5dc16288fb5fb5da60e36eef9f1602`
- Tier: Standard
- Intended behavior (finding 5 of the 2026-12-21 site review): the sentence above a city
  page's stand-out table set the listed corners' crashes in total against the usual count.
  The corners were picked for high counts and many rest on two crashes, so that total looks
  far too high. The sentence now gives the held-out test's pooled figure, then how many of
  the listed corners rest on more than two crashes and how many on only two. The count
  card near the top of the page leaves out the corners on two crashes and says them apart.
  Which corners are listed, and in what order, does not change.
- The figure: 3.1 (2.5 to 3.8) came from the spread power of 1. `checks/unusual_final.py`
  calls `rank_intersections`, whose default is now 1.4, so it was run again on the same
  cities and inputs: 2.64 (2.17 to 3.16), 226 corners, 109 crashes against 41.3. With the
  old spread the rerun gives 3.10 (2.48 to 3.76) and the published 200 / 84 / 27 exactly.
  `UNUSUAL_TESTED` (page caveat, printed list), the methods page and section 5.6 say so.
- Changed areas: `site/build.py` (`listed_finding`, `_unusual`'s caveat, the card),
  `report/ranking.py` (constants), `actions/facts.py` (`listed_record` removed: only the old
  sentence used it), the two documents, `tests/test_city_fold.py`.
- Verification (bsc-implementer, this tree): `make lint`, `make typecheck`, `make test`: 2342
  passed. Site build without reports: exit 0, 314 pages, every city's sentence and card
  read, Los Altos looked at in a browser at 1000 and 500 px.
- Expected values changed in tests: the sentence and the card, because their wording and
  what the card counts are the change.
- Settled: the test's cities include eight of the site's 22, so the sentence says
  "37 California cities", not "other cities".
- Out of scope: the unpublished city report keeps its own total over the places it covers;
  the side-by-side page's counts.

## Verdict, standout-summary-1, round 1

- Tree: 14af1f401b5dc16288fb5fb5da60e36eef9f1602
- SS-01 (confirmed, blocking) — `report/ranking.py:100–105` and `site/methods/risky-intersections.md:121–131`. The city and printed summaries present the new 2.6 figure as coming from 37 cities held back while building the model. That description applies to the original test. As the new technical note and section 12.2 explain, eight of the 37 cities contributed to the choice of spread power 1.4, which changes the selected intersections. Describe this as a rerun on later years in 37 California cities, and qualify the methods page's independence claim with the overlap. Also label the four-city A3 result near the end of that section as the first run's result, since six qualified on the rerun.
- SS-02 (confirmed, blocking) — `site/build.py:1713–1714,2344–2348`. With `_town(tmp_path, CORNERS[1:2])` from test_city_fold, the only listed intersection has five crashes. The finding ends immediately after the pooled result and omits the requested local breakdown. The card reads “1 intersections”. The same plural appears with one stronger and one two-crash corner. Say that the one listed intersection has more than two crashes and use the singular card label whenever the displayed count is one. Replace the singleton test's period-only assertion with the actual local sentence and check the mixed card.
- The reverse patch check passed. All 385 focused tests passed across two runs, including the briefing test rerun outside the sandbox after Chrome stopped. I checked the pooled ratios against the supplied totals and inspected the scoring code. I did not rerun the real-data analysis or city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `2d93d0decebcdb5868d790ca4e4c42111768dddd`; snapshot: `/tmp/bsc-review/standout-summary-r2/`
- SS-01, fixed: `UNUSUAL_RESULT` now says "a test on the later years of 37 California cities",
  with no claim that they were held back. The methods page says the second run is less
  independent and why, labels the four-city result as the first run's, and adds that six
  cities qualified, all above, in the second.
- SS-02, fixed: a lone corner on enough crashes gets its sentence, and the card is singular
  when its figure is 1. Tested with a lone strong corner and with one strong and one
  two-crash corner.
- Verification (bsc-implementer, this tree): `make check`: 2342 passed.

## Verdict, standout-summary-1, round 2

- Tree: 2d93d0decebcdb5868d790ca4e4c42111768dddd
- SS-01 resolved. The shared summary describes the later-year test without claiming independence. The methods page explains the eight-city overlap and distinguishes the four qualifying cities in the first run from six in the rerun.
- SS-02 resolved. I rendered synthetic pages for one stronger intersection, one two-crash intersection, a mix of those two, and seven intersections. The local finding and card agree in each case, including singular wording when the card counts one.
- No new blocking findings. The reverse patch check and all 231 focused tests in test_city_fold, test_site, test_ranking and test_unusual_final passed. I did not repeat the real-data analysis or city builds.
- Verdict: accepted
