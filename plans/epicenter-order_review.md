# Review: epicenter-order

## Current state

- Status: complete (accepted in loop epicenter-order-2, round 1)
- Base commit: `d697d14`; snapshot: `/tmp/bsc-review/epicenter-order-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `epicenter-order-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-epicenter-multi`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-06T00:56:25Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior (Geoff's three asks, after #122): pull counties largest
  first; skip anything already downloaded; handle interruptions and restarts
  gracefully.
  - **Largest first.** `largest_first(counties, residents_folder)` orders by
    the summed residents of the latest year in `population.residents`; a
    county with no residents is an error. The CLI gains `--residents`
    (default `data/raw/census/pep`); with `--into` and more than one county
    the counties are ordered by it, and a missing folder is a usage error
    before anything is pulled. One county, or `--out`, needs no residents.
  - **Skip by table.** `_remaining` returns the planned tables not held
    intact (file on disk, manifest entry with the same ages, groups, place and
    years, matching SHA-256); `complete` is now `not _remaining(...)`.
    `_pull(..., resume=True)` (used when `skip_complete`, i.e. `--into`)
    pulls only those, so a county stopped partway goes on from its next table.
  - **Stops.** In `download_many`, any exception or KeyboardInterrupt during
    the county loop logs one error line: the county it stopped in, the reason,
    finished and unfinished counties, and to run the same command again (with
    `--out`, to pull again with `--into`); then re-raises. Files were
    already written table by table with atomic writes, the CSV before its
    manifest entry; unchanged.
  - **Lost session.** `_READ` reports `#shiny-disconnected-overlay` (the
    element Shiny adds when its connection closes); `_query` raises at once
    instead of polling a dead page 40 times.
- Changed: `src/bike_safety_ca/hospital/epicenter.py`,
  `tests/test_epicenter.py`, `docs/guide.md`.
- Verification: `make check` | worktree | lint, mypy clean, 1038 passed | slow deselected | bsc-implementer.
  Not run against the live site (needs Geoff's agreement click).
- Condition inventory:

  | Condition | Test | Result |
  | --- | --- | --- |
  | order by latest year, not an older one; unknown county refused | test_largest_first_orders_by_the_latest_years_residents | caught |
  | CLI orders several counties and `all` largest first | test_the_command_line_gives_each_county_its_own_folder, test_counties_over_several_county_options_are_all_pulled | caught |
  | several counties without Census files refused before pulling | test_several_counties_need_the_census_files_to_be_ordered | caught |
  | stop on a county's fourth table: message names county, reason, finished and unfinished; finished county intact; restart pulls only the rest | test_a_county_stopped_partway_carries_on_from_its_next_table | caught (a BaseException stands in for Ctrl-C; pytest stops on a real KeyboardInterrupt) |
  | disconnected page raises at once | test_a_lost_session_stops_at_once | caught |

- Settled decisions: residents from the saved Census files (no network in the
  downloader); latest year's total residents is the size; `--out` keeps
  re-pulling everything it is asked for (it is how one table is refreshed with
  `--only`).
- Known limitations: a restart needs a new agreement click; Shiny's own
  automatic reconnect, if the site has it, is not relied on.

## Review, round 1 of 3

Loop `epicenter-order-1`. **Round 1 verdict — Changes required.**

- **EPO-001 — Blocking, confirmed.** `src/bike_safety_ca/hospital/epicenter.py:686–688, 773–783`. The interruption message promises that switching from `--out` to `--into` will pick up at the next table. I interrupted `--county Alameda --out DIR/custom-county-tables` after one of two tables. Using `--into DIR/custom-county-tables` visits a new `alameda` subfolder and repeats both queries. Using `--into DIR` also targets a different folder and repeats both. Give retry instructions that apply to the original destination and the documented `--out` refresh behavior.
- **EPO-002 — Blocking, confirmed.** `src/bike_safety_ca/hospital/epicenter.py:650–656, 677–685`. After skipping a complete Alameda and interrupting Alpine, the stop summary said `Finished: none. Not finished: Alpine.` because it counts only manifests returned in the current run. Also, I injected Ctrl-C at the loop boundary just after the final county was recorded. The empty unfinished list made `left[0]` raise `IndexError`, masking the interruption and suppressing the summary. Include already-complete counties in the status and handle a stop with no unfinished counties.

All 83 tests in `tests/test_epicenter.py`, `tests/test_hospital_report.py` and `tests/test_hospital_profile.py` passed from the snapshot. A stub browser and synthetic files also confirmed that `--into` re-queries only the unfinished table after Ctrl-C. Live EpiCenter operation was outside this review.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/epicenter-order-r2/`
- The stop message is now built by `stopped(stop, skipped, pulled, todo,
  resumes, years, names, profile)`, a pure function.
- EPO-001 fixed: with `--out` (no resume) the advice no longer mentions
  `--into`. It names the original folder and the stopped county's missing
  tables (from `_remaining` with the run's own years, names and profile) to
  give to `--only`. Test:
  `test_a_stopped_out_pull_names_its_own_folder_and_missing_tables` (stop
  after two tables in `custom-county-tables`; the message lists exactly the
  others).
- EPO-002 fixed: counties skipped as complete are counted as finished
  (`download_many` keeps them in `skipped`); a stop with nothing left reports
  "Stopped after the last county (...). Every county is finished: ..." with no
  index into an empty list. Tests:
  `test_the_stop_message_counts_counties_finished_before_the_run`,
  `test_a_stop_after_the_last_county_is_reported_not_masked`.
- Verification: `make check` | worktree | lint, mypy clean, 1041 passed | slow deselected | bsc-implementer

## Review, round 2 of 3

Loop `epicenter-order-1`. **Round 2 verdict — Changes required.**

- **EPO-001 — Still blocking, confirmed.** `src/bike_safety_ca/hospital/epicenter.py:712–718, 782–790`. The advice now uses the original folder, and retrying a partial two-table pull there with the listed missing table worked. Two supported `--out` invocations still get unusable instructions. Interrupting `--out DIR --all` tells the user to add `--only`, but adding it is rejected because `--all` and `--only` are mutually exclusive. Interrupting a refresh of an existing complete folder before its first new table is written tells the user to add `--only` without naming any tables. A same-command retry can refresh the original table selection. Any optional missing-table instructions need to say to replace the previous selection and only appear when that list has entries.
- **EPO-002 — Resolved.** A restart included an already-complete county in its finished summary. Ctrl-C injected at the loop boundary after the final county preserved the original interruption and logged that all counties were finished.

All 86 tests in `tests/test_epicenter.py`, `tests/test_hospital_report.py` and `tests/test_hospital_profile.py` passed from the snapshot. The additional cases used synthetic files and a stub browser.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/epicenter-order-r3/`
- EPO-001 (remaining cases) fixed: the `--out` advice now lists the stopped
  county's planned tables that this run did not save (`download_many` passes
  `_pull` a `written` set, cleared per county), not the tables missing from
  the folder, so an interrupted refresh of a complete folder names what it
  did not reach. With `--all` (names None) it says `--only in place of
  --all`. If every table was saved before the stop, it says nothing needs
  pulling again. Tests:
  `test_a_stopped_out_refresh_of_a_full_folder_names_the_tables_not_reached`,
  `test_the_out_advice_works_with_all_tables_and_when_nothing_is_left`, and the
  round 2 `--out` test (its parse adjusted to the new wording).
