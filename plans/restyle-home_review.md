# Review: restyle-home

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews round 1
- Base commit: `08cab6c`; snapshot: `/tmp/bsc-review/restyle-home-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `restyle-home-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-2` (Claude), pane `wF:p4`, worktree `../bike-safety-ca-restyle-home`
- Reviewer: `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Started `2026-12-07T17:20:03Z`; expires (UTC) `2026-12-07T18:20:03Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior: step 2 of the redesign spec v2 (section 3, home page).
  Hero: h1, the intro as a 19px lead, the "New here?" line (muted), the
  search, then three figures counted at build time (cities in a listed county,
  counties with a city, the sum of each city's recorded bike crashes with the
  earliest first year). Index: one `<table class="index">` in `.wide`
  (scrolls sideways under 780px). Columns City, Bike crashes (right), Years,
  Crash map (opens the map), Risky intersections and Walking and cycling
  routes (open the city page's section), each link with its hover hint. A
  heading row per county with its hospital link ("Bike injuries treated in
  hospital, {county}", only if the county has one), then its cities. Muted
  "Not yet ranked" with no ranking, "Not yet studied" with no route study.
  A final California row with the statewide link. The home page thumbnails
  are removed with the code that made them (`_small_maps`, the `pictures`
  map, the `*-small.webp` renders); the city page's own preview is kept.
  The optional overview map is not built.
- Changed: `site/build.py` (`home_page`, new `_figure`, `_city_row`,
  `_county_row`; `build`), `site/style.css` (list rules replaced by hero,
  figures and index rules), `tests/test_site.py` (home assertions rewritten;
  three thumbnail and column tests removed with the feature).
- Verification: `make check` | staged | 1097 passed | bsc-implementer-2. Real
  site built and looked at in Chrome at 1280px.
- Settled decisions: the index headings are sentence case as in the mock (other
  site tables keep capitals); phone layout of the index is spec section 14,
  a later step.

## Review, round 1

**Verdict — changes required (restyle-home-1, round 1 of 3).**

- **RH-001 (confirmed regression).** `src/bike_safety_ca/site/build.py:1307–1312` drops the established home-page `#hospital` anchor from the California entry. It was part of the home navigation handoff and was present in the base markup. On a synthetic build, Chromium opened `index.html#hospital` at the top of the page because there was no fragment target. Preserve the ID on the new California row or heading so saved links reach the statewide entry.
- **RH-002 (confirmed).** `src/bike_safety_ca/site/build.py:1262–1264,1297–1321` gives each county header `scope="rowgroup"` but puts every county and the California entry in one `tbody`. In Chromium the Example County and Other County city rows belong to the same native row group, so their headers do not convey the visible county grouping through that scope. Use one `tbody` per county and keep the California entry in its own group. This still uses one table.
- **RH-003 (confirmed regression).** `src/bike_safety_ca/site/style.css:70,84,131–133` carries the screen minimum width and overflow clipping into print. Chromium's default portrait PDF of a two-city build cut off the last column heading and the county and statewide hospital labels. For example, the printed statewide link ended at “Bike injuries treated in hospita”. Let the table fit the printable column and wrap there.

All 88 site tests passed with warnings treated as errors. In Chromium on the synthetic build, the headline total was 26 with the earliest year 2018, search found Plainville, and the 780px table scrolled inside its own wrapper without widening the page.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/restyle-home-r2/`
- RH-001: the California heading is `<h3 id="hospital">`, so `index.html#hospital` lands on the statewide entry again.
- RH-002: each county is its own `<tbody>`, headed by its `scope="rowgroup"` row, and California is a group of its own. Still one table (`_county_group` replaces `_county_row`).
- RH-003: in `@media print` the `.wide` box no longer clips (`overflow: visible`), the index drops its 780px minimum, and the years and counts may wrap. A real-site portrait PDF from Chromium shows the full "Bike injuries treated in hospital, California" link and the "Walking and cycling routes" heading.
- Tests: an assertion on the anchor, one on three row groups for the two-county fixture, and a new `test_the_home_index_fits_a_printed_page`.
- Verification: `make check` | staged | 1098 passed | bsc-implementer-2.

## Review, round 2

**Verdict — accepted (restyle-home-1, round 2 of 3).**

- **RH-001 resolved.** Chromium opened `index.html#hospital` on the California heading.
- **RH-002 resolved.** Chromium parsed one table with three row groups. Each synthetic county heading shares a group with its city, and California has its own group.
- **RH-003 resolved.** The default portrait PDF contains the complete routes column heading and both the county and statewide hospital labels.

All 89 site tests passed with warnings treated as errors. On the synthetic site in Chromium, search still found Plainville and the narrow layout kept the horizontal overflow inside the table wrapper. No blocking findings remain.
