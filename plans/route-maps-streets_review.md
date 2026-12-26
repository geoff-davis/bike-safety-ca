# Review: route-maps-streets

## Current state

- Status: accepted in round 1
- Next action: none
- Base commit: 96f1b8d97f80751a4b5870def17926e99b658a38 (main 09eee19 with pull request 543's accepted commit on top); snapshot: `/tmp/bsc-review/route-maps-streets-r1/`
- Open findings: none
- Decisions needed from the user: none for the review; the merge waits for pull request 543

## Loop

- Loop ID and round: `route-maps-streets-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-routes1225`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-26T01:24:21Z

## Handoff, round 1

- Tree: 5b02338c3b78f05b3e3a78458eb8772b3637e88d
- Tier: Small
- Intended behavior: point the site at the 14 route map exports of 2026-12-25 and at the 22 city folders redrawn on 2026-12-25 (suffix f), and replace the how-to guide's two route map pictures. No code changes.
- Changed files: `site/cities.yaml`, `site/images/how-to/route-layers.png`, `site/images/how-to/route-danger.png`. Three cities' street tables (Fremont, Richmond, Santa Clara) were refreshed in new folders before the redraw.
- Verification, all run by the implementer:
  - Route exports, old against new: `routes_problems` empty for all 14; every manifest, `flows.parquet` and `site.json` identical; in the 232 map pages the only data difference is a new `count` on each traffic danger place.
  - `make redraw` compare step: 22 cities, 16,618 crashes; crashes, rankings, lists and data files the same but for STUDY (the streets view's data). In the route cities `corner_states.json` differs only in the route folder names it records.
  - Street tables: the same five streets in the same order; one street per city is one recorded crash lower, a crash since marked a duplicate. All 22 maps shade, each street's crashes adding up to its count.
  - The public site builds (328 pages): the same 921 file addresses as the live build, 254 corner pages, no private report files, noindex kept; the publishable check passes.
  - Browser at 390 and 1200 px: the streets view in seven cities at seven zooms, 98 views, no name over another or over a control; four route pages with and without the traffic danger layer.
  - `make check` on this tree runs beside the review and must pass before the commit.
- Settled decisions: one publish for the route maps and the streets view; the demo pictures the script also retakes are left as they were.
- Known limitations and out of scope: the folders under `output/` and the route exports are not in the snapshot, by rule.

## Verdict, route-maps-streets-1, round 1

- Tree: 5b02338c3b78f05b3e3a78458eb8772b3637e88d
- No findings. Verified 22 distinct city folders ending in 2026-12-25f and 14 distinct route exports ending in 2026-12-25/site. Only the date or suffix changed in each path. The YAML diff applied in reverse in check mode.
- Both PNG blob IDs match the diff. I inspected both images against the guide. They show the same school, cycling mode and trip limit, first with the intended checkbox highlighted and then with the ranked streets and crossings marked.
- The external folders and exports were outside the review scope. I did not independently run the build or make check. The handoff requires make check to pass before commit and PR 543 to merge first.
- Verdict: accepted
