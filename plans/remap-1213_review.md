# Review: remap-1213

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `6fc9243`; snapshot: `/tmp/bsc-review/remap-1213-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `remap-1213-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-remap-1213`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T08:02Z`

## Handoff, round 1

- Tree: `bbb279bcaef80d05b3ad3f947be72b39fb4b3d77`
- Tier: Small
- Intended behavior:
  - `site/cities.yaml`: the 22 city folders move from `output/<p>_r3_2026-12-12` to
    `output/<p>_r3_2026-12-13`, copies of the old ones with the crash map step re-run
    from main (no refit), so the baked maps carry PR 353's US spelling. The 14 route
    studies move from walkbike-routes' `_2026-12-13` exports to its `_2026-12-13b`
    re-render. Nothing else in the file changes.
  - `site/images/how-to/*.png`: all ten guide pictures retaken with
    `scripts/guide_screenshots.py` (eight from the made-up demo city; the two route
    pictures from Berkeley High's page in a site built with the real config).
  - `scripts/guide_screenshots.py`: the walkbike route page's Layers panel now starts
    closed behind a `#laybtn` button, so the first route picture opened nothing and
    boxed a hidden checkbox. `ROUTE_BOX` now clicks `#laybtn` when `.lbox` is not
    open before boxing the layer. `ROUTE_ON` is unchanged (it ticks the layer and
    hides the panel).
- Verification: `make check` 1876 passed. All 22 map step runs reported ok; each new
  map is about 12 KB larger than its old one (the template changes merged since), the
  same for every city, and none still says "travelling". A site build with
  `--reports` from the new config wrote 57 pages. I looked at the city-page,
  route-layers and route-danger pictures: the panel is open with "Where routes meet
  traffic danger" boxed, as the guide's alt text says. The guide's quoted corner
  figures (Miramar Avenue / North Mills Avenue: 6 crashes, about 1.4 typical, 5 of
  one pattern) match what the script printed.
- Settled decisions (do not re-report): the walkbike exports still say "modelled" in
  a few places; that is walkbike-routes' text and is fixed there. Nothing is
  published.

## Verdict, remap-1213-1, round 1

- No blocking findings. All 137 site tests passed. The configuration changed only the 22 city folder dates and 14 route export suffixes as specified.
- Verified all ten PNGs against the staged blob IDs and inspected the pictures. The first route image shows the intended layer outlined and the second shows ranked places. A Node simulation confirmed the script opens a closed panel once and leaves an open panel alone.
- The external exports and regenerated city folders were outside the snapshot. I did not independently rebuild from those folders.
- Verdict: accepted
