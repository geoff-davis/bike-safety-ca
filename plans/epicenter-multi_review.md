# Review: epicenter-multi

## Current state

- Status: complete (accepted in round 3)
- Next action: commit and pull request
- Base commit: `6e6bf6e`; snapshot: `/tmp/bsc-review/epicenter-multi-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `epicenter-multi-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-epicenter-multi`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-06T00:20:31Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: Geoff asked to pull several
  counties' EpiCenter tables after a single user agreement, so all 58 counties
  can be pulled in one unattended run.
  - `--county` takes one or more counties, or `all` (every name in
    `population.NAMES`). `--out` (one county, as before) and `--into DIR`
    (a folder per county inside DIR, `folder_name`: `santa_clara`, or
    `santa_clara_profile` with `--profile`) are mutually exclusive and one
    is required. Several counties with `--out` is a usage error.
  - `download_many` opens one visible browser, waits for the person's
    "I Agree" once (`await_agreement`, unchanged: never clicks it), then
    pulls each county in turn on that page (`_pull`, the old loop body).
    The county filter is set on every query already (`_SET_FILTERS`), so a
    county change is just another filter, and `accepts` still refuses a
    table whose filters name any other county.
  - Every folder is checked for another county's manifest before the browser
    opens; a repeated county or folder is refused.
  - With `--into`, a county whose folder already lists every planned table
    in its manifest, each file on disk, is skipped (`complete`), so a
    stopped run resumes with the same command (a new agreement click). With
    `--out` nothing is skipped, as before.
  - `download(county, out, ...)` is kept as a wrapper of `download_many`.
- Changed areas: `src/bike_safety_ca/hospital/epicenter.py` (`download`
  split into `_manifest`, `_earlier`, `_planned`, `complete`, `_pull`,
  `download_many`, `folder_name`; CLI; docstring), `tests/test_epicenter.py`,
  `docs/guide.md`. No consumer reads anything new; folder layout and file
  names for one county are unchanged.
- Verification:
  - `make check` | worktree | lint, mypy clean, 1030 passed | slow deselected | bsc-implementer
  - Not run against the live site (needs Geoff's agreement click); the first
    real use will be the two-county pull.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | two counties, one goto and one agreement wait, each county's tables in its own folder, in order | test_several_counties_are_pulled_after_a_single_agreement | caught | fake page; `_query` stubbed |
  | complete county skipped; missing file makes it incomplete; nothing to do opens no browser | test_a_complete_county_is_skipped_and_the_rest_pulled | caught | |
  | another county's folder refused before the browser opens; shared folder refused | test_another_countys_folder_is_refused_before_the_browser_opens | caught | |
  | CLI: several counties to folders, `all`, `--out` single, several with `--out` refused | test_the_command_line_gives_each_county_its_own_folder | caught | |
  | agreement tests for one county | existing tests | pass | unchanged |

- Settled decisions: one agreement per browser session (the existing pull
  already changes every filter after one agreement); a failure in any county
  stops the run rather than continuing, since a lost session cannot be
  reopened without a new agreement; resume by rerunning.
- Known limitations: a run of all 58 takes most of a day; if EpiCenter ends
  the session partway, the run stops and is resumed with a new agreement.

## Review, round 1 of 3

Loop `epicenter-multi-1`. **Round 1 verdict — Changes required.**

- **EPM-001 — Blocking, confirmed.** `src/bike_safety_ca/hospital/epicenter.py:494–513`. Resume checks filenames and existence but can skip tables the report reader rejects. I interrupted a synthetic refresh of an existing table after its CSV was replaced and before its manifest checksum was saved. Rerunning with `skip_complete=True` skipped the county without opening the browser, and `tables.check_source` rejected the CSV. A 2016–2024 pull also skipped a table previously pulled for 2016–2023 because the filename matched. Check that each planned file matches its manifest checksum and that the entry matches the planned scope and years before treating the county as complete.
- **EPM-002 — Blocking, confirmed.** `src/bike_safety_ca/hospital/epicenter.py:582–590`. The duplicate-folder check compares path spellings. When two counties point to the same empty directory through a real path and a symlink, preflight passes. The browser opens and the first county writes tables before the second county raises “another county.” Detect aliased destinations before starting the browser so the invalid request writes neither county.
- **EPM-003 — Blocking, confirmed.** `src/bike_safety_ca/hospital/epicenter.py:677`. The CLI silently deduplicates `--county Alameda Alameda --into DIR` before the repeated-county check can reject it. It also accepts `--county Alameda all --into DIR` and schedules all 58 counties. Validate repeated selections and require `all` to stand alone before expanding the request.

All 75 tests in `tests/test_epicenter.py`, `tests/test_hospital_report.py` and `tests/test_hospital_profile.py` passed from the snapshot. The failing cases used synthetic files and a stub browser or downloader.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/epicenter-multi-r2/`
- EPM-001 fixed: `_planned` now returns each planned file with the manifest
  fields that describe it (ages, groups, place, years); `complete` requires
  every planned file on disk, its entry to match those fields, and the file's
  SHA-256 to match the entry (the same test `tables.check_source` applies).
  Test: `test_a_changed_or_differently_scoped_table_is_not_complete` (an
  entry recorded for 2016–2023; a CSV changed after its checksum was saved,
  then re-pulled on resume).
