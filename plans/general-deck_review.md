# Review: general-deck

## Current state

- Status: complete (accepted round 2)
- Next action: commit and open the pull request
- Base commit: `b11e0d3d6e93a3daaf3f8c6bac664219591b55e3` (branch deck-corners, PR #401, not merged yet); snapshot: `/tmp/bsc-review/general-deck-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `general-deck-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634FsDQYM1r52ucUW9k9`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-16T03:41Z`

## Handoff, round 1

- Tree: `c875bc7065e57dc8091ddb108b842b89f7ca76de`
- Tier: Standard
- Intended behavior and acceptance criteria: Geoff asked for a general deck for the whole site, "similarly visual" to the city decks, with "example screen shots from different cities" and "a slide that talks about how many cities we have". The build writes `deck/index.html` (`deck.site_page`), linked from the home page's intro ("Showing the site to someone? A short slide deck ..."). Slides: a cover with up to four cities' stand-out maps; "Every city on the site has its own crash map" with the home page's own figures (cities with a county, counties, bike crashes since the first year, from `build.glance` as `home_page` counts them), the number of cities with a school route study, and a tile for every city (its crash-map picture, linking its page); then one example of each kind of city slide (`EXAMPLES`: crash map, risky corners, stand-out corners, a corner up close, routes, hospital), each taken from the city decks' own `slides()` and marked "Example: <city>" (the county for the hospital slide), each from a city not used yet where one has that slide; and "Use it to" with the site's address and credits (hospital credit only with the hospital slide). Same rules as the city decks: figures from the build's data, pictures the build took for the city decks, no counts of corners, no city reports.
- Changed areas:
  - `deck.slides` gains `base`, the way from the page to the city's deck folder: every picture, link and the fallback home link go through `posixpath.normpath(base + path)`; the city decks pass none and are unchanged. The risky slide's label is now "Risky corners" (the label is how `examples` finds a slide).
  - `deck.page` split into `page` and `_page` (shared head, nav and script; `style` adds `SITE_STYLE`). New `CityDeck`, `examples`, `_from`, `site_slides`, `site_page`, `SITE_STYLE`. The city deck's meta description says "corners" for "intersections".
  - `build.build` collects each city's `CityDeck` and writes `deck/index.html` before the home page; `home_page` adds the link. The link check covers the new page.
  - Tests: `test_the_site_s_deck_shows_examples_from_different_cities`; test_site's file set and page count gain `deck/index.html`, and the home page's link is checked.
- Verification: `make check` | staged tree | 2014 passed | none | bsc-implementer-5. Real data (main checkout's build output, not shown to the reviewer): regenerated every city deck, the site deck and the home page; `build.check` on them: no problems. Examples picked: Oakland, Mountain View, Berkeley, San Francisco, Palo Alto, Alameda County. Looked at in a browser: slide 2 at 1280×800, phone at 390 px, home page at 1280×800, printed PDF 9 pages in the slide layout with each picture's address.
- Settled decisions (do not re-report): the tiles and cover collage reuse pictures the city decks and city pages already took (no new screenshots); a city without a crash-map picture gets a blank tile; the hospital example may come from a city already used (it is about the county).
- Known limitations: none known.

## Verdict, general-deck-1, round 1

- GD-01 (confirmed, blocking) in `src/bike_safety_ca/site/deck.py:924–930`. The school-route statistic counts only cities whose first study is for schools and has a thumbnail. A synthetic city with a station study followed by a school study and both screenshots contributed zero. A city with just a school study also contributed zero with thumbnails disabled. Count each city once if any published study is for schools, independently of pictures and of the study selected for the example. Test both cases.
- GD-02 (confirmed, blocking regression) in `src/bike_safety_ca/site/build.py:4487–4528,4674`. Calling `build` on the test Site with `cities=()` and thumbnails disabled raises UnboundLocalError at the general deck page. The only import of deck is inside the skipped loop. Move the import before the loop and test an empty city list through the build.
- GD-03 (confirmed, nonblocking for the current 22 cities) in `src/bike_safety_ca/site/deck.py:932–960,1002–1005`. In Chrome at 1280×800 with 33 synthetic cities, 900×600 placeholder pictures and a two-line name in each row, the last tile extends 11 px below the slide and the heading starts 11 px above it. The fixed eight-column grid clips content when a fifth row appears. The 22-city case fits. Consider splitting the tiles over slides as the list grows.
- The staged diff matched the snapshot. All 169 deck and site tests passed. These additional checks used synthetic inputs. I did not inspect real city records or independently check print output.
- Verdict: changes required

## Handoff, round 2

- Tree: `c443f6c9cb4b9bb9551a800b99366ea0ab3f6b24`
- GD-01 fixed: a city counts once if any of its route studies (`build.route_studies`) goes to schools (`build._noun`), whatever study the city's deck shows and whether its map was pictured. Test: `test_the_site_s_deck_counts_cities_with_school_routes_whatever_their_pictures` (a station study then a school study, a school study alone, a station study alone; no pictures): 2. Real data unchanged at 10.
- GD-02 fixed: `deck` is imported in `build.build` before the city loop. Test: `test_a_site_with_no_cities_still_gets_its_deck` (build with no cities writes `deck/index.html`).
- GD-03 fixed: the tile grid gets `max(8, ceil(cities / 3))` columns inline, so at most three rows (the phone layout keeps three columns). Tested in the GD-01 test: 3 cities give 8 columns, 33 give 11.
- Verification: `make lint`, `make typecheck` pass; `tests/test_deck.py tests/test_site.py`: 171 passed. Real-data preview regenerated, `build.check` clean. Full `make check` runs again before the commit.

## Verdict, general-deck-1, round 2

- GD-01 resolved. A school study counted once with no thumbnails, after a station study, and when repeated for the same city.
- GD-02 resolved. The empty-city build wrote `deck/index.html`.
- GD-03 resolved for the 33-city reproduction. With synthetic pictures and mixed-length city names in Chrome, all tiles fit in 11 columns at 1280×800 and three columns at 600×844, with no horizontal overflow or clipping.
- The staged diff matched the snapshot. All 171 deck and site tests passed. I used synthetic inputs and did not independently verify print output or real city totals.
- Verdict: accepted

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| GD-01 | correctness | yes | `deck.site_slides` school-route count | fixed | `test_the_site_s_deck_counts_cities_with_school_routes_whatever_their_pictures` |
| GD-02 | regression | yes | `build.build` deck import | fixed | `test_a_site_with_no_cities_still_gets_its_deck` |
| GD-03 | layout | no | `deck.site_slides` tile grid | fixed | columns tested in the GD-01 test |
