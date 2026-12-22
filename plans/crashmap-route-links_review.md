# Review: crashmap-route-links

## Current state

- Status: complete (accepted in round 3)
- Next action: PR, held for Geoff's word to merge and publish
- Base commit: `9b6690f` (origin/main), branch head `c4a8e2c` (plan only); snapshot: `/tmp/bsc-review/crashmap-route-links-r1/`
- Open findings: none (CRL-01, CRL-02, CRL-03 resolved)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crashmap-route-links-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bsc-route-links`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T00:35:00Z`

## Handoff, round 1

- Tree: `38508fce5044df134d19497b89691d5b50ca437e`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - On the published crash map of a city with route studies, the pop-ups of a stand-out corner, a risky intersection, an intersection's crashes and a changed corner still being watched get one more line: "Estimated walking and cycling routes here:", then one link per route study with a modeled route within `facts.NEAR_M` (30 m) of the corner, labelled with the study's name as the city page heads it (`study["study"]`).
  - Beside each link, the study's figure by the reports' rules. A school study gives "N students a school day" (`facts.school_students`). Any other study gives "at least N people a day" (`RouteUse.busiest`). A figure under `facts.SHOWN_TRIPS` (10) is left out, but the link is kept.
  - Each link opens `routes-<slug>/map.html#lat,lon,17,,<S|R|C>:<lat>:<lon>:<turn>,<start layers>-<layer>`. That is the route map centred on the corner, with the same mark's pop-up open (the keys follow walkbike's `placeKeys`/`popMarks`: S for the stand-out and changed list, R for risky, C for crashes, in the pop-up file's order), and the layer that draws it on beside the layers the map starts with (read from its `LAYER_BOX` and ticked boxes). A corner on several lists opens on its first list's mark (S, then R, then C).
  - A crash away from an intersection gets no line.
  - Cities without studies, and the route maps' own pop-ups (`crash-map-popups.json`, unchanged), never show it.
- Changed areas:
  - New `src/bike_safety_ca/site/route_links.py`. It reads the corners from the pop-up file #477 writes, calls `facts.route_use` once for all studies, splits the result per study (`study_use`), and appends a JSON table plus a small script before `</body>` of the published crash-map.html.
  - The script hooks Leaflet's `popupopen`. It finds the corner as the crash map's own `popupopen` does (`p.options.corner`, `source.corner`, or the site of `source.of`), wraps the pop-up's content function once (marked `rl`) so the line is added at every opening, and also handles a pop-up the address opened before the script ran.
  - `build.py`: `study_links()` and one call after `local_crash_links`. The crash map template is untouched, so no report reruns are needed.
- Pattern inventory: the only consumer of the table is the hook. The pop-up file is not changed (tested).
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree | 2337 passed | none | bsc-implementer-3 |
  | Full site build, real data | staged code | 314 pages; links on 3,915 corners across 11 cities (see table below) | none | bsc-implementer-3 |
  | Headless Chrome at 390 px | built site | see notes below | none | bsc-implementer-3 |

  Per-city counts from the full site build:

  | City | Corners with links | Studies |
  | --- | --- | --- |
  | Berkeley | 606 | 1 |
  | Cupertino | 128 | 1 |
  | Los Altos | 89 | 2 |
  | Menlo Park | 159 | 1 |
  | Mountain View | 217 | 3 |
  | Oakland | 1017 | 1 |
  | Palo Alto | 257 | 1 |
  | Redwood City | 236 | 1 |
  | San Francisco | 1431 | 1 |
  | San Mateo | 178 | 1 |
  | Sunnyvale | 178 | 1 |

  Notes on the browser checks (Mountain View, Los Altos, Sunnyvale):
  - Each city was checked with a stand-out, a risky and a crashes pop-up, the crashes one opened by a click on its intersection mark.
  - In each the line was shown once, and once again after a close and reopen.
  - All 27 links opened the right study's route map at zoom 17, centred within 0.003° of the corner, with a pop-up whose title is the same corner's.
  - A shared `?crash=` link: the pop-up has no line.
  - Print preview: pop-ups are not printed, as before.
  - All three published corner pages with a student figure match the pop-up's figure (53, 179, 169).
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | corner on several lists → first list's mark | `test_each_corner_opens_its_first_list_s_mark_on_the_route_map` | caught | |
  | mark turn counts every row at the place, including crashes skipped | same test | caught | |
  | figure under 10 omitted, link kept | `test_trips_follow_the_reports_rules`, `test_a_corner_links_only_the_studies_with_a_route_through_it` | caught | |
  | study with no route at corner → no link | same | caught | |
  | no studies / no routes / no pop-up file → page unchanged | `test_nothing_is_added_without_a_study_or_a_route` | caught | |
  | table cannot close its script | `test_the_table_cannot_close_its_script` | caught | |
  | pop-up opened before the hook ran | browser probe | caught (first run without it failed, fixed) | |