- EPM-002 fixed: folders are compared resolved, before the browser opens.
  Test: `test_one_folder_under_two_spellings_is_refused_before_the_browser_opens`
  (a symlink and a `..` spelling; no page call, nothing written).
- EPM-003 fixed: the CLI refuses a county named twice and `all` given with
  anything else, before expanding. Test:
  `test_the_command_line_refuses_a_county_named_twice_or_all_with_others`.
- Verification: `make check` | worktree | lint, mypy clean, 1033 passed | slow deselected | bsc-implementer

## Review, round 2 of 3

Loop `epicenter-multi-1`. **Round 2 verdict — Changes required.**

- **EPM-001 — Resolved.** Synthetic pulls for a new year range and after an interruption between the CSV and manifest writes both downloaded the county again. The report reader accepted the repaired tables. A subsequent resume skipped the complete county.
- **EPM-002 — Resolved.** A real output directory and a symlink to it were rejected before the browser opened or any files were created.
- **EPM-003 — Still blocking, confirmed.** `src/bike_safety_ca/hospital/epicenter.py:662–667, 698–702`. Duplicates and mixed `all` are rejected within a single `--county` option, but argparse keeps only the last occurrence when the option repeats. With a stub downloader, `--county Alameda --county Alameda --into DIR` scheduled Alameda, `--county Alameda --county all --into DIR` scheduled all 58, and `--county Alameda --county "San Mateo" --into DIR` silently dropped Alameda. Collect the values from every occurrence before validating the full selection, or reject repeated occurrences explicitly.

All 78 tests in `tests/test_epicenter.py`, `tests/test_hospital_report.py` and `tests/test_hospital_profile.py` passed from the snapshot. The independent reproductions used synthetic files and stubs.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/epicenter-multi-r3/`
- EPM-003 (repeated option) fixed: `--county` uses `action="extend"`, so
  every `--county` adds to one list and the repeated-county and
  `all`-stands-alone checks see every name. Tests: the refusal cases are also
  given over two `--county` options;
  `test_counties_over_several_county_options_are_all_pulled`.
- Verification: `make check` | worktree | lint, mypy clean, 1034 passed | slow deselected | bsc-implementer

## Review, round 3 of 3

Loop `epicenter-multi-1`. **Round 3 verdict — Accepted.**

- **EPM-003 — Resolved.** The CLI collects county names from every `--county` occurrence before validating the selection. A stub downloader confirmed that repeated options preserve valid county order, duplicates and combinations with `all` stop before downloading, and a repeated option with multiple counties cannot bypass the single-county `--out` rule. `all` on its own still selects 58 counties.

EPM-001 and EPM-002 remain resolved. All 79 tests in `tests/test_epicenter.py`, `tests/test_hospital_report.py` and `tests/test_hospital_profile.py` passed from the snapshot. No new findings. Verification used synthetic fixtures and stubs. Live EpiCenter operation remains unverified.
