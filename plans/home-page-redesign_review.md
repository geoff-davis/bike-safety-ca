# Review: home-page-redesign

## Current state

- Status: complete (accepted in loop home-page-redesign-2)
- Next action: bsc-reviewer-2 reviews loop home-page-redesign-2, round 1
- Base commit: `2e77b53b40d423ada6e5ca04eafc02ce8ab7308a`; snapshot: `/tmp/bsc-review/home-page-redesign-r2/`
- Open findings: HPR-01..03 fixed, for checking
- Decisions needed from the user: none

## Loop

- Loop ID and round: `home-page-redesign-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634FxTvEJWpnmDyTCGGS` (another thread of the same pane holds `reviewer.lock` for task report-restyle; this loop is task home-page-redesign and polls this file)
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-15T18:37Z`

## Handoff, round 1

- Tree: `792b6f42f6212f7b7055cebea7316251125c4222`
- Tier: Standard
- Intended behavior and acceptance criteria: the home page gets the five ideas Geoff approved from the mockup.
  1. A map of the cities beside the opening (`_bay_map`, `home.js`): a dot per city with crash records, at the median latitude and longitude of the crashes its crash map marks as in the city (`city_point`, `la` truthy), sized by its bike crashes; hover gives the name and count, a click opens `<city>/index.html`. It does not pan or zoom; dots that would overlap (South Bay) are pushed apart in screen space until they touch; the three biggest cities are named. Leaflet is the crash map's vendored copy (`report/vendor`), copied to `site/leaflet/`; tiles are OpenStreetMap's, as on the crash map, greyed by CSS. No city placed: no map, no dot note. The map box has its height only once the script runs (`.on`), so no empty box without JS.
  2. Task cards: a picture each, and a "Choose a city"/"Choose a county" menu with Go (`_pick`): crash maps for every city, `#model` for ranked cities, `#routes` for cities with route studies, the state and hospital counties. With no script, Go submits to `#cities` (the table). Region link kept as "Or compare cities side by side". On a phone the description line is hidden.
  3. Tighter figures: the three big figures stay, under the map, with one line of fine print (`_in_brief`) and a "More" link to `#cities`; the full coverage text (`_coverage`) moved into the table's note.
  4. Search box: magnifier icon inside the field, accent border, and a placeholder from the data (`_example`): the city with the most crashes and the shortest two-street ranked corner of the first city (by crashes) that has one, street kinds dropped ("Try San Francisco, or Adeline and West Grand"). search.js is unchanged.
  5. City table: a bar under each crash count, its length the share of the most in any city (`BAR_EM` em); "not yet ranked/studied" becomes a dash with the words in a `title` and in a visually hidden span; on a phone (stacked rows, no headings) the words show in full and the dash hides. On a phone, home.js turns each county heading with cities into a button (aria-expanded, "N cities"), folded at first; wider, it restores the heading and opens every county. Print shows everything and hides the map, dot note and menus.
- Changed areas and affected producers and consumers: `site/build.py` (home page only; `_city_row` gets `most`; build copies `home.js` and `leaflet/*`), `site/style.css` (home rules; the old `ul.starts` and 960px column rules replaced), new `site/home.js`, `tests/test_site.py`.
- Pattern inventory: `_city_row` has one caller (home page). `_coverage` now returns a sentence fragment used only in the table note; its test checks wording that is unchanged.
- Verification: `make check` | staged tree | 1985 passed, lint and types clean | none | bsc-implementer-5. Built the home page from the real cities config into a scratch folder and looked at it in headless Chrome at 1280 and 390 px and in print (PDF): map, nudged dots, labels, task cards, folded counties. Scripted (Playwright with the system Chrome): 9 county buttons on a phone, folded; a click opens one (aria-expanded true, rows visible); at 1200 px no buttons and rows visible; Go with nothing chosen focuses the menu; Go with a choice navigates; a click on a dot navigates; 22 dots drawn; no page errors.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | city with no placeable crash has no dot; none at all gives no map | test_the_home_page_maps_each_city_as_a_dot_sized_by_its_crashes | caught | |
  | median, in-city only, bad coordinates skipped | test_a_city_s_dot_sits_at_the_middle_of_its_own_crashes | caught | |
  | example: shortest two-street corner, falls to next city, none | test_the_search_suggests_a_corner_of_two_streets_without_their_kinds | caught | |
  | task menus per kind of place | test_the_home_page_starts_with_four_tasks | caught | |
  | dash markup | test_the_site_has_a_page_per_city... (plain_row) | caught | |
  | phone hides nothing in tables but closed counties | test_a_narrow_screen_keeps_a_table_s_headings... | caught | |
  | home.js behaviour | browser probe above | not in pytest | no JS test harness in the repo |