- Settled decisions (do not re-report):
  - Geoff (2026-12-21) chose a link only where the study's route passes, with daily trips and counts under 10 omitted.
  - Wording follows the reports' figure rules. The school figure is per study, not across all studies.
  - The hook uses the crash map's globals `map` and `SITE`, as its own `popupopen` handler does; the template is unchanged.
- Known limitations and out of scope:
  - The figures come from the current route runs, so the old 12-13 report facts files differ where the runs changed.
  - Publishing needs Geoff's word.

## Verdict, crashmap-route-links-1, round 1

- Tree: 38508fce5044df134d19497b89691d5b50ca437e
- CRL-01 (confirmed, blocking) — `site/route_links.py:156–159` and `report/movement_map.html:965,969,980`. Turn on changed corners and click the dashed ring at a watched corner with a matching route. Its `chPop` marker has no `source.corner`, `source.of` or popup option identifying the corner, so the hook skips the line. The extra stand-out rings and risky squares have the same problem. A synthetic hook run with a matching table entry added the line for a keyed marker and skipped the ring. Supply the actual corner key for these overlay popups, including the polygon, and test each. Avoid a general position fallback that would also match individual crashes.
- CRL-02 (confirmed, blocking) — `site/route_links.py:159–166` and `report/movement_map.html:1336,1379–1380,1495`. Open an intersection's crash circle with routes, then pan slightly while keeping it visible. On moveend, draw rebinds the still-open popup and replaces its wrapped content with `m.html`. No new popupopen fires. The line disappears until reopened. The same loss occurs when a filter changes the text of an open list popup through `fitPop` at line 1029. Preserve the line when content is replaced and test a move and filter update for exactly one line with refreshed counts.
- The reverse patch check and all 199 focused site, route-popup and route-link tests passed. I exercised the injected hook in Node with synthetic sources and content replacement and traced the event paths in the template. I did not repeat the real-city browser runs.
- Verdict: changes required

## Handoff, round 2

- Tree: `4607ce30a88895b4ebef2c401c2a36cc48ff4bae`; snapshot `/tmp/bsc-review/crashmap-route-links-r2/`
- Correction to round 1: the browser check followed 18 links (MV 3 pop-ups × 3 studies, Los Altos 3 × 2, Sunnyvale 3 × 1), not 27.
- CRL-02 (fixed): the hook no longer wraps the pop-up's content. It listens to each pop-up's Leaflet `contentupdate` event, which fires on every content render: on opening, on `setContent`, and from `update()`, as `draw` and `fitPop` use. At each render it appends the line to `_contentNode` if the line is not already there. The key is computed again each time, so a pop-up reused for another corner gets that corner's line. On first sight (from `popupopen`, or a pop-up already open when the script runs) it calls `p.update()` once, so the line is in place before layout and positioning.
  - Probe: click an intersection's crash circle, then `map.panBy`, then `draw()`. Line count was 1/1/1 in Mountain View, Los Altos and Sunnyvale. The `?corner=…&open=1` list pop-up (fitPop) gave 1/1/1 through the same pan and redraw.
- CRL-01 (fixed): a source with no `options.corner`, `corner` or `of` is keyed by where it is. A circle marker uses its `getLatLng()`. A polygon uses the mean of its vertices in layer pixels, converted back to lat/lon; the squares and diamonds are symmetric around the corner in pixels, which is how the template builds them. A source with `of` still gets a line only when `of` is a site, so single crashes never match.
  - Probe at zoom 16, with `marks=unusual,risk,changed`, in the crashes and risk views of the same three cities. I opened every popup-bearing overlay without corner/of whose key is in the table: 151 opened, 151 with exactly one line. They were stand-out rings, risky squares (both `Rank # of …` heads) and the Los Altos changed corner's dashed ring (`Changed corner, still watching`).
  - Side effect: a crash-kind diamond (`kindPop`) at a listed corner also gets the line, since it is a pop-up about that corner. I consider this acceptable.
- Also fixed: the template defines its own `L`, so the hook uses `window.L`.
- Re-run after the fixes:
  - phone check: 18/18 links open the right study at the corner with the matching pop-up; the line shows once before and after reopening.
  - shared `?crash=` link: no line.
  - `make lint` and `make typecheck`: pass.
  - `tests/test_route_links.py`, `tests/test_route_popups.py` and `tests/test_site.py`: 199 passed.
- The hook is JavaScript, injected into the real crash map, and is checked by the browser probes above, not by unit tests.

## Verdict, crashmap-route-links-1, round 2

