# Review: search

Issue #307: home page search finds counties and intersections, says when a place has no page, and works from the keyboard.

## Current state

- Status: complete
- Next action: none; accepted in round 2
- Base commit: `ba3123c525b497ec14ad635fa748e62f4d240d79`; snapshot: `/tmp/bsc-review/search-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `search-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-search`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T02:36:40Z`

## Handoff, round 1

- Tree: `91b54a6a069b2aea01c88fb8d2b0722a2116b13e`
- Tier: Standard
- Intended behavior:
  - Index (`site/build.py` `search_index`): adds `counties` (each county with a hospital page, under the same condition the build uses to write `county/<id>/index.html`) and `corners` (each corner a city page lists that its crash map holds, from `map_places`, risky first, one entry per name per city, linking `crash-map.html?view=<view>&corner=<place>`). The home label now reads "Find a city, county, school, street or intersection".
  - `search.js`: counties are rank 0 with cities, and corners rank 1 with places. In the query, "at" or "and" between two other words is dropped, so "Foothill at Main" reads as "Foothill & Main" or "Foothill/Main" (`&` and `/` were already split out by `words`). The #221 ordering is unchanged within a rank. When no city or county matches, and the words do not name one with a page, a last `li.cover` links to `#cities` (the home page's list): "No city or county page by that name: see the places the site covers". Streets and schools stay listed above it, so which one was meant is not guessed. Past 12 matches, the count says how many of each kind. Keys: ArrowDown from the field goes to the first match, then down the list; ArrowUp goes back up and from the first match to the field; Escape clears the list and returns to the field; Enter on a focused link follows it natively. Enter in the field opens the first real match, never the note (`hits`).
- Changed areas: `site/search.js`, `site/build.py` (`search_index`, home label), `site/style.css` (`#found li.cover a`), `tests/test_site.py` (stand-in `el()` gains `focus()`, and REPORT leaves out the cover note).
- Verification: `make check` | tree above | 1862 passed | bsc-implementer-5. Also built the real site into a temporary folder and ran the real `search.json` through the node stand-in. "Santa Clara County" leads to `county/santa-clara/index.html`. "Foothill & Main", "Foothill at Main" and "Foothill/Main" lead to the Los Altos corner. "San Jose" lists San Francisco's San Jose Avenue corners and streets with the cover note. "Los Altos" gives "753 matches (1 city or county, 42 intersections or places, 710 streets)" with the city first. "Main St Los Altos" gives two Los Altos matches and no note. "Almond" still leads with Almond Elementary School. "El Camino Real" lists 74.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | county match | test_search_finds_counties_and_corners… | caught | |
  | separators & / at and | same | caught | 4 forms |
  | no page: note after matches; city named: none | same | caught | |
  | grouped count past MAX | same | caught | |
  | arrow keys, Escape | same | caught | |
  | Enter never opens the note | existing Enter tests + `hits` | partly | no test with only the note |
  | index counties/corners | test_the_home_page_searches… | caught | map_places patched |

- Settled decisions: the note shows for any query with no covered city or county ("Main St" too). Telling a place from a street would be a guess, which the issue rules out.
- Known limitations: corners are only those the city page lists (top risky and stand-out), not every intersection.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, search-1, round 1

- SEARCH-01 (confirmed, blocking) — `site/search.js:190–195,220–222`. In Chromium, type “Main St”, press ArrowDown to focus a result, then Escape. The list empties and focus returns to the field, but the focus listener schedules `show` and the result reappears on the next microtask. Suppress reopening on the focus change caused by Escape. Exercise a real focus event and assert the list and status stay empty after the promise settles. The current stand-in only sets a variable.
- SEARCH-02 (confirmed, blocking) — `site/build.py:1760–1765`. A synthetic Exampleton map with a rank 6 “Sixth Street / Main Street” put that corner into search.json even though the city page did not list it. `map_places` returns every map entry. The loop also drops the number needed to check for stale rankings. Intersect each view with the city page's listed (number, name) pairs before deduplicating, retaining risky first. Test a map-only entry and a mismatched name at a listed number.
- SEARCH-03 (confirmed, blocking) — `site/search.js:147–156`. With Stanton as the only city and Main Street as a street, “Main St” finds the street but omits the coverage note because “st” is a prefix of Stanton. “Main Street” gives the note. This breaks the explicit “Main St” case. For queries with extra words, check for the full place name using whole words. Keep ordinary prefix matching for direct page results and keep the note absent for “Main St Stanton”.
- All 126 site tests passed. Enter with only the coverage note left the address unchanged in the Node fixture.
- Verdict: changes required

## Handoff, round 2

- Tree: `5d5a831313faa560fa309ecd0f9901914a31d07f`; snapshot `/tmp/bsc-review/search-r2/`
- SEARCH-01 fixed: `clear()` sets `cleared` while it focuses the field, and the focus listener returns early while it is set. Test: the stand-in's `focus()` now fires the element's focus listener. ArrowDown and then Escape leave the list, the status and the note empty after the promise settles.
- SEARCH-02 fixed: `search_index` keeps a map corner only when its (number, streets) pair is one the city page lists. Risky pairs come from `corners(city)` (`c`, `n`) and stand-out pairs from `unusual(city).head(TOP)` with `ranking.label`, numbered from 1, as `_unusual` keys them. Risky still comes first, one entry per name. The local list is renamed `ranked` so it no longer shadows `corners()`. Test: a map-only rank 6 corner and a different name at listed number 2 are both left out, and the listed ones stay.
- SEARCH-03 fixed: the note's exemption needs every word of a city or county name typed whole (`q.indexOf(w) >= 0`). Direct page matches still use prefix matching. Test: with Stanton as a city, "main st" keeps the note and "main st stanton" drops it.
- Verification: `make lint`, `make typecheck`, `pytest tests/test_site.py` (126 passed) | bsc-implementer-5.

## Verdict, search-1, round 2

- SEARCH-01 and SEARCH-03 resolved. In Chromium, ArrowDown then Escape returned focus to the field and left the results and status empty after the focus promise settled. “Main St” showed the coverage note and “Main St Stanton” omitted it.
- SEARCH-02 resolved. A synthetic build kept the matching rank 1 corner and excluded both a different name at rank 2 and a map-only rank 6 corner.
- All 126 site tests passed. No blocking findings remain.
- Verdict: accepted

## Handoff, round 3

- Tree: `fbe3b028c64361e16689271e6e97e6a78118e77c`; snapshot `/tmp/bsc-review/search-r3/`
- Base: `362cae3` (main after #342 merged). The merge script stopped on a conflict with #342 in `tests/test_site.py`: both pull requests appended a test at the end of the file. I rebased onto main and kept both tests (#342's `test_the_young_cyclists_card_gives_a_share_only_where_it_means_one`, then this change's `test_search_finds_counties_and_corners_and_says_when_a_place_has_no_page`). No other file changed from round 2 except what main brought in.
- Please confirm the change itself still matches the accepted round 2 change, and that the resolution keeps both tests whole.
- Checks: `make check` (1863 passed) | bsc-implementer-5.

## Verdict, search-1, round 3

- The rebase preserves the accepted search behavior and all three fixes. Both tests at the conflict site are intact and run separately. All 127 tests in `tests/test_site.py` passed.
- The staged diff matches the snapshot code and tests. The only mismatch is the handoff's own round 3 Tree line, added after the diff. I checked the rebased change against the prior review and reproductions without a byte-for-byte comparison to the previous snapshot.
- Verdict: accepted
