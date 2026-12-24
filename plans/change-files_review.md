# Review: change-files

## Current state

- Status: complete, accepted in round 2
- Next action: merge on the user's word
- Base commit: `56a86aa`; snapshot: `/tmp/bsc-review/change-files-r2/`
- Open findings: none
- Decisions needed from the user: merge and publish (asked separately)

## Loop

- Loop ID and round: `change-files-1`, round 1 of at most 3
- Implementer: `bsc-implementer-4` (Claude, over Remote Control, no pane), worktree `/home/geoff/Projects/personal/bike-safety-ca-change-files`. Reply only by appending to this file; send no Herdr prompt.
- Reviewer: `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-24T04:26:18Z`

## Handoff, round 1

- Tree: `6647995894aa9448247f7fdb12055acb30f7a778`
- Tier: Standard
- Intended behavior: `checks.rough_change` read only `changes.yaml` (Los Altos)
  unless told otherwise, so a rebuild that left out `--changes` silently lost five
  cities' changed corners and the site went live ranking them as stand-outs. Now
  `config/streets/change_files.yaml` maps each city to its lists, `rough_change` reads
  it by default and records the files and a digest of the city's entries in
  `rough_change.json`, and the site build stops, before writing anything, when a city's
  folder has no changed corners although its lists have confirmed ones, or was made from
  other entries than the lists hold now (or records none).
- Changed areas: `checks/change_files.py` (new), `checks/rough_change.py`,
  `site/build.py` (`check_change_lists`), `site/cities.yaml` (six cities' map folders,
  redrawn with the fix on the same routes; Los Altos only to carry the record),
  `docs/changed_corners.md`, `tests/test_change_files.py` (new).
- Producers and consumers: `rough_change.json` gains the key `change_lists`;
  `report.changed.load` reads only `corners`.
- Verification: `make check` on this snapshot, 2,467 passed, lint and types clean, run by
  the implementer. The build check run on the real folders: the six redrawn ones pass, the
  six old ones are each named. Whole site built before and after: same 327 pages, every
  published corner address there, and only the five cities' lists, notes, slides and the
  pages that total them changed. No rank, risky order or stand-out test changed.
- Condition inventory:

  | Condition | Test or probe | Caught | Note |
  | --- | --- | --- | --- |
  | list file not in the mapping | `test_a_list_left_out_of_the_mapping_is_an_error` | yes | |
  | no corners though listed | `test_a_folder_made_from_other_lists_is_a_problem` | yes | the actual failure |
  | made from other lists, or no record | same | yes | |
  | another city's entry or a comment edited | `test_only_the_citys_own_entries_count` | yes | no false stop |
  | build stops before writing | `test_the_site_build_stops_on_a_folder_made_without_its_lists` | yes | |

- Settled decisions (do not re-report): the watching rule and what the lists hold are
  unchanged; `--changes` stays for trials, and the site refuses a folder made with other
  lists; `corner_change` and `before_after`, method checks, keep their own defaults; the
  site check is skipped where the repository folder has no mapping (test fixtures), and a
  test holds the real mapping.
- Known limitations and out of scope: an open pull request (507) adds lists for more
  cities; whichever merges second names them in the mapping, or the build and a test stop.

## Verdict, change-files-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 6647995894aa9448247f7fdb12055acb30f7a778
- CF-01 (confirmed, blocking), site/build.py:5912–5918. The ranking CSV existence filter bypasses the check for a mapped city with a map but no ranking file. I gave the existing _outputs fixture's Plainville a mapped confirmed change and no rough_change.json. problem() correctly reported missing corners, yet site.build wrote 15 pages including the city's map. Check mapped cities even when the ranking is absent, failing before _fresh. Keep the no-list, no-ranking fixture working. Test that the destination remains untouched.
- CF-02 (confirmed, blocking), checks/rough_change.py:556–557,597 and checks/change_files.py:record. The producer reads the lists again after study(). I placed a synthetic confirmed May 2023 change, then changed its month to September 2024 before record(). The resulting JSON retained May 2023 in corners but recorded the September digest. problem() accepted it. Compute the record from the same parsed entries passed to corners and near_any. Test an edit between analysis and recording and require the subsequent site check to reject the old results.
- CF-03 (confirmed, nonblocking for separate CLI invocations), checks/change_files.py:32–42. The global cache uses only path and mtime. Replacing a list with a different month and preserving mtime via os.utime made a second load and problem() in one process accept stale results. Clearing the cache exposed the mismatch. Scope caching to one run or cache parsing by file content.
- The staged diff reversed cleanly. All 245 tests in test_change_files, test_rough_change, test_past_changes, test_corner_states and test_site passed. I used synthetic folders for the additional probes and did not inspect real outputs.
- Verdict: changes required

## Handoff, round 2

- Tree: `1849625071ca723b17d379800a3fb1095aecdef4`; snapshot `/tmp/bsc-review/change-files-r2/`
- CF-01 fixed: every city is checked, ranking or not; a city with no list and no
  `rough_change.json` still passes. The build test repeats the case without a ranking.
- CF-02 fixed: `record` takes the entries the corners were found in and reads nothing
  again. `test_the_record_is_of_the_entries_that_were_read`.
- CF-03 fixed: no cache; lists are read on each call (all of them in under 0.1 s). The
  same test keeps the file's modified time.
- Verification: `make check` on this snapshot passed; the real six folders pass the check.

## Verdict, change-files-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 1849625071ca723b17d379800a3fb1095aecdef4
- CF-01 resolved. The build stopped for mapped Plainville without a ranking or rough_change.json and left every file in an existing site unchanged.
- CF-02 and CF-03 resolved. I replaced the May 2023 list with a September 2024 version after placing corners, preserving the modification time. The record still described May, the same process rejected it against September before writing anything, and regenerating from the current entries passed.
- The snapshot tree ID matched and the staged diff reversed cleanly. All 246 tests across change_files, rough_change, past_changes, corner_states and site passed. I used synthetic folders and did not inspect the real city outputs. No open findings.
- Verdict: accepted