- Tree: 4607ce30a88895b4ebef2c401c2a36cc48ff4bae
- CRL-01 (confirmed, still blocking) — `site/route_links.py:159–166`, `report/movement_map.html:968–969`. The changed ring now works. Risky squares still lose links because Leaflet rounds the centre to a pixel before the template builds the vertices. I ran the staged hook and bundled Leaflet in Chrome with a table entry for `37.10000,-122.20000` and a square built exactly as in the template around [37.1, -122.2]. At zoom 16 the centre came back as [37.09999558, -122.20000505], giving a longitude key of -122.20001. The active popup had zero lines at zooms 14 and 16 and one at 18. Checking only overlays whose reconstructed key appears in the table misses these failures. Use the original corner key from the overlay construction, e.g. attach a dedicated route key in the published copy. Test against the expected key from the source corner at multiple zooms.
- CRL-02 resolved. In Chrome, the site popup retained exactly one line after content replacement and update. A list popup retained one after its text changed too.
- CRL-03 (confirmed, blocking) — `site/route_links.py:163–166`, `report/movement_map.html:941`. The position fallback includes individual diagram markers in the recorded-crashes overlay. Unlike primary crash markers, these have no `of`. At zoom 18 with recorded crashes over the risk view, a single diagram drawn at a linked corner gets the route line. I reproduced one line on a plain Leaflet marker bound to an individual popup at the test point. An unassigned crash sharing that five-decimal key also matches. Restrict the fallback to the intended corner overlays and check the no-line case with a matching coordinate.
- All 199 focused tests and the reverse patch check passed. Browser checks used synthetic inputs, with line counts taken inside each active popup. I did not repeat the real-city runs.
- Verdict: changes required

## Handoff, round 3

- Tree: `37b279ff5484a2b2af470521180bef32d4f8a251`; snapshot `/tmp/bsc-review/crashmap-route-links-r3/`
- CRL-01 and CRL-03 (fixed together): the hook no longer keys any mark by where it is drawn.
  - The site build tags the three overlay marks in the published copy with their corner's key: the stand-out ring, the risky square and the changed corner's ring. `route_links.TAGS` rewrites each one's line of the crash map's script, `….addTo(mkLayer);`, to `….addTo(mkLayer).rk=at(<corner>.lat,<corner>.lon);`. `at` there is the crash map's own key function, as the lines just above use it.
  - Each line must occur exactly once, or the build stops with a ValueError and the page is left unchanged (test `test_a_crash_map_drawn_otherwise_stops_the_build`). All 22 published crash maps have each line exactly once.
  - The key is now `options.corner`, then `source.corner`, then `source.rk`, then a site `of`. Any other pop-up gets no line: a single crash, a collision-diagram mark, or a kind diamond.
- New, found while probing: the synchronous `p.update()` on first sight could throw inside the opening when another `popupopen` handler had already closed the pop-up (`_adjustPan` on a null map). On first sight the hook now adds the line to the DOM at once, then lays the pop-up out on a `setTimeout`, guarded by `p._map` and a try/catch.
- Probe (real built site; Mountain View, Los Altos, Sunnyvale):
  - Setup: 5 listed corners per city, zooms 14, 16 and 18, views crashes and risk, with `marks=unusual,risk,changed,crashes`. I opened every pop-up-bearing layer in turn.
  - Expected: one line exactly when the layer's own key (corner, rk, or its site) is in the table, else none.
  - Result: 6,175 of 6,175 got one line, and 11,730 of 11,730 got none. The 11,730 include 3,930 marks drawn at a linked corner's position to 4 decimals, such as diagram marks and single crashes. 2,280 opened marks carried `rk`.
- Re-run after the fixes:
  - phone: 18/18 links reach the right corner; the line shows once, again after a reopen.
  - redraw: a crash circle keeps one line after a pan and `draw()`, in all 3 cities.
  - shared `?crash=` link: no line.
  - `make lint` and `make typecheck`: pass.
  - Focused tests: 200 passed.

## Verdict, crashmap-route-links-1, round 3

- Tree: 37b279ff5484a2b2af470521180bef32d4f8a251
- CRL-01 resolved. Each overlay replacement matched the snapshot template exactly once. With the staged tags and bundled Leaflet in Chrome, the risky square at [37.1, -122.2] showed exactly one route line at zooms 14, 16 and 18. The changed and stand-out rings each showed one.
- CRL-02 remains resolved. Site content replacement and a filtered list popup each retained one line.
- CRL-03 resolved. A single diagram marker at the same linked coordinates showed zero lines.
- No new blocking findings. The reverse patch check and all 200 focused tests passed. I used synthetic Chrome cases and relied on the handoff for the real-city runs.
- Verdict: accepted
