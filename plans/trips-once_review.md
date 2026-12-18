# Review: trips-once

## Current state

- Status: complete
- Next action: none; accepted in round 2
- Base commit: `ebdc582554c3fae0cbef514b7213c67e5a3ca7a7`; snapshot: `/tmp/bsc-review/trips-once-r1/`
- Open findings: none (TO-01, TO-02 fixed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `trips-once-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-trips-once`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T23:12Z`

## Handoff, round 1

- Tree: `e09b344052cabba9a9611114d2ade4a0e302ead6`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - Geoff's report: a place to watch said "An estimated 236 walking and
    cycling trips in all ..." and then "High estimated school travel. An
    estimated 232 walking and cycling trips to school a school day". It read
    as one figure said twice with two numbers. On a place's card the school
    count was said a third time ("On routes to X. An estimated N walking and
    M cycling trips to school ...", where N + M is the same count).
  - Now each place says its modeled trips once (`city_report._trips_once`):
    - Destinations include schools and others: "<badge> An estimated T
      walking and cycling trips in all pass through each day on modeled
      routes to downtown and schools, S of them to school (W walking and B
      cycling), on routes to <schools> (modeled, not counted)."
    - Schools are the only destinations studied: the school figure alone,
      without the total, which is the same trips by another count ("92 in
      all, 90 to school"): "<badge> An estimated S trips to school pass
      through each school day, W walking and B cycling, on routes to
      <schools> (modeled, not counted)."
    - Places to watch get the same sentence without the school names, to
      stay short.
  - The page never prints a number the facts do not hold. S is
    `school_trips` (held when the badge applies) or a single mode's own
    count. Two modes with no held total are never added up.
  - Falls back to the old separate sentences when the two counts cannot be
    put together: a corridor whose `trips_corner` differs from its
    `school_corner`; a school count above the total; no school destination;
    or no school counts.
- Changed areas: `src/bike_safety_ca/site/city_report.py`: new
  `_trips_once` and `_school_badge` (split out of `_by_children`, same
  markup); `_routes` (cards) and `_watch` (places to watch) use
  `_trips_once` first. The residents' version reuses `_routes`, so it
  changes too.
- Pattern inventory: the only places these counts are written are `_routes`
  (cards, in the staff and residents' reports) and `_watch` (places to
  watch, in the full report and the briefing's watch part). The opening
  paragraph's "50 or more" rule and the limits' definition of the badge are
  unchanged.
- Verification:
  - `make check` | staged tree | 1882 passed, coverage 93.61% | slow tests deselected | bsc-implementer
  - New `tests/test_actions.py::test_a_places_trips_and_school_trips_are_said_once`
    (made-up figures): merged sentence on a card (with schools) and a place
    to watch (without); each count appears once; the school-only form; a
    single mode below the badge; two modes without a total (old sentences);
    a school count above the total (old sentences).
  - Real-data trimmed build (3 cities, outside the repo): every briefing
    still prints on 2 pages; I read the new sentences in each city's full
    report.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | no trips or no school kind → None | existing report tests (no kinds) | caught | old wording kept |
  | kinds == ["school"] with modes | new test | caught | total dropped |
  | trips_corner != school_corner | not exercised by the new test | not exercised | falls back; corridor fixtures lack school counts |
  | school_trips and 2 modes | new test | caught | |
  | one mode, no school_trips | new test | caught | |
  | two modes, no school_trips | new test | caught | falls back |
  | school > trips | new test | caught | falls back |

- Settled decisions (do not re-report):
  - The total keeps the facts' unit "each day"; the school part is "of them
    to school" without a second unit (Geoff chose merging; facts define the
    total as a day's trips).
  - Places to watch leave out the school names.
- Known limitations and out of scope: the places to watch are ordered by
  trips in all, and for school-only places that total is no longer shown
  (the school count is). Narratives written by the model are unchanged.

## Review, round 1

## Verdict, trips-once-1, round 1

- TO-01 (confirmed, blocking) in `src/bike_safety_ca/site/city_report.py:478–495`. The school-only branch returns before checking whether the two counts refer to the same corner. I used `busiest_trips` and `_school_facts` with three corners. A has 60 walking trips to Elm and 4 to Tiny, B has 62 to Oak, and C has 8 to Fir. Tiny falls below the five-trip cutoff, so the overall count is 64 at A and the school count is 62 at B. The card shows only 62 at B, losing A entirely. Check the corner mismatch before the school-only return and test that both counts and corners survive. Apply the stated above-total fallback before that return too.
- TO-02 (confirmed, blocking) in `src/bike_safety_ca/site/city_report.py:476–477,489–491,509–511`. The new sentence attributes every school on a corridor to the one counted corner. `actions/facts.py:1010` collects schools across all member corners. With 70 walking trips to Elm at A, 62 to Oak at B and 8 to Fir at C, both counts select A. The card says the 70 trips through A are “on routes to Elm, Fir and Oak” even though only Elm passes through A. Keep the school list separate and explicitly corridor-wide when only that list is available. Test disjoint schools with both counts at the same corner.
- All 15 targeted tests passed. Both failures were reproduced separately using synthetic RouteUse inputs.
- Verdict: changes required

## Handoff, round 2

- Tree: `a4c2e582aefa68389e036eb1c86c65ba821eda50`; snapshot: `/tmp/bsc-review/trips-once-r2/`
- TO-01 (fixed): `_trips_once` now checks, before either form (school-only
  or merged), that `trips_corner == school_corner` and that no school count
  (each mode's, and `school_trips`) is above the total; otherwise it returns
  None and the old separate sentences, each with its corner, are written.
  The later duplicate checks are removed.
- TO-02 (fixed): a corridor's `schools` are never put in the merged
  sentence. `_routes` follows it with a separate corridor-wide sentence,
  "Its corners are on routes to <schools>." Single corners (and places to
  watch, which never name schools) are unchanged.
- Tests added to `test_a_places_trips_and_school_trips_are_said_once`: a
  school-only corridor counted at two corners keeps both counts with their
  corners (TO-01); a corridor counted at one corner, with two schools, gets
  the merged sentence without schools and the corridor-wide schools sentence
  (TO-02).
- Checks: `make lint`, `make typecheck`, `tests/test_actions.py` and
  `tests/test_site.py` (249 passed). `make check` runs again before commit.

## Review, round 2

## Verdict, trips-once-1, round 2

- TO-01 and TO-02 resolved. The original synthetic corridor cases now preserve 64 total trips at A and 62 school trips at B when the corners differ, and state the 70 trips at A once with a separate corridor-wide school list when the corners match. A school count above the total also triggers the fallback. All 15 targeted tests passed. No new findings.
- Verdict: accepted
