# Review: the front page covers walking and biking

## Current state

- Status: complete
- Base commit: `c8b0a08` (main with PR 563); snapshot: `/tmp/bsc-review/front-page-r2/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `front-page-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-front-page`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-27T20:01:26Z`

## Handoff, round 1

- Tree: `1d9759ff28bed1bf0d6f93ef27c660203e39d3da`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - The front page covers both ways of travelling on one page, as the user chose from a mock-up, under the heading "Walking and biking safety in the SF Bay Area". The page title, description and share text agree with it. The site's name stays "Bike Safety CA".
  - Both totals are shown, each city has both counts, and each has a Biking and a Walking link to its maps and to its lists. A city whose pedestrian crashes are too few to rank has no walking list link.
  - Pedestrian counts come from `on_foot`, the source the city pages use, so they follow any change to that rule.
  - The two totals are never added. The page says that a crash between a cyclist and a person walking is in both.
  - When a city is picked, the first two cards give both figures and a second link, for walking (`pick.js`).
  - A site with no walking map gets the page as it was, apart from the wording of two cards. If only some cities have one, there is no pedestrian total, since it would be read as all of them.
  - On a phone each city's row is laid out in named lines, as "Biking · Walking" appears twice.
- Changed areas: `site/cities.yaml`, `site/build.py` (home page only), `home.js`, `pick.js`, `style.css`, two test files.
- Verification: `make check`, staged tree, 3,026 passed, 1 skipped. Built with the 22 cities' current maps and looked at in a browser at 412 px and 1,280 px: nothing past the edge, no script errors, and the cards filled for one city.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised |
  | --- | --- | --- |
  | No walking map; ranked; too few to rank; only some cities | `test_the_home_page_covers_walking_where_the_cities_have_walking_maps` | caught |
  | Second link shown, hidden for the next city and with none picked | `test_a_task_gets_a_second_link_only_where_the_city_has_a_walking_map` | caught |
  | Dot's label with and without a pedestrian count; phone layout | browser only | not in a test |

- Settled decisions (do not re-report):
  - The dots stay sized by bike crashes, and the line under the map says so.
  - The share picture and its description change after the maps are redrawn (PR 564's script).
  - The example under the cards stays a biking one.
  - Hospital figures cover bike injuries only and still say so.
- Known limitations and out of scope: the slide tours; the page that compares cities.

## Handoff, round 2

- Tree: `d23481a17f2d59994f50f5b18b0ad336bc4400c2`
- Changes: `site/build.py` (`_answers`, `_coverage`), `style.css`, one test; for FP-01 to FP-03.
- Verification: `make lint` and `make typecheck` pass; `tests/test_site.py`, `test_site_pick.py` and `test_walking_list.py`: 250 passed. The row of FP-02 was looked at at 412 px.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| FP-01 | P2 | yes | `_answers` | fixed | The card gives the walking count and link with no biking list, and with a bike ranking that lacks the stand-out test. Tested for the first |
| FP-02 | P2 | yes | `style.css` | fixed | The mark is hidden in the bike cell only where the pedestrian cell has one. Seen in a browser: "293 bike crashes, some reports missing" over "No walking map yet" |
| FP-03 | P3 | no | `_coverage` | fixed | With only some walking maps the note says how many cities have a pedestrian count, and that there is no total. Tested |

## Verdict, front-page-1, round 1

- Tree: 1d9759ff28bed1bf0d6f93ef27c660203e39d3da
- FP-01 (confirmed, blocking) — src/bike_safety_ca/site/build.py:3716–3733. Give the Plainville fixture a ranked walking map and leave it without a bike ranking. I confirmed the table links to #walking and the city page has that section, but the picked city's second card says “No list of intersections for Plainville yet” and gives no link. The fallback discards listing. Handle walking availability independently and show its count and link even when the bike list is absent. When a bike ranking lacks the stand-out test, the card also omits the available walking count.
- FP-02 (confirmed, blocking) — src/bike_safety_ca/site/style.css:503 and site/build.py:3555–3559,3573–3576. At 412 px, give one city a walking map and a second city a reporting caution but no walking map. The table has class both, so the rule hides the second city's only “some reports missing” mark in the bike cell. Its pedestrian cell just says “No walking map yet”. Keep a visible warning in the bike cell or at row level whenever the pedestrian cell lacks one.
- FP-03 (confirmed, nonblocking) — src/bike_safety_ca/site/build.py:3972,4150–4156,4194. With only some walking maps, the headline correctly omits the pedestrian total but the coverage note still says the totals count bike and pedestrian crashes. Distinguish partial coverage in the note so readers know why only one total appears.
- Reverse diff check and 250 tests passed across test_site_pick.py, test_walking_list.py and test_site.py. I used synthetic fixtures for FP-01 and checked the generated markup logic and CSS for FP-02. I did not repeat the browser run.
- Verdict: changes required

## Verdict, front-page-1, round 2

- Tree: d23481a17f2d59994f50f5b18b0ad336bc4400c2
- FP-01 resolved. Synthetic city pages confirmed the walking count and working #walking link both without a bike ranking and with a bike ranking lacking the stand-out test.
- FP-02 resolved. I checked the generated rows and phone CSS. The bike warning is hidden only when the pedestrian cell carries the same warning. I did not rerun the browser check.
- FP-03 resolved. I checked the coverage text for zero, one and two walking counts in a two-city site. Only complete coverage describes two totals.
- The reverse diff check and all 250 tests in test_site.py, test_site_pick.py and test_walking_list.py passed. No open findings.
- Verdict: accepted

## Loop 2

- Loop ID and round: `front-page-2`, round 1 of at most 3. Loop 1 was accepted and pushed as `0fa206b`.
- Reviewer: `bsc-reviewer` (Codex); implementer `bsc-implementer`, as above
- Expires (UTC): `2026-12-27T20:21:30Z`

## Handoff, front-page-2, round 1

- Tree: `f2de97299e6fdf3dd8863e31bbdd8db6160ff349`
- Snapshot: `/tmp/bsc-review/front-page-2-r1/`. Its `staged.diff` is this change alone, against `0fa206b`.
- The one change: `test_the_home_page_covers_walking_where_the_cities_have_walking_maps` moves, word for word, from the end of `tests/test_walking_list.py` to before `test_a_built_city_page_with_and_without_a_walking_map`. PR 564 also adds tests at the end of that file, so the two conflicted. A trial merge with each of PR 564 and PR 565 is now clean.
- Verification: `make check`, staged tree, 3,026 passed, 1 skipped.

## Verdict, front-page-2, round 1

- Tree: f2de97299e6fdf3dd8863e31bbdd8db6160ff349
- No findings. The only change swaps the last two tests in tests/test_walking_list.py. Restoring their prior order reproduced the base file's Git blob ID. Both test bodies are unchanged.
- The reverse diff check and all 13 tests in the file passed. I did not repeat the trial merges with PRs 564 and 565.
- Verdict: accepted
