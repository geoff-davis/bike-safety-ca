# Review: new-maps

## Current state

- Status: awaiting review
- Next action: none
- Base commit: `7c33c2b`; snapshot: `/tmp/bsc-review/new-maps-1-r1/`
- Open findings: none
- Decisions needed from the user: the merge and the publish

## Loop

- Loop ID and round: `new-maps-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-new-maps`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-28T03:54:52Z`

## Handoff, round 1

- Tree: `f5810eb780c7f82a6a69e01b4b4ce85a588fb4b6`
- Tier: Light
- Intended behavior: the site is built from the maps redrawn on 2026-12-27 for all 22 cities
  (`site/cities.yaml`, one folder per city), and the how-to guide's pictures and the shared
  link's picture are retaken from the present pages, with `share: alt:` saying what the new
  picture shows (biking and walking maps of Berkeley side by side).
- Changed areas: `site/cities.yaml`, `site/images/how-to/*.png`, `site/images/share.png`.
- Verification: `make check` | staged tree apart from this file | 3,085 passed, 1 skipped, exit 0 | run by
  bsc-implementer. The new folders were compared with the ones before: crashes, rankings and
  lists are the same but for changes already on main (crash cause names, San Francisco's
  street changes). The implementer looked at every picture.
- Settled decisions (do not re-report): the how-to pictures show the demo city's made-up
  crashes. The share picture is of published map views and carries the TIMS and CCRS credit.
- Known limitations and out of scope: the folders are under `output/` and cannot be shown to
  the reviewer. Nothing is published here.

## Verdict, new-maps-1, round 1

- Tree: f5810eb780c7f82a6a69e01b4b4ce85a588fb4b6
- Findings: None. All 22 city folders are distinct and retain their previous prefixes with the new 2026-12-27 date. The six demo pictures match the guide. The 1200 × 630 share card shows both Berkeley maps as described and includes the TIMS, CCRS and OpenStreetMap credits.
- Verification: All eight staged file hashes match the diff. Eight focused site tests passed. The generated folders were outside review scope, so I could not verify their contents or rebuild the live site.
- Verdict: accepted
