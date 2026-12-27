# Review: walking-watch

## Current state

- Status: complete (accepted in round 3)
- Next action: none; the pull request waits for the user
- Base commit: `13d0eb750588a78d3bcad999cd65e4c090ed8882`; snapshot: `/tmp/bsc-review/walking-watch-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `walking-watch-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-walking-watch`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-27T01:54:29Z

## Handoff, round 1

- Tree: `e8dcc9b7e85867040858b9a9e8425b0e404e5365`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - The walking map follows the biking map's watching rule: a corner with a confirmed change for
    people walking leaves "More crashes than similar intersections" for four years ("Changed, still
    watching"), then its pedestrian crashes since decide. The biking map is unchanged but for San
    Francisco's two added rebuilds.
  - `config/streets/walking_answers.yaml` answers, once for each distinct confirmed change (by month
    and label), whether it counts for walking and why. A missing answer stops `rough_change --walking`.
    A change that does not count is a dated note (`not_walking`); so is each `walking_events` entry
    (Oakland's Tempo bus line, `event`).
  - San Francisco: 6th Street (Market to Howard, 2025-08) and Taylor Street (Turk to Ellis, 2024) are
    added; the one entry in both lists (Valencia at 15th, 2023-08) is now in `sf_quick_builds.yaml` alone.
  - The biking map's marks of the walking list, and the reverse, leave out corners off that list.
  - The site build stops when a walking map or its changed-corner file came from other lists or answers.
- Changed areas: `checks/{change_files,past_changes,rough_change,corner_change}.py`,
  `report/{__main__,changed,movement,walking}.py`, `site/{build,redraw}.py`, the two lists, docs, tests.
- Verification: `make check` on the staged files (this file aside): 2,929 passed, 1 skipped. Run on the
  real tables of the eight cities with lists: no biking list changes length or order; walking lists go
  265 to 252 (San Francisco), 31 to 29 (Berkeley), 12 to 11 (Mountain View), the other five unchanged. The two
  maps of San Francisco and Oakland were drawn: each map's marks of the other list match that map's own list.
  Looked at in a browser: 390 px and 1200 px (no sideways scroll, dashed rings, a tap opens "Changed corner,
  still watching"), print preview (the key names the watched corners), and a shared link to a watched
  corner (opens as on the biking map).
- Settled decisions (do not re-report):
  - Which kinds of change count, the four years, and Tempo as a note are the user's (2026-12-26).
  - Market and Howard on 6th, and Turk and Ellis on Taylor, are ends of the built stretch: `ends_here`, the lists' rule.
  - SFMTA dates Taylor only to 2024; December is used so that the watch is not cut short.
  - Answers sit in one file, not on about 1,600 corner entries.
  - The walking states are not written to a file: `corner_states.json` stays the biking map's.
- Known limitations and out of scope: a `walking_events` edit alone is not caught by the site build, as with
  `timeline_events`. The city reports and pages do not use walking yet.

## Verdict, walking-watch-1, round 1

- Tree: e8dcc9b7e85867040858b9a9e8425b0e404e5365
- WW-01 (confirmed, blocking) in checks/past_changes.py:45–69. The answer check runs after matching a site. With a confirmed, dated change at [1, 2], an empty answer map and a site lookup returning None, corners returns ([], 1) without raising. Entries without coordinates skip validation too. Validate all confirmed month/label pairs for the city before the location checks so an unanswered change stops rough_change --walking even if no intersection matches.
- WW-02 (confirmed, blocking) in report/__main__.py:304–305, report/movement.py:1407–1424 and site/build.py:6062–6072. Change a walking answer from false to true for a recent rebuild at a stand-out corner. Draw the maps before rerunning rough_change --walking. They use the old decisions, but EVENTS_FROM records the new answers. Then rerun only rough_change --walking. Both problem and map_problem return None with these current records even though the walking list still includes the corner. The biking map's OTHER can likewise be stale. Validate the walking decisions against the current lists and answers when consuming them, or bind the rendered lists to the actual walking decision file and check that binding at build time. Cover the out-of-order rebuild, including a missing decision file at render time.
- Independently verified that all 306 distinct confirmed city/month/label combinations across eight cities currently have answers, with no extras. Ran the matching and freshness helpers with synthetic inputs and checked the diff applies in reverse. I did not rerun the full suite, city builds or browser checks.
- Verdict: changes required

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/walking-watch-r2/`
- Tree: `72f4b26e9745007727be7fa7c0a31d7823be1d48`
- WW-01: fixed. `past_changes.corners` checks every confirmed change of the city against the answers
  before any is matched to a corner, those with no coordinates too. The repository test now requires an
  answer for those as well.
- WW-02: fixed by binding. Each of the two maps of a city with a walking map records a digest of both
  changed-corner files (`None` where missing) in `EVENTS_FROM["decided"]`
  (`change_files.decided`), and the site build stops when either differs from the file there now
  (`change_files.decided_problem`), for both maps, since each marks the other's list. Tests: the
  walking and biking maps drawn before the file existed, drawn before it was made again, and only one
  of them redrawn. A map of a city with no walking map records nothing new.
- Verification: `make check` on this tree: 2,929 passed, 1 skipped. Oakland's two maps were
  drawn again and hold both digests.

## Verdict, walking-watch-1, round 2

- Tree: 72f4b26e9745007727be7fa7c0a31d7823be1d48
- WW-01 resolved. I checked unplaced and coordinate-free confirmed changes with missing answers. Both raise before matching. The original WW-02 cases also passed helper checks for a missing then regenerated walking file, including redrawing only one map.
- WW-03 (confirmed by code inspection, blocking) in report/walking.py:120–130 and report/movement.py:1429–1431. The walking map reads biking membership from corner_states.json but stamps the current rough_change.json. Start with a corner on both lists. Regenerate both rough files for a new bike-only rebuild that puts it under watch for biking. Draw walking first, then biking, with the rankings unchanged. corner_states.load checks only the ranking, so walking's OTHER still includes the corner from the old biking states. The biking run replaces those states and excludes it. Both maps now have matching decision digests and the site checks the newly written biking states, so the incorrect Both marker passes. The same issue arises without a biking states file because both then uses the unfiltered standouts. Derive biking membership from the current biking decisions as for walking, or require current biking states before consuming them. Test walking-first with stale and missing biking states.
- The reverse diff check passed. I did not rerun the full suite, browser checks or city builds.
- Verdict: changes required

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/walking-watch-r3/`
- Tree: `eea1582b4edd7164982f41c9976b7cf0207d51f6`
- WW-03: fixed as suggested. `walking.both` decides the other map's list from that map's changed-corner
  file as it is now, in both directions, and no longer reads the states an earlier run wrote. The drawing
  order no longer matters, and `decided` binds both files to both maps. The test leaves old biking states
  in place, puts the corner under watch, clears it, lists it with a note, and removes the file.
- Verification: `make check` on this tree passed. On San Francisco's and Oakland's real tables,
  each map's marks of the other list equal that map's own list (234 and 252; 53 and 123).

## Verdict, walking-watch-1, round 3

- Tree: eea1582b4edd7164982f41c9976b7cf0207d51f6
- WW-03 resolved. The report command passes the opposite mode's decision file in both directions. With that argument, walking.both bypasses saved states and computes membership from the current file. WW-01 and WW-02 remain resolved. No blocking findings remain.
- Eight isolated checks passed for watching, cleared, noted and missing decisions in both directions, using the snapshot's both, changed.load and map_lists with synthetic ranking and decision stubs that fail on saved-state access. The reverse diff check passed. I relied on the handoff for the full suite and real-city comparisons.
- Verdict: accepted
