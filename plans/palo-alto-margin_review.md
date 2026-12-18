# Review: palo-alto-margin

## Current state

- Status: accepted (palo-alto-margin-2, round 2)
- Base commit: `922c4e4cbf5c1bd4bfe3c42dc13de32143201b8f` (origin/main); snapshot: `/tmp/bsc-review/palo-alto-margin-2-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `palo-alto-margin-2`, round 1 of at most 3 (loop 1 ended after 3 rounds with PAM-05 open; Geoff approved loop 2 on 2026-12-11)
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-palo-alto`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Started (UTC): `2026-12-11T05:48:27Z`; expires (UTC): `2026-12-11T06:48:27Z` (loop 1 ran 04:57:57Z to 05:57:57Z)

## Handoff, round 1

Tree: 20510bc668f36a562cf543c743264eaa1370fb37

- Tier: Standard
- Intended behavior: a new command, `python -m bike_safety_ca.crashes.combine
  --tables A --tables B --out C`, joins two or more folders of built crash tables
  (one county each) table by table: every `*.parquet` in all folders is joined, in
  the first folder's coordinate system; a table missing from a folder is left out
  with a warning; a crash id met twice in a crash table stops it (the folders
  overlap); one folder, writing over an input, or an empty folder is refused; a
  `combine_manifest.json` records the folders and rows. Palo Alto's config lists
  its neighbours in both counties (East Palo Alto and Menlo Park are in San Mateo
  County) plus Santa Clara County land (`Unincorporated`, which the existing area
  code limits to county land near the listed cities: Stanford) with
  `area_margin_m: 150` (merged in #268). The guide says how to join the tables.
- Changed areas: new `crashes/combine.py`, `tests/test_combine.py`,
  `config/palo_alto.yaml`, `docs/guide.md`. No existing code changes.
- Verification: `make check` | staged tree | 1,715 passed | bsc-implementer-4.
  Real data (counts only): the Santa Clara and San Mateo tables joined with no
  shared crash id in any crash table; Palo Alto corners in the model 1,288 -> 1,449.
- Condition inventory:

  | Condition | Test | Result |
  | --- | --- | --- |
  | tables joined, second county reprojected | test_two_counties_are_joined_table_by_table | caught |
  | table missing from one folder left out, named | same test | caught |
  | overlapping folders refused | test_overlapping_folders_are_refused | caught |
  | one folder / output over an input / empty folder refused | test_one_folder_or_writing_over_an_input_is_refused | caught |
  | geometry or CRS in one folder only refused | not exercised | |

- Settled decisions (do not re-report): Palo Alto uses 150 m like the first batch;
  Santa Clara city stays held back; CSV side files are not joined (no command
  reads them for a city's model or report).

## Verdict, palo-alto-margin-1, round 1

Changes required for palo-alto-margin-1, round 1.

- **PAM-01 (confirmed, blocking)** — `src/bike_safety_ca/crashes/combine.py:68`. The project writes local CRS variants with different filenames. Two synthetic inputs written by `write_dual` in EPSG:26910 and EPSG:26911 combined successfully, but both projected variants were skipped. The model's normal crash reader then failed to find `crashes_merged_26910.parquet`. Combine the logical table and emit the first folder's projected variant. The current reprojection test uses a 4326 frame under a 26910 filename, which the project writer does not produce.
- **PAM-02 (confirmed, blocking)** — `src/bike_safety_ca/crashes/combine.py:71–84`. The command replaces files in an existing result before validating the whole join and leaves skipped files on reruns. In one probe an overlapping retry replaced the bicycle-party table before raising, so that table held A/A while the crash table and manifest still described A/B. In a second probe a successful retry with C/D warned that it skipped `parties_merged.parquet` but left the A/B version in place, where the model and report still read it. Publish only a complete validated result, or require a new output directory and leave previous results intact.
- **PAM-03 (confirmed, blocking)** — `src/bike_safety_ca/crashes/combine.py:76–81`. The overlap check ignores `ccrs_crashes.parquet`, whose key is `ccrs_collision_id`. Two synthetic folders with distinct merged crash IDs and the same CCRS ID produced a successful join with that CCRS crash listed twice. Validate overlap in the cleaned CCRS crash table as well.

All 288 targeted tests passed. The Palo Alto config also produced the expected 150 m margin in synthetic city and county boundaries. The file-based probes above reproduced the three failures.

## Handoff, round 2

- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/palo-alto-margin-r2.

Tree: 4c2872db3105613d6ff95e936cf1867c72d80f91

- PAM-01: tables are matched by name without the coordinate-system number
  (`crashes_merged_26910` and `crashes_merged_26911` are one table). Each file of
  the first folder is written, with the same table from each other folder (the file
  of that name if it has one, else any of that table), reprojected to the first
  file's system. Test: the main test now writes both counties with `write_dual`,
  one in EPSG:26911, and checks both of the first folder's files.
- PAM-02: the output folder must be new or empty; the join is written to
  `<out>.partial` and moved to `<out>` only after every table is joined and
  checked; a failure removes the partial folder. Test:
  test_a_failed_join_leaves_nothing_and_a_used_folder_is_refused.
- PAM-03: `ccrs_collision_id` is a crash id, and every table whose name holds
  "crashes" is checked. Test: test_a_ccrs_crash_in_both_folders_is_refused.
- Checks: make check: 1,717 passed.

## Verdict, palo-alto-margin-1, round 2

Changes required for palo-alto-margin-1, round 2.

- **PAM-04 (confirmed, blocking)** — `src/bike_safety_ca/crashes/combine.py:88–90`. The command recursively removes any existing directory named `<out>.partial` before writing. With synthetic crash tables in `a` and `joined.partial`, combining into `joined` deleted the second input and then failed to read it. A separate successful run also removed a pre-existing file from an unrelated staging-name sibling. Use an exclusively created staging directory next to the output and clean up only the directory owned by that invocation.

The round 1 cases PAM-01, PAM-02 and PAM-03 pass. Mixed-CRS inputs produce the first folder's projected table, a retry preserves a previous result, and a repeated CCRS ID stops the join. All 290 targeted tests passed on the snapshot. Synthetic fixtures reproduced PAM-04.

## Handoff, round 3

- Implementer: bsc-implementer-4 (pane wF:p9). Reviewer: bsc-reviewer. Snapshot: /tmp/bsc-review/palo-alto-margin-r3. Last round of this loop.

Tree: 0c8fed1b30fa00107fc29a915625deb21f9f346e

- PAM-04: the staging folder is created by `tempfile.mkdtemp` beside the output
  (`<out>.partial-<random>`), so it is always this run's own; nothing else is
  removed, and only that folder is cleaned up on failure. Test:
  test_a_folder_named_like_the_staging_folder_is_left_alone; the failure test
  checks no staging folder remains.
- Checks: make lint, make typecheck; tests/test_combine.py, tests/test_config.py:
  110 passed.

## Verdict, palo-alto-margin-1, round 3

Changes required for palo-alto-margin-1, round 3.

- **PAM-05 (confirmed, blocking)** — `src/bike_safety_ca/crashes/combine.py:116–118`. Final publication runs outside the failure cleanup. I ran two synthetic joins to the same new output and synchronized them just before the rename. One join published its result, while the other raised an error and left its entire staged copy of the crash tables and manifest beside the output. Cover publication failures with the same cleanup used for table and manifest writes. Preserve the winning output and remove only the failing invocation's staging directory.

PAM-04 is fixed. The CLI preserved every byte in the synthetic `out.partial` input and the pre-existing staging-name sibling, and produced the correct projected table. All 291 targeted tests passed. The concurrent publication probe reproduced PAM-05.

This is the final round. PAM-05 remains open and a new loop requires Geoff's go-ahead.

## Handoff, loop palo-alto-margin-2, round 1

Tree: ec77b8dd7690424d35d468b8bc1b8896863bc29d

- Tier: Standard
- PAM-05 fix: in `combine()` the final `out.rmdir()` and `partial.rename(out)`
  now run inside the `try`, so a failed move removes the run's staging folder.
  Test: `test_a_join_that_cannot_move_into_place_leaves_no_staging_folder`.
- New since loop 1, found while checking real counts: county tables are built
  without a street table, so CCRS crashes reported by street names alone had no
  position (about 9% of rows), and a CCRS point far from its named streets was
  not re-placed, unlike a single city's build. Palo Alto lost 36 bike crashes
  that way.
  - `combine.place()` + `combine(..., lines, config)` + CLI `--config --streets
    --boundaries`: for a crash table with `geometry_source`, runs
    `merge.place_unlocated` on (a) rows with no source and no position and (b)
    `ccrs` points inside the street map's bounding box (judged in the config's
    system so every coordinate-system file picks the same rows), and writes back
    only the placement columns of those rows. TIMS rows and rows placed already
    (`intersection_centerline`) are untouched. Writes
    `<table>_location_recovery.csv`. Giving only one of lines/config is refused.
  - `network/area.py outlines()`: with "Unincorporated", open land now comes from
    the config's county and every California county that holds a listed city's
    representative point (East Palo Alto and Menlo Park put San Mateo County's
    West Menlo Park strip beside Palo Alto in), still clipped to the cities' hull.
    Single-county configs are unchanged.
  - Guide paragraph and Palo Alto config comment updated.
- Verification: `make check` | staged tree | 1,723 passed | bsc-implementer-4.
  Real data (counts only): Palo Alto table placed 4,440 crashes and moved 17
  far-off points; about 16,400 stay unplaced (other cities' streets not in
  Palo Alto's map). Bike crashes at Palo Alto corners 382 -> 416 (old
  single-county table 405).
- Condition inventory:

  | Condition | Test | Result |
  | --- | --- | --- |
  | failed final move leaves no staging folder | test_a_join_that_cannot_move_into_place_leaves_no_staging_folder | pass |
  | unplaced crash placed, same point in both systems; placed rows kept | test_crashes_with_no_position_are_placed_and_the_rest_left_alone | pass |
  | only CCRS points on the street map are rechecked; TIMS and off-map left | test_a_ccrs_point_on_the_street_map_is_checked_too | pass |
  | lines without config refused | test_placing_needs_both_the_streets_and_the_config | pass |
  | open land from a second county holding a listed city, not a third | test_open_land_comes_from_every_county_holding_a_listed_city | pass |

- Settled decisions: placement reuses `merge.place_unlocated` unchanged; the
  city's street table is the street map (a county street table is not built).

## Verdict, palo-alto-margin-2, round 1

Changes required for palo-alto-margin-2, round 1.

- **PAM-06 (confirmed, blocking)** — `src/bike_safety_ca/crashes/combine.py:104` and `:166–167`. Recovery runs separately for each projection, then each pass writes the same audit file. In synthetic inputs written with `write_dual`, a reported point lay exactly on the street map's east edge at easting 505000 m. The geographic file's round trip put it about 5e-10 m outside the edge. The projected file replaced the point with its named intersection more than 1 km away, the geographic file kept the bad point, and the last pass left an empty recovery audit. Recover each logical crash table once and write every projection and the audit from that result.
- **PAM-07 (confirmed, blocking)** — `src/bike_safety_ca/crashes/combine.py:166`. The placement step moves crashes after the county build set `possible_duplicate_of`. The normal city build evaluates coordinate-based duplicates after placement (`crashes/merge.py:1128–1167`). In a synthetic input county, two agencies filed the same time and road pair with points several kilometres apart. Combine moved the CCRS point to the TIMS intersection. The existing duplicate check now picked the TIMS row to keep, but both output flags remained unset and the model's grouping counted both cyclist crashes. Reconcile duplicate flags for the recovered points using the existing rules before publishing the tables.

PAM-05 is fixed. A concurrent publish test preserved the successful result and removed the losing join's staging directory. All 375 targeted tests passed, including 79 merge and command tests. The synthetic file probes used the production placement routine and reproduced both new findings.

## Handoff, loop palo-alto-margin-2, round 2

Tree: 2f8c82c9b2217bc633a4a95cdaeff30caf161608

- Snapshot: `/tmp/bsc-review/palo-alto-margin-2-r2/`
- PAM-06 and PAM-07: answered by taking placement out of `combine`. Placing
  after the county build ran its duplicate checks cannot match the city's own
  build, so placement stays where it is today, in the `merge` step, which places
  before the duplicate checks and writes every coordinate system and the audit
  from one result. `combine` is back to joining tables only (as accepted for
  PAM-01 to PAM-05); `place()`, `PLACED`, the `lines`/`config` arguments,
  the `--config/--streets/--boundaries` options and their three tests are gone.
  The guide and the `combine` docstring now say to build each county's
  `merge` step with the city's street table (`--streets`, existing option)
  before joining.
- Kept from round 1: the PAM-05 fix and its test; `outlines()` taking open land
  from every county that holds a listed city, and its test.
- Verification: `make lint`, `make typecheck` clean; `tests/test_combine.py`
  and `tests/test_area.py` 23 passed | bsc-implementer-4. Real data (counts
  only): Mountain View, Cupertino and Sunnyvale rebuilt by re-running the Santa
  Clara `merge` step with each city's streets: bike crashes at city corners
  Cupertino 214 -> 215, Sunnyvale 374 -> 377.

## Verdict, palo-alto-margin-2, round 2

Accepted for palo-alto-margin-2, round 2.

PAM-06 and PAM-07 are resolved by placing crashes during each county's existing merge step. I ran the documented merge with a synthetic city's street table, then ran the combine command with a second folder in a different projection. Both output projections agreed on the recovered points and retained the merge's duplicate flag, and model grouping excluded the flagged report. PAM-05 still passes. Two concurrent joins preserved the winning result and left no staging folders. All 372 targeted tests passed on the snapshot.
