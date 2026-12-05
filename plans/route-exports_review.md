# Review: route-exports

One file per task or PR. The implementer and reviewer take turns appending; neither
rewrites the other's text. Move to `plans/archive/` when the task completes.

## Current state

Updated in place each round.

- Status: complete (accepted in round 1)
- Next action: commit and pull request
- Base commit: `41cad67`; snapshot: `/tmp/bsc-review/route-exports-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `route-exports-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-route-exports`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Sent (UTC): `2026-12-04T20:03:06Z`; expires (UTC): `2026-12-04T21:03:06Z`

## Handoff, round 1

- Tier: Small
- Intended behavior and acceptance criteria:
  - `site/cities.yaml` names walkbike-routes' two new exports (Los Altos downtown
    and Mountain View schools, both `2026-12-04`) in place of the `2026-12-03`
    ones. They carry the new map page (walkbike-routes #92, #93) and a later
    guide with three more pictures. The other three exports are not yet replaced.
  - The site's guide to the route maps comes from the newest export that has one
    (`route_guide`). An export says only the day it was built, and all five say
    the same day, so the first listed won the tie: the site would have kept the
    earlier guide. Of exports built the same day, the one whose `site.json` was
    written last now wins; a later day still beats a later file time.
- Changed areas and affected producers and consumers: `route_guide` in
  `src/bike_safety_ca/site/build.py`, used by `maps_guide_page` and by the copy of
  the guide's pictures in `build`; `site/cities.yaml`; one new test in
  `tests/test_site.py` (imports `os` and `types`).
- Pattern inventory: `route_guide` is the only place that picks one export among
  several by `built`.
- Verification:
  - `make check` | staged tree on `41cad67` | lint clean, mypy clean, 816 passed | slow tests deselected as usual | bsc-implementer
  - The real site built from this tree into a scratch folder: the maps guide has
    the later guide's 18 pictures and names the new "Copy link to this view".
    A new route map looked at in headless Chrome at 320 and 390 with the site's
    bar: no sideways scroll; with every layer turned on, the copied link reopens
    at the same centre, zoom, route model and layers; the Destination menu's link
    (built by the map from the retargeted file name) opens the other map with the
    same route model and layers. `retarget_map` needed no change: it rewrites the
    file name only and the map adds the rest. | bsc-implementer
- Condition inventory: not required (Small).
- Settled decisions (do not re-report):
  - The file time is a tie-break only. A time written in the export would be
    better and is a request for walkbike-routes, not part of this change.
- Known limitations and out of scope: three maps (Los Altos schools, Palo Alto
  schools, San Francisco stations) are still the earlier page, so the guide
  describes two controls those maps lack until their exports are replaced. The
  exports themselves are outside the repository and outside the snapshot.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Review, round 1 of 3

Loop `route-exports-1`. Verdict for round 1 **Accepted**.

I verified that the staged config points Los Altos downtown and Mountain View schools to the two December 4 exports and keeps the three other paths. I exercised the staged export loader and guide selector with synthetic manifests in both city orders. On the same build date, the later `site.json` wins and supplies both the Markdown and its pictures. A newer build date takes precedence over a later file timestamp, and exports without a guide are skipped. The handoff records the implementer’s checks against the real exports.

## Second loop: the merge with main

- Loop ID and round: `route-exports-merge-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Sent (UTC): `2026-12-04T20:46:04Z`; expires 60 minutes later
- Snapshot: `/tmp/bsc-review/route-exports-merge-r1/`; `staged.diff` is the staged
  tree against `origin/main` (`54805f7`), that is, this branch's change as it will
  land.

## Handoff, merge loop, round 1

- Tier: Small
- What this is: `main` gained #92 to #95 since this branch was accepted. Bringing
  it in gave one conflict, in the imports of `tests/test_site.py`: this branch
  added `import types` where `main` added `from collections.abc import Callable`.
  Both lines are kept. Everything else merged without conflict, `route_guide` in
  `build.py` among it.
- Verification: `make check` on the merged tree: lint clean, mypy clean, 831 passed.

## Review, merge loop, round 1 of 3

Loop `route-exports-merge-1`. Verdict for round 1 **Accepted**.

The resolved imports keep `os` and `types` for the export test and `Callable` for main’s hospital-page test. Each appears once, and the test module compiles. I checked the two configured export paths and exercised the merged guide selector with synthetic manifests. Build date takes precedence, the later `site.json` selects the guide and pictures on the same day, and reversing the city order gives the same selection.
