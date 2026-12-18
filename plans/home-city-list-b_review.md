# Review: home-city-list-b

The implementer and reviewer take turns appending; neither rewrites the other's
text.

## Current state

- Status: complete (accepted in round 2)
- Next action: commit, push, open the pull request; merge waits for Geoff
- Base commit: `c7f7807eae8c348f67ea5dcf8a3e088e3dbebd3a`; snapshot: `/tmp/bsc-review/home-city-list-b-r1/`
- Open findings: none (HCLB-01 fixed in round 2)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `home-city-list-b-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HVhAGyJcPXEvG4NHf`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T00:15Z`

## Handoff, round 1

- Tree: `a744520cfa1f29f641652b230d064a85b3165c73`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff picked "option B" for the
  home page's city list; the problem was that on a phone each county folded
  into a button, so the only links visible were "Bike injuries treated in
  hospital, X County", making hospital reports look like the site's only
  content):
  1. The section is "Cities" (`<h2 id="cities">`, id kept: the task menus'
     no-script action and the coverage line's "More" link go there). Intro,
     counted at build time (`_cities_intro`): "N cities, grouped by county.
     Bike injury crashes police recorded in each city, with its crash map,
     risky intersections and, for K cities, walking and cycling routes." A
     part every city has drops its "for K cities". A link to `#hospital`:
     beside the heading on a wide screen ("Hospital figures by county ↓"),
     under the intro on a phone ("Looking for hospital figures? They're by
     county, below.").
  2. Phone (≤480 px, where the table already became rows): no folding;
     home.js's fold code and its CSS are removed. County heading is a small
     uppercase muted label. Each city: name and "N crashes" (the word added by
     CSS `::after`, only on a non-empty cell) on line one; years, Map,
     Intersections, Routes or "No routes yet" on line two (4-column grid).
  3. Desktop: one table as before; each county's header row has no hospital
     link and reads "Alameda County · 6 cities". The California row group is
     gone (moved to item 4).
  4. New `<section class="hospital">` after the list (and after the "compare
     cities" line), `<h2 id="hospital">`, so old `#hospital` links still land:
     soft green panel, the given text, then pill links (min-height 44px) for
     California first, then each listed county that has a hospital report.
  5. The coverage note (`_coverage`) moved from the intro to a fine-print
     paragraph right under the table; "the table gives each city's years"
     became "each city's years are given with it" since a phone shows rows,
     not a table.
  6. The "Find bicycle injury figures" task card is unchanged.
- Changed areas: `site/build.py` (`_county_group`, new `_cities_intro`,
  `_hospital_section`, `home_page`, the routes dash's words now "No routes
  yet"), `site/home.js` (fold removed), `site/style.css`, `tests/test_site.py`.
  Consumers: only the home page. `search.js` is untouched.
- Verification: `make check` | staged tree above | 2004 passed | slow
  deselected | bsc-implementer-5. Looked at it in headless Chrome
  (`site.build.thumbnail`) built from the real site config into a temporary
  folder: at 390 px every county and city shows, no row overflows
  (Berkeley's "1,318 crashes" fit after moving the count into the 4th
  column), the two hospital links switch correctly; at 1280 px the table
  with "· N cities" heads and the panel with 10 pills in two rows; print
  preview (`pdf.print_url`) shows the table and the panel cleanly, no cut
  rows. The crash map is not touched.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Some cities ranked/routed, some not | test_the_site_has_a_page_per_city... ("for 1 city, risky intersections and, for 1 city, walking and cycling routes") | caught | |
  | Every city ranked, some routed | real-config build: "risky intersections and, for 11 cities, walking..." | probe | |
  | No ranked or routed city | not exercised | | reads "with its crash map." |
  | County without hospital report | test asserts `county/other` absent from panel | caught | |
  | `_coverage` empty (no years) | `note` guard, no empty `<p>` | not exercised | |

- Settled decisions (do not re-report): one table with a row group per county
  on desktop (not a table per county as the mockup drew it), so columns line
  up; desktop keeps the existing dash for a missing map (the mockup's "Not yet
  studied" text is not required); the count after the county name is hidden
  on a phone, as the mockup shows; the bar beside the count is hidden on a
  phone.
- Known limitations and out of scope: no publishing; the site's own preview
  is not rebuilt.

## Verdict, home-city-list-b-1, round 1

- HCLB-01 (confirmed, blocking) in `src/bike_safety_ca/site/style.css:421–439`. In Chrome with the staged stylesheet and Public Sans, render a ranked city with 2014–2025, 1,318 crashes and all three links. At 320 CSS px only the beginning of “crashes” is visible. At 360 px its end extends past the viewport. A city without routes wraps “No routes yet” across three lines at 320 px and two at 360 px. Both rows fit at 390 px. The years, Map and Intersections size the first three tracks, leaving the count confined to a narrow fourth track with nowrap. Give the first line independent space for the right-aligned count and tighten the second line at narrow widths. Verify both row variants at 320, 360 and 390 px without horizontal scrolling.
- The staged diff matched the snapshot. All 159 site tests passed. I used the project thumbnail helper with synthetic rows. I did not rebuild the real site or independently check print output.
- Verdict: changes required

## Handoff, round 2

- Tree: `b6dad397d8007d2d395be5589a84f1251fcd8ff2`; snapshot `/tmp/bsc-review/home-city-list-b-r2/`
- HCLB-01, fixed: a phone row is now a flex row, not a grid, so the first
  line's space is its own. Order: name (`order: 1; flex: 1 1 0`), crashes
  (`order: 2`, right-aligned), then the row's `::after` (`order: 3;
  flex-basis: 100%`) as the line break, then years and links (`order: 4`,
  each `white-space: nowrap`), so a link that does not fit moves whole to a
  third line rather than breaking inside. Gap tightened from .9rem to .7rem.
- Verification: `site.build.thumbnail` of the real-config home page at 320,
  360 and 390 px: no horizontal overflow; "1,318 crashes" fits on line one at
  each width; at 360 and 390 px years + Map + Intersections + Routes or "No
  routes yet" fit on one line; at 320 px the last link drops whole to a third
  line. `make lint`, `make typecheck`, `pytest tests/test_site.py` (159
  passed). Test `test_phones_show_each_city_s_years_on_a_line_of_their_own`
  now checks the order rules and that no rule targets the years cell.

## Verdict, home-city-list-b-1, round 2

- HCLB-01 resolved. In Chrome with the staged stylesheet and synthetic rows, “1,318 crashes” fits beside the city name at 320, 360 and 390 CSS px. At 320 px “No routes yet” moves intact to a third line. At 360 and 390 px it fits beside the years and links. The routed rows fit on two lines at all three widths. No clipping or overlap was visible.
- The staged diff matched the snapshot and all 159 site tests passed. I used the project thumbnail helper and did not independently rebuild the real site or check print output.
- Verdict: accepted
