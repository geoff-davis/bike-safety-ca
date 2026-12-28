# Review: street-direction

The crash map puts each person on the street their report names, else the one the reporting
agency usually describes with that compass word, else the nearest (as before).

## Current state

- Status: accepted, round 2
- Next action: review round 2
- Base commit: `cdec9f1`; snapshot: `/tmp/bsc-review/street-direction-r2/`
- Open findings:
- Decisions needed from the user: none

## Loop

- Loop ID and round: `street-direction-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-street-direction`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T16:27:52Z`

## Handoff, round 1

- Tree: `0c664c050fd9c2b211cd2e3c5d0807aae4d4b706`
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. In a report from California each party has a compass word (N/S/E/W) and sometimes a street.
     `report.street_choice.Chooser` settles their direction of travel in this order: the street the
     report gives them, if it is one of those there; the street whose habit, learned from the same
     agency's reports with this crash's own votes left out, has their word; else nothing, and
     `movement.snap` (the nearest street) stands as before. Away from an intersection: the party's
     own street, else the crash's.
  2. Two people's relation ("from the cyclist's left", "same direction") and the suggested
     wrong-side reading follow the settled streets (`_angle(..., placed=True)`): within 30 degrees
     of one line is along it, otherwise a crossing.
  3. A party moved by the habit off the nearest street has `u`, and the crash's pop-up says the
     street was worked out and may be wrong. The key's explanation says how streets are chosen.
  4. No change at all where the rule does not apply: tables without the party's street, places with
     eight compass points, the walking map (no directions), places other than California.
  5. The rankings are not touched.
  6. The merge step carries the officer's street for each party (`crashes.merge`, optional `street`
     column in `crash_corners.standard`); the `streets` step adds it to tables merged earlier.
  7. `checks.street_choice` is the test of the rule, by city.
- Changed areas and consumers: `b` is read by `diagram.fit`, the page's drawing and its grouping of
  alike crashes; `pk` and `ws` by the repeated patterns, filters, `kinds.for_map`, the stand-out
  corners' shared kinds, corner pages and city reports. All read the map's rows, so they follow.
  `pd` and `wc` read the words and the coding alone, so they do not change.
- Verification: `make check` | this tree | 3,239 passed, 1 skipped | bsc-implementer. The demo page
  rebuilt is byte for byte the one committed. Trial maps (scratch copies): Oakland's crash map from
  tables without the column, and its walking map with it, are byte for byte those of `cdec9f1`; five
  cities' ranking files are unchanged and their maps differ only in `p`, `pk`, `ws`, `fit` and what
  is summed from those.
- Seen in Chrome on trial maps, before and after: Oakland, San Francisco and Palo Alto intersections
  at 1400 px; a shared link to a crash at 1400 and 390 px (pop-up with the note, no sideways
  scrolling, no script errors); print.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | order: report, habit, nearest | `test_the_street_at_an_intersection...`, `test_the_street_in_the_report_is_used_without_a_note` | caught | |
  | habit read per agency, none borrowed | `test_the_map_puts_each_party_on_the_street_their_agency_means` | caught | |
  | same line within 30 degrees | `test_the_angle_between_two_parties_is_read_from_their_streets` | caught | |
  | mid-block uses the crash's street | `test_away_from_intersections_the_map_uses_the_crashes_street` | caught | |
  | no chooser: eight points, walking map | `test_only_a_page_with_the_rule_says_a_street_was_worked_out` | caught | |
  | tables without the column | `test_the_chooser_is_made_from_tables_that_have_the_partys_street` | caught | |

- Settled decisions (do not re-report): 800 m, a lean of 1.2 and 75 degrees were fixed before the
  test and are not tuned. The test missed three of its marks (Cupertino; Oakland reports that name a
  street; Oakland police reports, checked only away from intersections); the user has seen that and
  chose to build it for every city with a note, which `site/methods/crashes.md` carries. Real tables
  gain the column only when the user asks for a redraw.
- Known limitations and out of scope: a habit can rest on few, far reports; two people with crossing
  words can be put on one street; reports whose word and street disagree are not repaired.

## Review, round 1

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, street-direction-1, round 1

- Tree: 0c664c050fd9c2b211cd2e3c5d0807aae4d4b706
- SD-01 (confirmed, blocking) — `report/street_choice.py:61–99`. Votes include reports flagged by `duplicate_of`. With two independent northbound Market votes and a same-agency copy of the held-out Market crash, excluding the original ID still gives NS. Removing the copy gives no decision. This lets a crash supply its own evidence on the map and in validation, including when two TIMS IDs link to the same CCRS report. Exclude flagged duplicates before building any of the three vote sources and test the threshold case.
- SD-02 (confirmed, blocking) — `checks/street_choice.py:115` versus `report/street_choice.py:265`. The check centers its 800 m search on the intersection, the map on the crash. In the synthetic diagonal fixture, put the crash 12 m east of the junction, three NS Market votes 796 m west of the junction and three EW votes 3 km east. With the party street hidden the check awards Market, but the map finds no habit and keeps 7th. Use the same center in both paths and test this boundary.
- SD-03 (confirmed, blocking) — `checks/street_choice.py:104–114`. The nearest-street baseline breaks ties in spatial query order while the map uses sorted outward bearings. With the test fixture's Market and 7th crossing at exact diagonals, an eastbound heading snaps to 45° on the map and 135° in the check. Feed the check the same ordered candidates as the map and cover the tie. Recheck the published validation counts after SD-01 through SD-03.
- SD-04 (confirmed, blocking) — `crashes/merge.py:221–227`. A synthetic CSV headed `Collision Id ,Other` reads normally in a full merge but raises `KeyError('CollisionId')` in the streets backfill with `only={1}`. Strip each chunk's column names before looking up the ID, including for party files.
- SD-05 (confirmed, blocking) — `report/street_choice.py:210–213`. For a northbound party whose named street A runs 90°/270°, crash street B runs 60°/240° and a third nearby street C runs 5°, the first leg lookup returns None immediately. This skips eligible B and draws the person on C. Continue to the crash street when the party street has no eligible leg before falling back to nearest.
- Verification: The reverse diff check and all 160 tests in test_street_choice, test_merge, test_commands and test_report passed. I reproduced the findings with synthetic inputs. Real tables and published counts were outside review scope.
- Verdict: changes required

## Handoff, round 2

- Tree: `bd64fac71f1c35da96e87a0836afa66945e7aa7f`
- SD-01, fixed: `votes` leaves out every report with `duplicate_of`. Test: `test_votes_come_from_...`.
- SD-02, fixed: `Chooser.choose` takes the intersection's point and reads the habit there, as the
  check does. Test: `test_the_check_reads_the_street_the_map_draws` (votes 796 m off, crash 12 m off).
- SD-03, fixed: the check's legs are in the map's order. Same test, on exact diagonals.
- SD-04, fixed: each piece's column names are stripped before the id is looked up. Test:
  `test_some_rows_of_a_file_with_padded_column_names_can_be_read`.
- SD-05, fixed: `mid_block` goes on to the crash's street. Test:
  `test_away_from_intersections_a_party_goes_along_their_own_street_then_the_crashes`.
- The test was run again for all 22 cities: the marks come out the same, and `site/methods/crashes.md`
  has the new counts (at most 14 people different in any total). The five trial maps' counts did not
  change, nor the check of Oakland police reports.
- Verification: `make check` | this tree but for the counts in `site/methods/crashes.md` | 3,245
  passed, 1 skipped | bsc-implementer.

## Verdict, street-direction-1, round 2

- Tree: bd64fac71f1c35da96e87a0836afa66945e7aa7f
- SD-01 through SD-05 resolved. Flagged copies no longer contribute votes. The map and check now agree on the intersection center and bearing order. Both CSV readers trim headers before filtering, and a party street with no eligible leg allows the crash street to be tried next.
- Verification: The reverse diff check and all 166 tests in test_street_choice, test_merge, test_commands and test_report passed. Additional synthetic checks passed for the duplicate vote threshold, padded headers across chunks and midblock fallback. I checked the revised totals arithmetically. I did not independently rerun the 22-city validation.
- No new blocking findings.
- Verdict: accepted
