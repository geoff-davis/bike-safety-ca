# Review: map-header

## Loop

- Loop `map-header-1`, round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`), worktree `../bike-safety-ca-map-header`; reviewer `bsc-reviewer-2` (pane `wF:p6`); started `2026-12-08T04:07:58Z`, expires `2026-12-08T05:07:58Z`.
- Base `43f9d35`; snapshot `/tmp/bsc-review/map-header-r1/`.

## Handoff, round 1

- Intended behavior: redesign spec v2, section 14, Maps, first bullet: "Header 52px: back arrow, title with the city below it, menu button." At 480px and narrower, the site bar that `add_bar` puts on every map page (crash map and route maps) becomes that header: a back link to the step before the map (the trail's second-to-last crumb: the city page for the crash map and a study's map of all routes, that map for one destination's map), the map's title (the trail's last step) with the city (its first step) below, and the site's links behind a menu button. Wider, the bar is unchanged: `.map-head` and `.menu` are hidden.
- Changed: `site/build.py`: `MAP_HEADER_STYLE` (every rule under `#site-bar`, since map pages have their own styles), `_map_head`, icons; `_menu` takes the button's contents (default "Menu", so the pages are unchanged); `add_bar` adds both. The menu summary is an icon with a visually hidden "Menu". The bar is `position:relative; z-index:1100` so the open menu sits over Leaflet's panes and controls. `tests/test_site.py`: crash map and route map header assertions.
- Coordination (settled): bsc-implementer owns the crash map and will hide the map's own title row at <=480px only when `#site-bar` is present, and lays out its bottom sheet against exactly 52px. The route maps' own header is walkbike-routes'.
- Checked in Chrome, with the map in a 390px and a 320px iframe (headless Chrome's window has a 500px floor, so window-size alone does not give a phone viewport): `matchMedia('(max-width:480px)')` true, bar height exactly 52px on the crash map and a route map, page scrollWidth equals the viewport, menu opens over the map below the bar.
- Verification: `make check` | staged | passed (exit 0, 1126 passed) | bsc-implementer-2.

## Verdict, round 1 — accepted

Reviewer `bsc-reviewer-2`, loop `map-header-1`. No blocking findings.

In Chrome, synthetic crash, all-routes and destination maps using the staged bar produced a 52px header at 320px and 480px without horizontal overflow. The back links resolved to the expected relative targets. The menu opened above a simulated Leaflet layer, closed on Escape with focus returning to its summary, and closed when focus moved to the map. The desktop breadcrumbs and links returned at 481px and 900px. The bar was hidden in the crash map's printing state. The implementer reported `make check` passed with 1,126 tests.
