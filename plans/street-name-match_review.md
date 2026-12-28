# Review: street-name-match

The crash map's street choice (#577) gains better matching of a report's street name and two
rules for people the first steps left to the nearest street.

## Current state

- Status: accepted, round 2
- Next action: none; the merge waits for the user
- Base commit: `f874367`; snapshot: `/tmp/bsc-review/street-name-match-r2/`
- Open findings:
- Decisions needed from the user: none

## Loop

- Loop ID and round: `street-name-match-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-street-names`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T18:49:16Z`

## Handoff, round 1

- Tree: `6376e07aa97e830344ad695cc99cef7c5b06962e`
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. `report.street_match.same_street`: which of the streets there a report's street is. An equal
     key wins, so nothing that matched before changes. Else the one street with the same name,
     ending and compass word; else name and ending; else, only where the report writes no
     ending, the name. Two that fit at the first level any meets are no match. A different
     written ending never matches (it matched a neighbouring Lane or Court in 4 of 50 looked at
     by hand; after the change 0 of 50 looked wrong). A route number matches a street mapped
     with that number, or the route's own common name.
  2. `street_choice.settled`: after `at_corner` (report, then habit) finds nothing: **ended**, the
     habits single out a street that has no way in within 75 degrees of the word: the person
     stays on it, along its line the way nearest the word. **named**, the nearest way has no
     name, or none is within 50 degrees: the nearest named street within 75, except for people
     entering traffic, backing or parking. Both rules were frozen before a held-out test; their
     conditions are not to be tuned.
  3. An entry whose street the report does not name, and that is not the nearest, keeps how it
     was chosen in `u` (was `true`): the pop-up gives the reason for each. No other output has it.
  4. `checks.street_choice` scores the same functions as the map.
- Changed areas and affected producers and consumers: `report/street_match.py` (new),
  `report/street_choice.py`, `report/movement.py` (`party_entry`), `report/movement_map.html`
  (pop-up note, "How to read a diagram"), `checks/street_choice.py`, the methods page, the guide.
- Verification: `make check` on this change, on base `f874367`: 3,291 passed, 1 skipped. The built functions give the held-out test's own
  totals for every city. Demo page rebuilt: byte for byte the same (its tables name no agency).
  Finnish: the note's block is left out of pages with eight compass points, so no new words.
- The map in a browser (trial maps of 3 cities, opened from links to a crash): on a computer
  the pop-up shows a note for each way of choosing; at 390 px the pop-up keeps its "More below"
  scroll and the note is reached; in print the map and its lists are as before and the pop-up
  is not printed. A person kept on an ended street is a short arrow along that street's line,
  heading by their word, and can start where no street is drawn; bare compass directions were
  already drawn like that, so the drawing code is unchanged and the pop-up says it.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | ended, any movement; report first | test_a_party_stays_on_the_street_the_habits_pick_though_it_ends_there | caught | |
  | named: unnamed nearest, over 50, over 75, three movements | test_a_named_street_is_taken_before_an_unnamed_way | caught | |
  | matching levels, ties, endings, routes | tests/test_street_match.py | caught | |
  | note by reason, none when nearest anyway | test_the_pop_up_says_how_each_street_was_chosen | caught | |
  | the chooser end to end | test_the_map_keeps_a_party_on_a_street_that_ends | caught | |

- Settled decisions (do not re-report): the rules' conditions and distances (frozen, tested
  once); 68% of people moved landing right and 11% moved off, which miss an earlier test's
  marks and are stated on the methods page; habits are still learned under the old keys, because
  one spelling for each street put fewer people right; no route numbers from the map's data.
- Known limitations and out of scope: small side streets that end at a through road; whether a
  person was on an unnamed road cannot be scored.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, street-name-match-1, round 1

- Tree: 6376e07aa97e830344ad695cc99cef7c5b06962e
- SNM-01 (confirmed, blocking) — `report/street_match.py:89,111–115`. The fallback erases distinct generic endings. With the test helper, `_match("THIRD ST", "3rd Avenue")` returns 3rd Avenue, and `_match("LAKE SHORE DR", "Lakeshore Street")` returns Lakeshore Street. Neither pair had equal keys. Preserve the original mapped endings for fallback comparisons in both the chooser and validation, keeping the existing exact-key priority. Test both a matching and a conflicting ending after ordinal normalization.
- SNM-02 (confirmed, blocking) — `report/movement.py:627–629`, `checks/street_choice.py:105–112`, `report/street_choice.py:239–246`. The new named rule breaks ties by input order. With two 200 m rays from the test fixture's point, Market outward 120° and 7th outward 240°, a northbound straight party with no habits has two named ways 60° away. Bearings.leg_streets returned 7th first, so the map chose 60° on 7th. The check sorts outward bearings and chose 300° on Market. Use the same ordered legs for both, including ties in the ended rule. Add a parity test beyond the 50° snap limit.
- SNM-03 (confirmed, blocking) — `report/street_choice.py:230–238`, `report/movement.py:270–275`, `report/movement_map.html:632–637`. For heading 0°, report Elm Street, incoming legs Elm 190° and Oak 5°, habits Elm NS and Oak EW, settled returns (10°, ended, Elm). The entry gets `u=ended` and the pop-up says the report did not say which street, even though it named Elm. Preserve whether the report named the chosen street when deciding which caveat to show. Keep the ended direction and test this case alongside a missing street.
- SNM-04 (confirmed, blocking) — `report/street_match.py:105–108`. `_match("HWY 9", "RT 9", "State Route 9")` returns RT 9 despite two equally fitting keys and no exact match. For an unlabeled route, corridor("RT 9") simply returns the synthetic spelling "Rt 9". Only give priority to an actual configured common name, and let ordinary numbered spellings go through the ambiguity check.
- Verification: The reverse diff check and 113 tests in test_street_choice, test_street_match and test_report passed. I reproduced the findings with synthetic inputs. I did not rerun the real-city validation.
- Verdict: changes required

## Handoff, round 2

- Tree: `7bfa06a6f84261663751929c2a54117e4945f5e5`
- SNM-01 fixed: `Bearings.names_at` gives the names the map writes near a point, and `same_street`
  (map and check) refuses a written ending that differs from the mapped one, also one the keys
  drop; an equal key still wins. test_an_ending_the_keys_drop_still_has_to_agree.
- SNM-02 fixed: `settled` puts the legs in order of their bearing out of the intersection, the
  check's order, so a tie does not depend on its caller. test_a_tie_between_streets_does_not_depend_on_their_order.
- SNM-03 fixed: where the picked street is the one the report gives, `how` is `"report"` and there
  is no note; the ended direction is kept. The note's sentence now reads "names no street here that
  fits it", true also where the report names a street that is not there or cannot be used.
- SNM-04 fixed: only a route's own common name is taken before the ambiguity check.
  test_two_streets_with_the_routes_number_are_no_match.
- Checks: `make lint`, `make typecheck`; test_street_choice, test_street_match, test_movement_page,
  test_movement_diagram and test_corner_marks pass. On the real tables (run by the implementer):
  the held-out test's totals are reproduced for every city, unchanged by the fixes.

## Verdict, street-name-match-1, round 2

- Tree: 7bfa06a6f84261663751929c2a54117e4945f5e5
- SNM-01 through SNM-04 resolved. The fallback checks mapped endings, the map and validation break ties in the same order, a report naming the chosen street suppresses the incorrect note while retaining the ended direction, and ambiguous route spellings no longer select RT 9 by default. No new blocking findings.
- Verification: All four synthetic reproductions and the reverse diff check passed. All 808 tests in test_street_choice, test_street_match, test_movement_page, test_movement_diagram, test_corner_marks and test_report passed. I did not independently rerun the real-city validation.
- Verdict: accepted
