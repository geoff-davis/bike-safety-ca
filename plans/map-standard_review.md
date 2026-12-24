# Review: map-standard

## Current state

- Status: accepted in round 2
- Next action: open the pull request; merge waits for the user
- Base commit: `4825735`; snapshot: `/tmp/bsc-review/map-standard-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `map-standard-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-map-standard`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T20:47:42Z`

## Handoff, round 1

- Tree: `9240f5a69c0ce7e38caddcd0d9f504e8004cd3ec`
- Tier: Standard
- Intended behavior and acceptance criteria: the crash map (`report/movement.py`) is drawn
  from the standard crash table (`crash_corners.standard`) in place of the merged TIMS and
  CCRS tables, so that another place's records can be drawn later. This change is a
  refactor for California: every page must come out byte for byte the same.
- Changed areas:
  - `crashes/california.py`: `party_table` split out of `standard_tables`; `map_tables` turns
    what `report.crashes.load` read into the standard tables plus the map's own columns
    (`group`, `commute`, `in_city`, `at_edge`).
  - `report/keys.py` (new): the page's letters and digits for the standard table's words.
  - `report/places.py` (new): `Place`, what the page says of the records (credits, the cause
    that means wrong side, the COVID months, which source trails), and `CALIFORNIA`.
  - `report/movement.py`: reads the standard columns; `party_kind` and the matching of
    parties by CASE_ID or CCRS id are gone (the merged party table's CASE_ID holds the
    crash's merged id already, and `party_table` passes it as `crash_id`).
  - Callers: `report/__main__.py`, `checks/unusual_final.py`, `site/build.py` (the credit),
    `notebooks/walkthrough.py`. Tests call through `tests/merged_records.py`.
- Verification:
  - All 22 site cities, `python -m bike_safety_ca.report` with PYTHONHASHSEED=0 on main and on
    this tree: 582 files compared (summaries, lists, `corner_states.json`, 22 maps), 0 differ.
    PDFs were not printed for either.
  - All 22 cities' bike crashes: no severity, party match, movement, age, party number or
    street name is lost between the merged and the standard tables.
  - `make check`: passed on this tree.
  - The page template is unchanged, so no browser look was needed.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | page keys equal California's codes | `test_the_page_s_keys_are_california_s_codes` | caught | |
  | party kind by type and vehicle | `test_a_party_s_kind_follows_its_type_and_vehicle` | caught | |
  | heading off the four compass points | same keys test (`compass`) | caught for the letter | no place has one yet |

- Settled decisions (do not re-report):
  - Parties are still ordered by their number as text (10 before 2), as on main, to keep the
    pages the same; it affects one crash. To be fixed on its own.
  - `Place` defaults to `CALIFORNIA`, and the street-name rules used by the map are still
    California's.
- Known limitations and out of scope: a place with no directions, fault, ages or exact dates.
  That is the next change (optional fields, words, units and a made-up test place).

## Verdict, map-standard-1, round 1

- Tree: 9240f5a69c0ce7e38caddcd0d9f504e8004cd3ec
- MS-01 (confirmed, blocking) in `src/bike_safety_ca/crashes/california.py:98–111` and `report/movement.py:238–242,430`. The map now trims fault and movement codes before interpreting them. TIMS ingestion preserves trailing spaces. For a synthetic cyclist with cause "Wrong side of road", movement `"B"` and fault `"Y "`, the old map returned `(coded=False, unclear=True)` and the new map returned `(coded=True, unclear=False)`, marking the cyclist at fault. Fault `"N"` and movement `"Q "` also flip the classification. This changes attribution and violates the byte-for-byte requirement even though the implementer's 22-city comparison found no difference.
- Preserve the old map's exact code handling at the California conversion boundary and add a regression for padded codes. Check direction, parked status and collision type there too, since their former exact comparisons also now consume stripped values. Keep the existing trimming for cyclist and vehicle kind.
- Verification passed the staged diff reverse check and 462 tests across standard, report, movement page, demo and unusual final. I reconstructed the pre-change movement functions in memory from the diff and compared synthetic parties against the new conversion. The unpadded control agreed. I did not access live records or repeat the city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `c3ffeb3135e3c822e93884513030379e8913d571`
- MS-01: reproduced, and left as it is on purpose. A padded code is the same code: "Y " means
  at fault, and the old map's exact match read it as not at fault, which was a slip.
  - No record has one. Counted over every crash and party in all 22 cities' merged tables
    (6,529,782 party rows, 3,211,974 crash rows): 0 padded values in `PARTY_TYPE`, `AT_FAULT`,
    `MOVE_PRE_ACC`, `DIR_OF_TRAVEL`, `STWD_VEHICLE_TYPE`, `TYPE_OF_COLLISION` and
    `COLLISION_SEVERITY`. So the byte-for-byte result for the 22 maps stands.
  - `standard_tables` on main already trims these codes (`_code`). Undoing that at the
    conversion would change the published standard table and make it disagree with the
    ranking's groups, which trim too.
  - The intended behavior is therefore: every page from the records we hold is the same, and
    a padded code, were one to come, is read as its code. New test:
    `test_a_padded_code_is_the_same_code`.
- Changed since round 1: that test and this file. No source file.
- Verification: `make lint`, `make typecheck`, and `tests/test_standard.py`,
  `tests/test_report.py`, `tests/test_movement_page.py`, `tests/test_demo.py` passed.

## Verdict, map-standard-1, round 2

- Tree: c3ffeb3135e3c822e93884513030379e8913d571
- MS-01 closed as an intentional behavior difference. Round 1 applied byte equality to hypothetical padded inputs. Round 2 clarifies that equality applies to the existing pages. The standard importer already trims these codes, and the new test documents that behavior. No blocking findings remain.
- All 110 tests in test_standard.py, test_report.py and test_unusual_final.py passed. Synthetic probes through party_table, party_entry and wrong_side_coded confirmed identical results with zero, one or two trailing spaces for both reported cases and an unclear-fault control. The staged diff passed the reverse application check.
- I relied on the implementer's 22-city comparison and padding counts for the existing pages. I did not access live records.
- Verdict: accepted
