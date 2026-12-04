# Review: sf-routes

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `073f233`; snapshot: `/tmp/bsc-review/sf-routes-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `sf-routes-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-sf-routes`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T19:21:13Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior (Geoff asked for San Francisco's station routes on the
  site, with crash layers):
  - `site/cities.yaml`: San Francisco gets `routes:` naming
    walkbike-routes' export `sf_stations_2026-12-04b/site` (12 stations:
    nine BART, three Caltrain; both crash layers, credited to TIMS and CCRS).
  - `_noun`: a study whose destinations are all of one kind is named by it
    (`PLURALS`: school to schools, station to stations), otherwise
    "destinations"; so the city page and bars say "Routes to all stations".
- Verification: `make check` | 073f233 + this change | exit 0, 815 passed |
  implementer. Real site built: 13 SF maps (largest 13.4 MB, under the 25 MB
  limit), every Destination-menu link resolves, every map credits TIMS and
  CCRS; city page shows "Routes to all stations" and "Routes to each of the
  stations (12)".
- Settled decisions: crash layers included (Geoff).

## Review, round 1 of 3

Loop `sf-routes-1`. Verdict for round 1 **Accepted**.

The staged city config points San Francisco to `sf_stations_2026-12-04b/site`. I exercised the staged destination and link helpers with a synthetic 12-station study, confirming the joint map label, all 12 destination links and the destination count. School-only studies retain their labels, and mixed, unknown and unspecified kinds use “destinations.” The route-map breadcrumb uses the same noun helper. The handoff records the implementer’s real-export checks for menus, crash-layer credits and file sizes.