- Verification: `make check` | worktree | lint, mypy clean, 1043 passed | slow deselected | bsc-implementer

## Review, round 3 of 3

Loop `epicenter-order-1`. **Round 3 verdict — Changes required.**

- **EPO-001 — Resolved.** I followed the stop advice for `--out --all` and for a refresh of a complete folder. In both cases the suggested `--only` selection completed the original folder and re-queried only the tables the interrupted run had yet to save.
- **EPO-002 — Resolved in round 2.**
- **EPO-003 — Blocking, confirmed.** `src/bike_safety_ca/hospital/epicenter.py:679–697, 734–744`. The new `written` set can still contain county A's saved table names when the stop handler reports on county B. I used `download_many` with its default `skip_complete=False`, let Alder finish, and injected Ctrl-C as the second county's start line was logged, before `written.clear()`. The summary said every table of Birch was saved and nothing needed pulling again. Birch's folder did not exist. Keep written-table progress associated with its county so the stop handler can only use the stopped county's progress.

All 88 tests in `tests/test_epicenter.py`, `tests/test_hospital_report.py` and `tests/test_hospital_profile.py` passed from the snapshot. The additional reproductions used a stub browser and synthetic files.

## Loop `epicenter-order-2` (Geoff approved a new loop after round 3)

- Implementer: `bsc-implementer` (wF:p1); reviewer `bsc-reviewer`. Expires (UTC): `2026-12-06T01:09:01Z`.

## Handoff, loop `epicenter-order-2`, round 1

- Snapshot: `/tmp/bsc-review/epicenter-order-2-r1/`
- EPO-003 fixed: `written` is now a dict of county to the set of tables
  saved in this run; `_pull` gets `written.setdefault(county, set())`, and
  `stopped` reads only `written.get(<stopped county>)`, so a stop before a
  county's first table (or before its set is made) lists every one of its
  planned tables. Test:
  `test_a_stop_at_the_next_countys_start_does_not_borrow_the_last_countys_tables`
  (Alder finished with all tables saved, stop as Birch starts: the advice
  lists all of Birch's tables). The two `stopped` tests that pass
  `written` now pass it by county.
- Verification: `make check` | worktree | lint, mypy clean, 1044 passed | slow deselected | bsc-implementer

## Review, loop `epicenter-order-2`, round 1 of 3

**Round 1 verdict — Accepted.**

- **EPO-003 — Resolved.** The interruption handler uses only the saved tables of the county it reports on. I reproduced Ctrl-C at the start of county two with a stub browser, then repeated it after that county saved its first table. The report named county one as finished and listed all of county two's tables in the first case and just its remaining table in the second. Both advised retries completed county two.

EPO-001 and EPO-002 remain resolved. All 89 tests in `tests/test_epicenter.py`, `tests/test_hospital_report.py` and `tests/test_hospital_profile.py` passed from the snapshot. No new findings. Verification used synthetic data and stubs.
