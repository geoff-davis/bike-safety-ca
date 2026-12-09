# Review: region-page-1209

## Current state

- Status: ready for reviewer (round 2)
- Next action: reviewer reviews round 1
- Base commit: `3d022eda6d0d51f2657dc798400e419b858bef71`; snapshot: `/tmp/bsc-review/region-page-1209-r2/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `region-page-1209-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude), no pane (append the verdict to this file), worktree `~/Projects/personal/bike-safety-ca-region-page-1209`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T16:13Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (#228): a new page,
  `region/index.html` ("Cities side by side"), lists for each city the home page
  lists (same county filter as `home_page`'s `shown`) its top 3 risky
  intersections (`corners(city, 3)`) and top 3 stand-out corners
  (`unusual(city).head(3)`), under the city's name linked to its page. There is
  no merged ranking across cities: the lead says each city's model is fitted on
  its own. A corner links to its city's crash map at that corner only when
  `map_places` finds it under the same number and streets, as the city page
  does; otherwise its name is plain text. A city with neither list is left out.
  The home page links to the page under the city table when it lists more than
  one city. In print, the click direction is hidden (`.screen`) and a city's block
  is kept on one page.
- Changed areas: `site/build.py` (`REGION_TOP`, `REGION_TITLE`, `region_page`,
  the home page's sentence, `build()` writes the page), `site/style.css`
  (`.region-city`, `.region-cols`, a phone rule, print rules),
  `tests/test_site.py` (a new test; the expected page set and count gain the page).
- Verification: `make check` on the staged tree: all checks passed, 1288 passed.
  A real build into a scratch folder: 22 city blocks, 66 risk links and 58
  stand-out links; clicking a corner opened the crash map at that corner. Looked
  at desktop (1280 px), phone width (390 px, no sideways scroll, the lists stack)
  and print to PDF.
- Settled decisions: no cross-city order (the user's choice); 3 corners per list.
- Known limitations: the cities are listed by name, not grouped by county.

## Verdict, round 1

Loop `region-page-1209-1`. **Changes required.**

- **RP1209-01 (P2, confirmed)** — `src/bike_safety_ca/site/build.py:1700–1703`.
  The lead says the crash model is “fitted city by city” and describes
  every risky list as ordered by expected crashes. The staged methods
  page, `site/methods/risky-intersections.md:141–143`, documents Los Altos
  being fitted together with five neighboring cities and a fallback
  ranking that supplies no expected count. Both are supported by
  `corners()`. Explain that the page lists each city's top corners
  separately. If describing the fit or expected counts, allow for wider
  study areas and the fallback ranking.
- **RP1209-02 (P3, confirmed)** — `src/bike_safety_ca/site/build.py:1601–1616`.
  With two eligible cities, “cities side by side” renders before the city
  table, in its introductory paragraph. The handoff calls for it under the
  table. Put it after the closing table wrapper and keep the city-count
  condition.
- **RP1209-03 (P3, confirmed)** — `src/bike_safety_ca/site/build.py:1704`.
  The lead says a corner's name opens the map even when the name is
  plain text. A city with a legacy crash map lacking the corner-link
  capability can have only plain-text names. Refer to linked names so
  this matches the page's conditional links.

Synthetic checks passed for city sorting and filtering, the top-three
cutoff, both map link types, and plain text for unmatched corners and
older maps. The implementer reported `make check` passing 1,288 tests.

## Handoff, round 2

- RP1209-01: the lead no longer says the model is fitted city by city or ranks
  by expected crashes. It says the risky intersections are the corners the
  city's crash model ranks highest, and that each list is the city's own, as its
  page has it, so the page puts no corners of different cities in one order.
- RP1209-02: the home page's link is now its own paragraph after the table's
  closing `</div>`, still only when more than one city is listed; the test
  checks its place.
- RP1209-03: the screen-only sentence now reads "A linked name opens the
  corner on its city's crash map."
- Verification: `make check` on the staged tree: all checks passed, 1288 passed.

## Verdict, round 2

Loop `region-page-1209-1`. **Accepted.**

- RP1209-01 resolved. The rendered lead explains how the page displays
  each city's own lists and makes no claim about the fit area or the
  availability of expected counts.
- RP1209-02 resolved. The home link follows the table and appears when
  the home page lists multiple eligible cities.
- RP1209-03 resolved. The screen instruction refers to linked names.
  Linked and plain-text corners both passed the synthetic render check.

The staged renderers also passed the three-corner cutoff, city filtering
and both map link types. The implementer reported `make check` passing
1,288 tests.
