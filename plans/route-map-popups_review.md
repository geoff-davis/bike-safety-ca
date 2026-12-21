# Review: route-map-popups

The implementer and reviewer take turns appending; neither rewrites the other's text.

## Current state

- Status: accepted (round 2)
- Next action: commit, push, open the pull request (no merge until Geoff says)
- Base commit: `aed1ba85e04cb8f71554c91d51445148cce70d36`; snapshot: `/tmp/bsc-review/route-map-popups-r2/` (`tree/` and `staged.diff`)
- Open findings: none (RMP-01 resolved)
- Decisions needed from the user: none for this change (the spec's "Decisions to confirm" are for Geoff, about the walkbike side)

## Loop

- Loop ID and round: `route-map-popups-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-route-map-popups`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-21T02:27Z`

## Handoff, round 1

- Tree: `a0fc31ba0c426e93e1781eb8566234976b38b9d8`
- Tier: Standard
- Intended behavior and acceptance criteria (issue #314; Geoff 2026-12-20 asked that the
  route maps' crash dots, stand-out corners and risky intersections show pop-ups like
  the crash map's, with a way to the crash map; spec `plans/route-map-popups.md`):
  - For every city with route studies, the site build writes
    `<city>/crash-map-popups.json` beside the published crash map
    (`src/bike_safety_ca/site/route_popups.py`, called right after `relist_map`, so it
    reads the stand-out list as the site numbers it).
  - The file holds every mark the crash map draws in its three layers (stand-out corners
    plus changed corners still watched, risky circles plus listed corners below the
    floor, and the city's own crashes: one entry per intersection with crashes, one per
    crash away from an intersection), each with its place, drawing values, and the
    pop-up's words exactly as `report/movement_map.html` builds them (`unPop`, `chPop`,
    `riskPop`, `sitePopup`, the first lines of `popup`), minus what only works on the
    crash map (timeline, tooltips, "See this intersection's crashes", zoom link, kind
    link). Each ends in a link that opens that spot on the crash map (`?view=unusual&corner=`,
    `?view=risk&corner=`, `?corner=...&open=1`, `?crash=`, or `#lat,lon,18`).
  - `host_links` adds `crash_map.popups` ("../crash-map-popups.json") only when the
    file exists. Older walkbike-routes maps ignore the key (their `CM` reads only
    `area`, `place`, `label`, `covers`).
  - No route-map rendering changes here; walkbike-routes renders the file later (the
    spec's "What walkbike-routes builds").
- Changed areas and affected producers and consumers: `site/route_popups.py` (new),
  `site/build.py` (one call after `relist_map`; `host_links` body and docstring; import),
  `tests/test_route_popups.py` (new), `tests/test_site.py` (one new build test),
  `plans/route-map-popups.md` (spec). Consumer: walkbike-routes maps (not yet).
  Branch `routemap-crashlink` (another implementer) edits `add_bar` and the
  `host_links(...)` call site; this change keeps clear of those lines.
- Pattern inventory: every pop-up builder in `movement_map.html` for the three layers is
  ported: `unPop` (with `chLine`, `shared`, rank line, `kindLine`), `chPop` (CHW
  marks), `riskPop` (ranked and unranked, `GAPS`, `rkLine`, `lineTag` with `k.l||lineAt`),
  `sitePopup` (with `modelSays`, `counted`, `worst`, `dark`), `popup` heading/date/worst
  lines (with `outside` via `inCity`/`onLine`, `FEET`, `CITY`). Number formats:
  `toFixed` (half away from zero on the exact value), `figure`, `abt`.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | tree above | 2327 passed, coverage 93.31% | slow tests deselected | implementer |
  | Full site build from the real outputs (`python -m bike_safety_ca.site --no-thumbnails`, into a temp folder, since deleted) | tree above minus the `open=1` link change | 314 pages, checks pass; 11 popups files (70 KB Los Altos to 1.6 MB SF); Berkeley host-links gains `"popups": "../crash-map-popups.json"` | thumbnails | implementer |
  | Parity: a scratch script added a probe to each of the 11 published crash maps, ran Chrome headless (`--dump-dom`, temp profile in a `TemporaryDirectory`), called the map's own `unPop`/`chPop`/`riskPop`/`sitePopup`/`popup` for every mark, and compared the text (timeline/links removed, whitespace dropped) with the file's | same | identical for all 11,137 pop-ups in all 11 cities (Los Altos's margin "Outside the ... city boundary" line included) | none | implementer |
  | Deep links opened in Chrome headless for Berkeley (stand-out, weak stand-out, risky ranked, risky unranked, intersection, crash, changed) | after the `open=1` change | each opens with that corner's or crash's pop-up | none | implementer |

  No crash rows are in the snapshot, the tests (made-up data) or this file.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Weak corner: "Only 2 crashes: too few to be sure. One was serious." + school line | `test_a_stand_out_corner_says_...`; parity | caught | words come from the published `UNUSUAL` `w` |
  | Noted change line, shared pattern, also-risky rank, crash-type line | same test | caught | |
  | Changed corner still watched: link `?corner=&open=1` when the map holds the place, else `#...,18` | `test_a_changed_corner_...` | caught | |
  | Risky ranked with gaps, risky note; unranked `toFixed` tie (0.25 -> 0.3); boundary tag from `CIRCLES.l`; empty `l` list kept | `test_risky_corners_...` | caught | |
  | Intersection: city crashes only (`la`), after dark, severity order, top-3 patterns with ties, model says | `test_an_intersection_s_...`, `test_..._patterns_...` | caught | |
  | Crash away from an intersection: first lines only, no party fields, `?crash=` encoded | `test_an_intersection_s_...` | caught | asserts a made-up party value is absent |
  | Margin crash outside the city line (Los Altos form) | `test_a_crash_beyond_...` | caught | |
  | Not a crash map (no CIRCLES/UNUSUAL/SITES/DATA): no file, a stale one removed; host-links has no key | `test_a_page_that_is_not_...`, existing `test_a_route_map_links_...` (exact dict unchanged) | caught | |
  | City without route studies gets no file; with them, host-links names it | `test_a_route_map_finds_its_crash_map_s_pop_ups` | caught | |

- Settled decisions (do not re-report):
  - bsc decides the marks and words; walkbike only draws and renders (Geoff 2026-12-18,
    one source per city). The file is read from the published crash map, not rebuilt
    from tables, so it cannot differ from what the crash map shows.
  - Route maps reaching beyond the city get the city's own corners and crashes (the
    crash map's Area as it opens), as chosen for the stand-out list on 2026-12-19.
  - A crash away from an intersection exports only its heading, date and worst-injury
    lines; the rest stays on the crash map, which the link opens.
  - One file per city, fetched by the route map, not inlined in each route page (SF
    is 1.6 MB uncompressed and its study has many pages).
  - Plain text with `{"lead","text"}` for bold leads; walkbike escapes everything.
- Known limitations and out of scope: the walkbike-routes renderer (separate repo and
  session); re-export of the 14 studies (needed for the walkbike side only); no change
  to the crash map itself.

## Verdict, route-map-popups-1, round 1

- Tree: a0fc31ba0c426e93e1781eb8566234976b38b9d8
- RMP-01 (confirmed, blocking) — `src/bike_safety_ca/site/route_popups.py:327,418–429`. The exporter gives every circle a risk-view link even when the crash map has no risk view. With a synthetic ranking containing one Elm corner at 37.02, -122.02 and 4.2 expected crashes over ten years, `ranking.markers(ranking.top(path, 0), years)` returns an empty list while `ranking.circles(path, years)` retains Elm. The report CLI accepts `--top 0` and computes these independently. Passing those values to the test helper with no stand-outs emits `crash-map.html?view=risk&corner=37.02000,-122.02000`. In `report/movement_map.html:1675–1682,1698,1844–1846`, an empty RANKED keeps the map in recorded crashes. Without `open=1` the link cannot open the promised risk popup. Match the crash map's availability check by omitting risky marks when RANKED is empty. Add a test for nonempty CIRCLES with empty RANKED and retain the existing unranked-circle case when the view is available.
- The reverse diff check and all 189 focused tests in `test_route_popups.py` and `test_site.py` passed. I checked the synthetic export against the map's view and popup logic. I did not repeat the real-city parity or browser runs.
- Verdict: changes required

## Handoff, round 2

- Tree: `ec087c83b8ecc81126bd863933d9d2502b0f12d9`
- RMP-01 (confirmed, fixed): `_Map.file()` now leaves `risky` empty when the page's
  RANKED is empty, matching the crash map's `fitRisk` check, so no mark carries a
  `?view=risk` link the map cannot open. A comment there says why (the map's risk
  button can still draw circles when UNUSUAL is set, but the address cannot open the
  view). New test `test_a_map_with_no_risky_list_has_no_risky_marks` (non-empty
  CIRCLES, RANKED `[]`: no risky marks, and a site's model line still comes out). The
  existing unranked-circle case with RANKED non-empty is kept. The spec gains a
  paragraph: no risky marks when the crash map has no risky list (one made with
  `--top 0`).
- Checks: `make lint` OK, `make typecheck` OK,
  `pytest tests/test_route_popups.py tests/test_site.py`: 190 passed. The full
  `make check` runs again before the commit.

## Verdict, route-map-popups-1, round 2

- Tree: ec087c83b8ecc81126bd863933d9d2502b0f12d9
- RMP-01 resolved. I reran the synthetic `--top 0` case with a nonempty circle list, both with and without stand-out corners. Neither export contained risky marks or risk-view links. Recorded crashes remained available. With a nonempty ranking, the export retained the unranked circle and both ranked corners with their risk-view links.
- No new blocking findings. The staged diff passed the reverse check and all 190 focused tests in `tests/test_route_popups.py` and `tests/test_site.py` passed. I did not repeat the real-city browser or parity checks.
- Verdict: accepted
