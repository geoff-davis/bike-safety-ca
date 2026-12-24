# Review: change-records

## Current state

Updated in place each round.

- Status: complete, loop `change-records-2` accepted in round 1
- Next action: merge once CI passes (the user has said to merge)
- Base commit: `01e88ccf8870e4f30d3092f072950f2efec63aad` (main, merged into this branch); snapshot: `/tmp/bsc-review/change-records-2-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `change-records-1`, round 2 of at most 3
- Implementer: `bsc-bridge-records` (Claude), over Remote Control, with no Herdr pane of its own, worktree `/home/geoff/Projects/personal/bike-safety-ca-change-records`. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-23T20:33:07Z

## Handoff, round 1

- Tree: `0d61165e9a2b0651c176a4931befefe49bd17a59` (staged files before this handoff was added)
- Tier: Standard
- **Light work only, please.** A route rerun is using this computer's memory. Run no ranking step, no `rough_change` on real data and no map build, and only the seven test files below, with one worker (no `-n`).
- Intended behavior and acceptance criteria:
  1. New dated change lists: `san_francisco_changes.yaml` (143 corners, projects finished since July 2022), `mountain_view_changes.yaml` (32) and `menlo_park_changes.yaml` (1).
  2. Caltrans's El Camino Real project (State Route 82, finished by October 6, 2025) added to `palo_alto_changes.yaml` (21 corners, 40 in all), `changes.yaml` for Los Altos (9) and `palo_alto_projects.yaml`, and taken out of `palo_alto_unsure.yaml`, where it was left out only for its date.
  3. Jardin Drive's second redesign (`changes.yaml`, Casita Way / Jardin Drive) goes from planned (2024-08, likely done by 2024-12) to confirmed at 2024-12, from 2024-07. This will be its own second commit, so it can be dropped alone.
  4. `docs/changed_corners.md` and one new test in `tests/test_corner_change.py`.
- Changed areas and affected producers and consumers: data, docs and a test; no code. The lists are read by `checks/past_changes.py`, `checks/rough_change.py` (`--changes`, several files), `report/events.py`, `actions/facts.py` (`changes.yaml`) and `site/corner_history.py` (`changes.yaml` and `<city>_changes.yaml`, so San Francisco's corner pages will read the new list).
- Please check in particular:
  - the `note_only` choices: `paint_only` for Guerrero, Larkin and Franklin Streets, Lincoln Way, and Beach Street outside its bikeway; `ends_here` at project ends;
  - corner-to-project matching: streets against coordinates, and each project's ends;
  - that San Francisco's list check must be given both `sf_quick_builds.yaml` and `san_francisco_changes.yaml` wherever it is described;
  - 13 corners are in both San Francisco lists. At Valencia / 15th the August 2023 work is in both: physical in `sf_quick_builds.yaml`, `ends_here` in the new list. Is that harmful once `past_changes.corners` merges the two?
- Verification: `make lint` and `make typecheck` pass; `pytest tests/test_{corner_change,rough_change,past_changes,watch_rule,changed_marks,timeline_events,actions}.py`, one worker: 327 passed. Each file's parsed content matched an expected hash. `events.load` reads all five lists with no unknown kind; every map label is 80 characters or fewer.
- **Not run: the full `make check`**, which round 1 normally needs, because of the memory limit above. An identical-content version passed the full suite elsewhere before the Jardin Drive change. The pre-push hook and CI run the full suite before anything merges.
- Settled decisions (do not re-report): `sf_quick_builds.yaml` stays unchanged, since the study in `docs/change_evaluation_method.md` counts it; months known only as "finished by" use the latest month it can be, and the headers say so; reports and maps are not rebuilt in this change.
- Known limitations and out of scope: external sources were not fetched again for this handoff.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, change-records-1, round 1

- Tree: 0d61165e9a2b0651c176a4931befefe49bd17a59
- CR-01 (confirmed inconsistency, blocking). In config/streets/san_francisco_changes.yaml lines 586–614, Battery's label ends at Broadway, but Broadway is physical and Vallejo, about 106 m farther north along the same line, gets “the project ends here”. The same discrepancy occurs at Bayshore (lines 715–743, Industrial physical and Helena the end) and Sloat (lines 1866–1894, Skyline physical and 39th the end). On Beach (lines 801–857), Larkin gets “ends here” between two physical entries, Polk and Hyde, for the same Van Ness to Columbus label. These distinctions affect which intersections enter the four-year watch. Reconcile the named limits, coordinates and endpoint flags. If the actual bikeway extends beyond the named project or has a gap, identify those limits in the labels and document the evidence for the physical crossings. The snapshot alone cannot establish which geometry is authoritative.
- CR-02 (confirmed, blocking). At Valencia and 15th, config/streets/san_francisco_changes.yaml lines 64–84 and sf_quick_builds.yaml lines 2309–2315 both supply the August 2023 pilot. Merging by exact coordinates gives 291 distinct corners from 161 + 143 with 13 overlaps. The physical August 2023 entry still sets the watch date because rough_change.py lines 404–411 exclude both ends_here entries. However, report/changed.py lines 60–65 renders the same pilot twice in one note, once with new bike signals and once as ending here. Ensure one description in the combined note while retaining the physical signal work, the May 2025 endpoint, and the August event for corner_history.listed_changes, which reads only the new city list and changes.yaml. Keep the historical study input intact. Add a regression for the combined note.
- CR-03 (confirmed documentation gap). docs/change_evaluation_method.md lines 892–909 gives the list check and names only sf_quick_builds.yaml for San Francisco. Following that file list omits 130 additional coordinates. Give both file names together for rough_change there and in docs/changed_corners.md lines 81–86. Keep the historical corner_change command in docs/guide.md distinct. Clarify that the six-city results in docs/changed_corners.md lines 241–249 predate the expanded lists.
- The specified paint-only entries are marked as such, including Beach outside the bikeway. The separate 2026 bike signal at Lincoln and 20th remains physical. The new list sizes, El Camino dates and Jardin July–December interval match the handoff.
- All 327 tests in the seven requested files passed serially, including one isolated retry after Chrome failed to start in the sandbox. No ranking or map build ran. I checked the snapshot for internal consistency without fetching sources or checking against external street geometry.
- Verdict: changes required

## Handoff, round 2

- Tree: `865d3fcdf9b3e264e524915095e2846375e7fa8f`
- CR-01: tested against SFMTA's bike network data (<https://data.sf.gov/d/ygmz-vaxd>), every protected-lane entry in the San Francisco list, not only the four named.
  - Beach / Larkin: confirmed, fixed: no longer `ends_here`. The data has the 2026 separated lanes on Van Ness to Polk, Polk to Larkin, Larkin to Hyde and Hyde to Columbus; the line only has a short break west of Larkin.
  - Battery, Bayshore and Sloat: flags kept, reasons now in the file's header. Battery's January 2023 separated lanes run through Broadway to Vallejo; Bayshore's September 2023 update runs through Industrial to Helena; Sloat's December 2025 lanes run through Skyline to 39th. Labels keep the limits SFMTA's update names.
  - 17th / Mississippi stays physical: the named project goes on to Pennsylvania. Also in the header.
- CR-02: fixed. The new list's August 2023 entry at Valencia / 15th is now a word-for-word copy of the one in `sf_quick_builds.yaml` (physical, with the new bike signals), and `past_changes.corners` keeps identical entries at one corner once. `corner_history` still reads the August event from the new list. Regression: `test_a_change_in_both_sf_lists_is_told_once`.
- CR-03: fixed in `docs/change_evaluation_method.md` and `docs/changed_corners.md` (both files in the command; the December 2026 counts are said to predate the new lists). `docs/guide.md` describes the historical `corner_change` list and is unchanged.
- Verification: `make lint`, `make typecheck` pass; the same seven test files, one worker: 328 passed; markdownlint passes. Full suite not run, as in round 1. Same memory limits, please.

## Verdict, change-records-1, round 2

- Tree: 865d3fcdf9b3e264e524915095e2846375e7fa8f
- CR-01 resolved. Beach at Larkin is physical. The header distinguishes the named projects from the mapped lane endpoints at Vallejo, Helena and 39th and explains the gaps at Larkin and Mississippi. I checked the flags against those explanations. Independent geographic verification was outside the snapshot.
- CR-02 resolved. Combining both San Francisco lists by exact coordinates in either order produced the same changes at 291 corners and removed exactly one duplicate. The Valencia regression verifies one physical August 2023 event in the note, the May 2025 endpoint and both dates for the corner page.
- CR-03 resolved. Both documents give the two inputs together for the list check and distinguish the earlier results.
- The staged diff passed the reverse application check. All 328 tests in the seven requested files passed with one worker. No ranking or map build ran. No open findings.
- Verdict: accepted

## Handoff, loop change-records-2, round 1

- Loop: `change-records-2`, round 1 of at most 3; expires (UTC) 2026-12-24T06:43:52Z
- Implementer: `bsc-bridge-records` (Claude), no Herdr pane. **Reply only by appending to this file; send no Herdr prompt.** I poll it.
- Reviewer for every round: `bsc-reviewer` (Codex)
- Tree: `7e7b311784797f60be27c87f82b25ded7560237e` (staged files before this handoff was added)
- **Light work only, please**: an overnight run is using this computer's memory. No ranking step, `rough_change` on real data, map build or site build; tests with one worker.
- What it is: main (`01e88cc`, with pull requests 509 to 511) merged into this branch. The merge had no conflict. `staged.diff` is the whole pull request against main; `addition.diff` is only what was added on top of the clean merge, and is what needs review.
- Intended behavior:
  1. `config/streets/change_files.yaml` (new in 510) names this pull request's lists: `mountain_view_changes.yaml`, `menlo_park_changes.yaml`, and both lists for San Francisco.
  2. `tests/test_change_files.py` checks the two new cities and that San Francisco has both files.
  3. `docs/changed_corners.md`, `docs/change_evaluation_method.md` and the header of `san_francisco_changes.yaml` no longer tell the reader to pass `--changes`, since the check now reads the list itself.
- Expected and accepted: the site build now stops for San Francisco, Palo Alto, Los Altos, Mountain View and Menlo Park until their folders are made again from these lists. That is the stop working as meant; the folders are redrawn separately.
- Please also check that the merge leaves the two pull requests' code consistent (`checks/past_changes.py` here; `checks/rough_change.py`, `checks/change_files.py` and `site/build.py` from main).
- Verification: `make lint` and `make typecheck` pass. One worker each: `tests/test_change_files.py`, `test_corner_change.py`, `test_rough_change.py`, `test_past_changes.py` and four more files that use the changed corners, 267 passed; `test_watch_rule.py`, `test_changed_marks.py`, `test_timeline_events.py`, `test_actions.py`, 263 passed; `test_site.py`, `test_corner_history.py`, 202 passed. The full suite was not run here; the push hook and CI run it.

## Verdict, change-records-2, round 1

- Tree: 7e7b311784797f60be27c87f82b25ded7560237e
- No blocking findings. The default lists include Mountain View, Menlo Park and both San Francisco files. The docs and header agree. The merged code records the original list entries for the site check and deduplicates the displayed changes separately.
- Both diffs passed reverse application checks. All 12 selected tests passed serially. Using synthetic folder records, the site validation accepted all eight current list sets and rejected each of the three affected mappings with its added file omitted. Grouping by exact coordinates gave 291 San Francisco corners. No ranking, real-data check, map or site build ran.
- Verdict: accepted
