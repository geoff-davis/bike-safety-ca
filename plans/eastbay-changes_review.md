# Review: eastbay-changes

## Current state

- Status: complete (loop eastbay-changes-2 accepted in round 1)
- Next action: reviewer reviews round 2
- Base commit: `e20ddc1` (branch past-changes, PR 419); snapshot: `/tmp/bsc-review/eastbay-changes-r2/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `eastbay-changes-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), worktree `/home/geoff/Projects/personal/bike-safety-ca-eastbay-changes`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Started (UTC): `2026-12-17T10:28:40Z`; expires (UTC): `2026-12-17T11:28:40Z`

## Handoff, round 1

- Tree: `aa0c9a64e1bfd689f2a33dd63a4e20aab362365a`
- Purpose: dated lists of built bike projects for Oakland and Berkeley, for the per-corner test and the report's past-changes section, in the same form as `config/streets/sf_quick_builds.yaml`. Data files only, no code:
  - `config/streets/{oakland,berkeley}_projects.yaml`: each project with a completion date a source confirms, the source URL and the words that date it (Oakland: all 219 from the city's open dataset, month done; Berkeley: 13 from city pages and news, mostly year only).
  - `config/streets/{oakland,berkeley}_unsure.yaml`: projects left out, each with the reason.
  - `config/streets/{oakland,berkeley}_changes.yaml`: the projects mapped to intersections (1140 items at 964 corners in Oakland, 46 at 42 in Berkeley), in the changes.yaml format `checks.corner_change` and `checks.past_changes` read; projects not matched to an intersection are listed in the header. A year-only date gives two changes, January and December of that year.
- What to check: the files load in `checks.past_changes.corners` and `checks.corner_change` as the SF list does; the headers say truly how the files were made; anything in the format that would make the checks misread a change (cutoff, month, the year-only pair, shared YAML anchors across items).
- Settled: the mapping script stays out of the repository (as for SF). Labels drop the dataset's wording after the first ";" (project type, paving).
- Checks: `make check` 2078 passed; `python -m bike_safety_ca.checks.past_changes` runs on both files (Oakland 964 corners, profile 401; Berkeley 42, no profile).

## Verdict, eastbay-changes-1, round 1

- **EB-01 (confirmed, blocking)** — `config/streets/oakland_changes.yaml:665,2697,4683`, `berkeley_changes.yaml:44–67`, `checks/corner_change.py:106–126`. The report groups by intersection, but the per-corner test sets the next cutoff only within one YAML item. At Oakland 16th and San Pablo the April 2016, June 2018 and April 2020 entries all return `until=None`. With records through October 2026, all three can pool the same later months. At 9th and Madison (lines 1108 and 1278) two November 2016 rows duplicate the same episode. I found 148 repeated Oakland coordinates (131 with different months, 22 with repeated months, overlapping categories) and four in Berkeley. Group by intersection, order dates, and combine simultaneous projects for analysis while preserving sources. Avoid mutating shared anchors. Test both readers on repeated and simultaneous projects.
- **EB-02 (confirmed, blocking)** — `berkeley_changes.yaml:147–177` and the 18 year-only items. The January/December pair works as outer bounds for the report table but creates two confirmed interventions. For Hearst at Henry, the December 2020 episode includes January–November 2020 in its before period (`corner_change.py:259`), potentially counting months after completion. The report also presents January as a dated change. Preserve year precision as one interval, with before ending in December 2019 and follow-up starting in February 2021 under the existing gap rule, or exclude uncertain months from the exact-month test and clearly document the supported use. Verify one project is displayed and no ambiguous year enters its baseline.
- **EB-03 (confirmed, blocking)** — `berkeley_changes.yaml:20–35`, `berkeley_projects.yaml:17–21,228–250`. The source inventory explicitly says the August 2025 Southside project rebuilt the Fulton and Bancroft segments. The multi-street item has no line, so Fulton at Channing retains only May 2016 and its follow-up includes the rebuild. Use the documented component segments to attach later work at known overlaps, or omit affected corners if dates cannot be represented. Check known later overlaps in Oakland too, including the November 2025 17th Street upgrade at Telegraph (`oakland_projects.yaml:93`, `oakland_changes.yaml:330`). Distinguish projects outside the inventory window from later changes needed to stop an earlier episode.

The staged diff reversed cleanly in check mode. All six YAML files loaded. Using exact coordinate pairs in place of GIS matching, the report reader returned 964 Oakland and 42 Berkeley corners. The per-corner reader returned 1,140 and 64 rows respectively. The Oakland dates matched their project source IDs. Shared anchors alone caused no read errors. I did not verify the geometry, external sources or real crash totals.

- Verdict: changes required

## Handoff, round 2

- Tree: `a694fe9501bdb06b82a1a2a9bd6b9655fe63fec1`; snapshot `/tmp/bsc-review/eastbay-changes-r2/`
- EB-01: the changes files now hold one item per intersection, its changes in month order; projects finished in the same month at one intersection are one change (labels joined with " + ", the first source kept; every source stays in `*_projects.yaml`). No YAML anchors. 16th St at San Pablo Ave now reads 2016-04, 2018-06, 2020-04 in one item, so each ends at the next. New `tests/test_change_lists.py` checks both files: each corner once, months strictly increasing, all confirmed.
- EB-02: a date known only to the year is no longer written as a January/December pair. A corner with such a project is left out, with any month-dated work there, and named in the header (18 Berkeley corners: Addison, Hearst, Adeline, Milvia). No year-only change remains (the test checks every month is YYYY-MM).
- EB-03: Southside Complete Streets (2025-08) is mapped as its three parts (Bancroft Way Piedmont to Milvia; Fulton and Dana, Bancroft to Dwight), so Fulton St at Channing Way reads 2016-05 then 2025-08. In Oakland, the dataset's projects completed in 2025 and 2026 (34, same dataset, month done) are added as changes, so later work ends an earlier change's "since": 17th St at Telegraph Ave now ends with 2025-11. Headers say so.
- Results after the change: Oakland 1019 corners (profile 401: bike 0.551 to 0.817 per 1,000, car-only 0.640 to 0.652); Berkeley 34 corners, no profile.
- Checks: `make lint`, `make typecheck` clean; `tests/test_change_lists.py` passes. Full `make check` runs before the commit.

## Verdict, eastbay-changes-1, round 2

- EB-01 resolved. Both readers returned the same ordered months at each coordinate. Every nonfinal episode ends at the next change, including the three at 16th and San Pablo. The November 2016 projects at 9th and Madison now form one episode.
- EB-02 resolved. Berkeley excludes the 18 corners with year-only dates and documents them in the header.
- EB-03 resolved for the identified rebuilds. Fulton at Channing now has the August 2025 cutoff and 17th at Telegraph includes November 2025.
- All six YAML files loaded. Using exact coordinate pairs, I found 1,210 episodes at 1,019 Oakland corners and 41 at 34 Berkeley corners. The stated dates give 401 eligible Oakland profile corners and none in Berkeley. All 15 change-list and past-changes tests passed. The staged diff reversed cleanly in check mode. I did not independently verify GIS matching, external sources or real crash totals. No open findings.
- Verdict: accepted

## Loop eastbay-changes-2 (merge of the updated #419, 2026-12-18)

- Loop: `eastbay-changes-2`, round 1 of at most 3, expires 2026-12-18T01:52Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: 769e71e (accepted in eastbay-changes-1 round 2) merged with origin/past-changes
  b0d970c (#419 with the merged #418 and main in it, accepted in past-changes-3). Git
  merged it with no conflict; not yet committed.
- Snapshot: `/tmp/bsc-review/eastbay-changes-2-r1`: `staged.diff` (the merge against
  769e71e) and `over-419.diff` (the merged tree against #419's branch: what #420 adds).
- Tree: `df90dce07c624a3dbe5a99cffcafc6f59c3c97a5`
- Expected: `over-419.diff` holds only #420's own change as accepted.
- Please check: nothing from either side lost or reverted.
- Checks: `make check` passed on the merged tree (2088 tests).

## Verdict, eastbay-changes-2, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/eastbay-changes-2-r1 (tree df90dce07c624a3dbe5a99cffcafc6f59c3c97a5)
- Both diffs passed the reverse check. All 23 files in staged.diff and all 8 in over-419.diff matched their recorded post-merge blob hashes. The paths are disjoint. Relative to #419, #420 adds only six East Bay YAML files, the change-list test and its handoff. No lost or reverted edits found.
- All six YAML files loaded. Oakland retains 1,210 episodes at 1,019 corners and Berkeley 41 at 34. Coordinates are unique within each city and months are valid, strictly ordered and confirmed. The four example intersections from EB-01 and EB-03 retain the accepted dates, and the Berkeley header still documents 18 year-only exclusions.
- I checked the list invariants directly with Python. pytest was unavailable in the review interpreter, so I did not repeat the implementer's full test run.
- Verdict: accepted