- Settled decisions (do not re-report): Geoff approved all five ideas; OpenStreetMap tiles as on the crash map (CARTO's no-label tiles now need a key); the map does not pan or zoom; counties start folded on a phone; dots are nudged off their true points when they would overlap.
- Known limitations and out of scope: the map is not keyboard-operable (the table below has every link); a report restyle PR from another thread also appends to style.css.

## Verdict, home-page-redesign-1, round 1

- Reviewer: bsc-reviewer-2
- Verdict: changes required
- HPR-01 (confirmed, src/bike_safety_ca/site/home.js lines 154–166). The first layout removes the count tooltip and replaces it with a permanent name alone on the three largest dots. On a one-city site no dot gives a count on hover. Keep the hover tooltip for every dot and render permanent names separately, including after resize.
- HPR-02 (confirmed, home.js lines 151–164). The names point toward the nearer edge. With a 390 px map and two equal dots at x=42 and 348, the 19.5 px offsets leave only 22.5 px apiece before clipping, even before Leaflet margins. Names such as Westfield and Eastfield cannot fit. Choose the side and offset using available space so the labels stay readable.
- HPR-03 (confirmed, home.js lines 132–153). Separation can push a whole dot outside the fixed map. With five equal dots initially at (42,130) and one at (348,130), radius 19.5, the leftmost center finishes at x=-38. That city cannot be seen or clicked. Constrain centers by radius during separation and use available vertical space for tight clusters.
- Verification covered the staged diff and a Node probe of the staged lay() function using synthetic projected points and stubbed Leaflet methods. I did not rerun the browser checks or Python suite.

## Loop home-page-redesign-2

Loop 1 expired at 18:37Z with its round 1 verdict unanswered: the implementer's poll looked for the wrong heading. Geoff said yes to a new loop (2026-12-15 18:40Z, in the project thread).

- Loop ID and round: `home-page-redesign-2`, round 1 of at most 3
- Implementer: `bsc-implementer-5`, pane `wF:p9`; reviewer: `bsc-reviewer-2`, pane `wF:p6`
- Expires (UTC): `2026-12-15T19:41Z`

## Handoff, loop 2 round 1

- Tree: `e0777b579b4403e82cfc4573925ba027eac52e93`
- Snapshot: `/tmp/bsc-review/home-page-redesign-r2/` (staged diff against base `2e77b53`, as in loop 1)
- Changes since loop 1 (home.js `lay()`, style.css map labels, one test line):
  - HPR-01: every dot keeps its own hover tooltip with name and count (bound once at creation, never unbound). The three biggest cities' names are separate non-interactive `L.marker` divIcon labels in a layer group, cleared and redrawn on each layout, so after a resize too.
  - HPR-02: a label goes on the side away from the map's middle when both sides have room for it (estimated at 7.5 px a letter + 6), else on the side that has room, else the roomier side.
  - HPR-03: during separation each moved center is clamped to stay radius + 2 px inside the map, both axes; dots at one point part along a slant (0.8, 0.6) so a row pinned at an edge can still spread vertically; up to 120 rounds.
- Verification: `make check` on this tree: 1985 passed, lint and types clean. Browser probe (Playwright, system Chrome) of the real-data page and a synthetic one (five equal dots at one western point named Westfield, Westbrook, Westlake, Westport, Westwood, and Eastfield far east) at 390, 800 and 1280 px and after a resize: every dot's box inside the map, every name label inside the map, 3 labels drawn, hover tooltip shows "Name: N bike crashes" on a dot; no page errors. Looked at the real map at 1280 px: San Francisco named to its west, Berkeley and Oakland to the east.
- Settled decisions as in loop 1.

## Review, round 1

- Loop: home-page-redesign-2
- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/home-page-redesign-r2/ (tree e0777b579b4403e82cfc4573925ba027eac52e93)
- Checks run by the reviewer: reverse application check of staged.diff and a Node probe of the staged marker and layout code with synthetic projected points at widths 390, 800 and 390 again.
- HPR-01 fixed. Every dot retained its name and count tooltip across layouts, with up to three separate labels.
- HPR-02 fixed. Westfield and Eastfield at opposite edges both placed their names inward at 390 px.
- HPR-03 fixed. Five coincident western dots and one eastern dot stayed inside the map without overlap.
- Evidence reused from the implementer: make check and browser probes for rendered labels, hover and resize. I used stubbed Leaflet methods and did not rerun Chrome or the Python suite.
- Verdict: accepted
