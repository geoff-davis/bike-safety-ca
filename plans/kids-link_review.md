# Review: kids-link

## Current state

- Status: ready for reviewer
- Next action: review round 1
- Base commit: `1cf51fa` (PR #286's head, being merged; this branch stacks on it);
  snapshot: `/tmp/bsc-review/kids-link-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `kids-link-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4` (Claude), pane `wF:p9`,
  worktree `/home/geoff/Projects/personal/bike-safety-ca-kids-link`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-11T23:58Z`

## Handoff, round 1

- Tree: `ba33fe4c449766f1a3c0df1c16d6bbd93bf38a7d`
- Tier: Standard
- Intended behavior and acceptance criteria (asked by the user, 2026-12-11):
  1. Each "Heavily used by children" statement, in the staff report and the residents'
     report (both through `city_report._by_children`), links to the route map that shows
     the most of that corner's school trips, opened at the corner: the study's map page
     with `#lat,lon,17,<run>,` (the walkbike map reads lat, lon, zoom, run, place).
     The study is the one whose school destinations carry the most trips through the
     corner in one mode; the run is that mode's first route model. No link where no
     study or corner is known.
  2. The residents' report drops its "The counts" table (the counts are said at each
     place); the CSV download moves to the Sources section with what the file holds.
- Changed areas: `actions/facts.py` (`RouteUse.studies`, filled in `route_use` for
  school destinations; `_school_facts` takes the corners' points; new `_school_map`;
  callers `_route_facts` and the place-to-watch builder pass points);
  `site/city_report.py` (`_by_children`); `site/advocate_report.py` (`_counts`
  removed, CSV line in Sources). Consumers: facts.json gains `routes.school_map`
  (optional key; FORMAT unchanged, readers ignore unknown keys).
- Verification: `make check` | staged tree above | 1792 passed | none | bsc-implementer-4.
  Rebuilt Los Altos, Mountain View and Palo Alto facts and site from it: 8, 4 and 10
  corners get a map; a Los Altos link opened in headless Chrome shows "All schools",
  cycling, centred on the corner. Written passages still load (only the links added).
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | most trips picks study and mode | test_a_corner_heavily_used_by_children_names_the_map_with_most_of_its_school_trips | caught | |
  | no corner points: no map | same test | caught | |
  | not heavy: no map | same test | caught | |
  | badge with and without map | test_actions body test | caught | |
  | counts table gone, CSV in Sources | test_residents_report... Safe Routes test | caught | |

- Settled decisions: the "All schools" page of the study (map.html) is linked, not one
  school's page; the place part of the hash is left empty. A group of corners keeps
  no children's claim in the residents' report (as before).
- Known limitations: none known.

## Verdict, kids-link-1, round 1

- No blocking findings. With two synthetic study exports, both reports linked to the study and first mode model carrying the most school trips at the listed corner, with its coordinates and the empty place field. A station with more trips did not change the selection.
- The residents' report omits the counts table and links the CSV in Sources. The download still holds one row per listed place.
- Verification on the supplied snapshot passed 360 targeted tests and the reverse staged-diff check. The implementer's live map check is recorded above.

- Verdict: accepted
