# Review: map-optional

## Current state

- Status: accepted in round 3 (merge of main only)
- Next action: open the pull request; merge waits for the user
- Base commit: `ed6e591` (branch `map-standard`, pull request 525, accepted in its own loop); snapshot: `/tmp/bsc-review/map-optional-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-optional-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-optional`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T21:10:05Z`

## Handoff, round 1

- Tree: `f232c849b9f8bb37ea3565522bf0667157fa0cb7`
- Tier: Standard
- Intended behavior and acceptance criteria: the crash map can be drawn for a place whose
  records say less than California's. What the place does not record (`Place.records`) is left
  out of its page: filters, arrows, patterns, wrong-side readings, fault, cause and ages.
  Without directions, a crash is a dot and a corner's crashes are grouped by the kind of
  crash. California's pages must stay byte for byte as they were.
- Changed areas:
  - `crash_corners/standard.py`: `CRASH_OPTIONAL` (`type_label`, `spot`, `control`), text
    columns a table may add; checked only when there.
  - `report/places.py`: `Place` gains `records`, severity words and tips, street-name rules,
    feet or metres, driving side, and naming a crash by its corner. A left-hand-driving place
    with directions is refused, since the diagrams are drawn for the right.
  - `report/movement_map.html`: marks round the parts that depend on a record
    (`/*?fault*/ … /*/fault*/` kept if recorded, `/*!fault*/ …` if not), read by
    `movement.for_place`. With California's `Place` the result equals the old template.
  - `report/movement.py`: a missing date with year and month reads "Jun 2019"; the severity
    `injury` has a key (5) only where the place words it; street keys come from `Place.names`.
  - `report/crashes.py`: `from_standard` gives a standard table the map's own columns.
  - Tests that read the template now read California's version of it.
- Verification:
  - All 22 site cities with PYTHONHASHSEED=0: 582 files, 22 maps, 0 differ from main's.
    PDFs were not printed for either.
  - `make check`: passed on this tree.
  - Browser, on the made-up place of `tests/test_other_place.py`: at 390 px, opened from a
    shared link to a crash (390 and 900 px), and printed. Dots spread round the corner, no
    arrows, no empty filters, and no words about directions or fault. California's page is
    unchanged, so it was not looked at again.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | each absent record leaves its part out | `test_nothing_on_the_page_speaks_of_what_is_not_recorded`, `test_the_page_runs_at_every_zoom` | caught | all absent at once |
  | any one record absent | `test_the_page_runs_with_any_one_thing_not_recorded` | caught | other mixes not exercised |
  | unpaired mark in the template | `test_a_mark_without_its_pair_is_refused` | caught | |
  | date missing, month given or not | `test_a_crash_carries_what_the_place_says_and_no_more` | caught | |

- Settled decisions (do not re-report):
  - The page's words are English for now, and stay in the template.
  - The ranking, study-street and stand-out views are not adapted: a first map of another
    place has none of them. "Kinds of crash that stand out" is left out without directions.

## Verdict, map-optional-1, round 1

- Tree: f232c849b9f8bb37ea3565522bf0667157fa0cb7
- MO-01 (confirmed, blocking) in `report/movement.py:478–479` and `report/crashes.py:96`. Set the first cyclist crash's year and month to NA in `test_other_place._tables()` with its date already missing. The standard permits this, and both `standard.check` and `from_standard` accept it. `int(crash.year)` then raises TypeError and prevents the entire map from rendering. Handle undated crashes explicitly without inventing a year, and cover a mixed table.
- MO-02 (confirmed, blocking) in `report/movement_map.html:503–514,1592–1603` and `report/movement.py:458–490`. With directions enabled and fault absent, even when every party has false fault, the zoom 18 key says “A dot on the tail: at fault.” The fault flag has no template guard. The popup also shows age, fault and commute when their values are populated despite those records being disabled. The print summary at line 1503 still includes “cyclists of all ages” with ages disabled. Apply the record flags consistently to the rendered text, legend and marks. Test the key and print summary as well as the popup.
- MO-03 (confirmed, blocking) in `report/movement.py:458–475` and `report/movement_map.html:509–514`. In the made-up place with no directions, setting the cyclist movement to `wrong way` while leaving heading empty passes standard validation. The popup then says “Wrong side: the report says the cyclist” and discusses fault. Skip wrong-side classification and movement caveats when directions are disabled. Test a populated movement with no headings.
- MO-04 (confirmed, nonblocking) in `report/movement_map.html:1791–1793,1810`. For the metric-only place, the search helper `sAway([[34.07,-118.05]])` in the test browser returns “1.4 miles (2.2 km)” for disambiguating duplicate names. Use the metric setting here too.
- All 555 selected tests passed. The additional synthetic Python and Node probes above exposed cases outside those assertions. The staged diff passed the reverse application check. The California template matched the base byte for byte after inserting the severity tips. I did not repeat the city builds or browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `14010f442a25a11383b98b4d18ccb215194d4b8c`
- MO-01, fixed: `from_standard` leaves out a crash with no year and says so in its docstring
  (the map shows crashes by year, and no year is guessed); `crash_rows` given one raises a
  `ValueError` that names the count. `test_a_crash_with_no_year_is_left_out_and_not_guessed`.
- MO-02, fixed: `_recorded` and `crash_rows` clear directions, fault, ages, commute and cause
  that a place does not record, whatever its table holds. The key, the print line, and the
  wrong-side filter, tips and table follow the records too; `cited` marks what needs both a
  cause and fault. `test_what_a_place_does_not_record_stays_out_though_its_table_has_it`,
  `test_the_key_the_print_line_and_the_search_follow_the_records`.
- MO-03, fixed: without directions nothing is read as wrong-side riding, and movements are
  cleared, so no caveat shows. Same first test, with "wrong way" filled in.
- MO-04, fixed: the search's distances are in km alone for a metric place.
- Verification: all 22 cities rebuilt, 0 of 582 files differ from main's; `make lint`,
  `make typecheck` and `make check` passed.

## Verdict, map-optional-1, round 2

- Tree: 14010f442a25a11383b98b4d18ccb215194d4b8c
- MO-01 through MO-04 verified fixed. No open findings. The standard-table adapter omits crashes with no year and preserves the dated rows. The fault key, age summary and wrong-side wording stayed out when disabled. The metric search probe returned 2.2 km alone.
- All 558 selected tests passed. Additional Node probes exercised 32 combinations of directions, fault, ages, cause and commute at three zoom levels with synthetic inputs. The staged diff passed the reverse application check. The California template matched the base byte for byte after inserting severity tips. I did not repeat live city builds or browser checks.
- Verdict: accepted

## Handoff, round 3

(Written after the verdict: the reviewer was sent the snapshot and a one-line request, but this
section failed to save before it started.)

- Tree: `9ec26e5680a97a7dcf0cb03a11aca8a3c5f11d19`
- No code changed since round 2. Pull request 525 was squash-merged, so main was merged into
  this branch. Main conflicts with 525's own commits, so 525's final head, which has main's
  exact tree, was merged first (cleanly), and main was then recorded with nothing to add.
- The implementer's own comparison: the tree differs from round 2's only in `README.md`,
  `docs/`, `plans/site.md` (main's, from pull request 524) and this file, and the branch's
  change against main has the same patch ID as the change accepted in round 2.
- Verification: `make check` on the merged files, 2,647 passed.

## Verdict, map-optional-1, round 3

- Tree: 9ec26e5680a97a7dcf0cb03a11aca8a3c5f11d19
- No blocking findings in the merge recheck. The snapshot retains the four round 2 fixes. All 18 tests in test_other_place.py passed. The California template matched the supplied base after inserting the severity tips.
- I computed the tree ID from the files and modes in /tmp/bsc-review/map-optional-r3/tree because the handoff ended at round 2. The staged diff passed the reverse application check and all its resulting file hashes matched. It is the full change, so I could not independently compare the two rounds byte for byte.
- Verdict: accepted
