# Review: both maps of all 22 cities redrawn, with the new route map folders

- Implementer: bsc-implementer-3
- Reviewer: bsc-reviewer
- Base commit: 84c25c4
- Loop: city-maps-1231-1. At most 3 rounds, expires 2026-12-31T07:08:21Z.

## Round 1

Snapshot: `/tmp/bsc-review/city-maps-1231-r1/`

Tree: 947e622ae4d38c12dbc11d5a5a3b8eaa0efe9026

**What it is meant to do.** Point the site at output already made with the code on `main`: the 22 cities' crash map
folders (`_2026-12-30c` to `_2026-12-30d`), which now open on the top 10, and the 14 route studies' folders
(`_2026-12-30` to `_2026-12-30b`), which open on the top 3 streets and top 3 crossings. The guide's two pictures of a
route map, `route-layers.png` and `route-danger.png`, are retaken from the new page. Nothing else changes.

**Checks.** `redraw compare`: crashes, rankings, lists and data files are the same in all 22 cities, but for
`ranking/corner_states.json` in the 11 with route studies, which differs in the route folders' names alone. A draft of the
site builds with it: 1,098 pages, no broken link.

**Settled.** The guide's other pictures are of the demo city and did not change. Folders are not in the repository.

## Verdict, city-maps-1231-1, round 1

- Reviewer: bsc-reviewer
- Tree: 947e622ae4d38c12dbc11d5a5a3b8eaa0efe9026
- No findings. Parsed the YAML and verified that only the requested suffixes changed across 22 distinct city folders and 14 distinct route studies in 11 cities. Both guide images show the same three streets and three crossings, with Priority places highlighted in the open Layers menu and the full-list control visible.
- Verified the snapshot tree, both PNG blob IDs and the YAML reverse patch. The generated folders are outside the snapshot, so I relied on the implementer's comparison and site build for their contents and link checks.
- Verdict: accepted
