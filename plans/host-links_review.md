# Review: host-links (#314, bike-safety-ca side)

## Current state

- Status: complete (accepted round 1)
- Next action: commit, PR, merge on Geoff's word
- Base commit: `091950deaae42d653f8f6d0133d326dc7a2986ae`; snapshot: `/tmp/bsc-review/host-links-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `host-links-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-host-links`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T03:28Z`

## Handoff, round 1

- Tree: `ddbb5874799ef8c0b0310799166b9f749a61618d`
- Tier: Standard
- Intended behavior and acceptance criteria: issue #314, the site's side. walkbike-routes (its PR 195, `docs/site-export.md` "Links to a crash map") reads a `<script type="application/json" id="host-links">` block inside the host's `<div id="site-bar">` and links each place on "Where routes meet traffic danger" (and the side panel) to the host's crash map. The build now puts that block into the bar of every copied route map (the joint map and each destination's map): `{"crash_map": {"area": "../crash-map.html", "place": "../crash-map.html#{lat},{lng},{zoom}", "label": "<City> crash map", "covers": [[S, W], [N, E]]}}`. `covers` is the bounding box of the crashes in the city's crash map table (`_map_rows`, rows with finite numeric `lat`/`lon`, bools rejected); left out when the table cannot be read. JSON is written with `json.dumps` and `</` replaced by `<\/`. The crash map already opens on `#lat,lng,zoom` (movement_map.html line ~519, `HASHED`). `site/cities.yaml` points the 13 route studies at the re-rendered `_2026-12-13` exports, which read the block.
- Changed areas: `site/build.py` (`_coordinate`, `host_links`, `add_bar(extra=...)`, the route-study loop in `build`); `site/cities.yaml` (export paths); `tests/test_site.py` (two new tests; one count of `</script>` in an existing test goes from 2 to 3 because the bar now holds the block, with a check that the block appears once).
- Pattern inventory: `add_bar` is called for the crash map (no block, unchanged) and for route maps in two places (joint map, each destination map): both get the block. Pages without the slot keep returning early, unchanged.
- Verification: `make check` | staged tree | 1865 passed | none | bsc-implementer-5. Real site built into a temp folder from these configs (`python -m bike_safety_ca.site --no-thumbnails`): build checks pass, 225 of 225 route pages carry the block, `covers` sane for all 13 studies. A real Mountain View route map with the block, loaded in headless Chrome: the side panel shows "Recorded crashes: Mountain View crash map" linking `../crash-map.html` with the police-records/different-source/not-safe note.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | rows with bad lat/lon left out of covers | test_a_route_map_links_its_places_to_the_city_s_crash_map | caught | `{"lat": True, "lon": 5}` row |
  | no readable crash table → no covers | test_host_links_cannot_close_their_script_and_need_no_table | caught | |
  | `</` in city name escaped | same | caught | |
  | crash map's own bar has no block | first test | caught | |

- Settled decisions (do not re-report): no new `site.json` field is read (spec); every city on the site has a crash map (the build already stops otherwise), so the block is always written; `covers` from all rows of the map's table (the map's own data extent), not only those marked in the city; `mountain_view_caltrain` is not added (not on the site today).
- Known limitations and out of scope: pop-up links per place are drawn by the walkbike-routes map, not tested here; publishing is held by Geoff.

## Verdict, host-links-1, round 1

- No blocking findings. All 129 site tests passed. In a synthetic build the joint map and two renamed destination maps each contained one host-links block pointing to the correct city crash map. The place template produced the latitude, longitude and zoom order the crash map reads.
- Bounds included valid rows outside the city and excluded invalid coordinate pairs. Empty, malformed and wholly unusable tables omitted covers. All 13 configured study paths use the December 13 exports.
- Review covered the host side. The external route renderer and real exports were outside the snapshot. The publishing hold remains in effect.
- Verdict: accepted
