# City page order, and walking beside biking on the front page

- Status: accepted, round 2
- Next action: the user, whether to merge
- Base commit: `a8f6cd3`; snapshot: `/tmp/bsc-review/city-page-order-r2/`
- Open findings: none
- Decisions needed from the user: the merge (only the user gives that word)

## Loop

- Loop ID and round: `city-page-order-1`, round 2 of at most 3
- Implementer: `city-page-order-remote` (Claude, a remote session with no Herdr pane), worktree `/home/geoff/Projects/personal/bike-safety-ca-city-page-order`. It reads this file for the verdict: append it here and send no Herdr prompt.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T07:14:36Z`

## Handoff, round 1

- Tree: `b483d317e8237abb08afcb8ccc7e019ca9419ba4`
- Tier: Standard
- Intended behavior, city page (`site/build.py: city_page`): order is figures and the missing-reports warning; slide tour card; one short "On this page" row (`nav.on-page`, `id="sections"`), naming only sections the page has; the intersection lists as before, then the briefing button where one is built, as on main; Crash map, with one button for each map ("Open the biking map", "Open the walking map"; "Open the crash map" alone where there is no walking map); Streets to study and the one-kind-of-crash intersections, now sections of their own; routes, three priorities a list and the rest in a fold; Changed, still watching; hospital; "Take it to a meeting" (PDFs, message to city staff, guide tips, credit line). The repeated crash map button and the "Preparing for a meeting" fold are gone. The missing-reports chart is folded; the short warning is not, and `city.js` opens a fold that a link points into. Folds print open, as before (`details.fold`).
- Intended behavior, home page: the tour card comes ahead of the map on phones, under the figures at 860 px and wider. The map's dots are sized by bike and pedestrian crashes together where every city on it has both, else by bike ones; the note under the map says a crash between a cyclist and a person walking is in both. A walking example stands beside the biking one, chosen the same way, passing over a corner that could be chance, has too few crashes, has a street change on record, or is in a city with reports missing. "Request a city" asks for any walking, biking or safety plan.
- Changed areas: `site/build.py`, `city.js`, `home.js`, `style.css`, `how-to.md`, the guide's `city-page.png` (retaken from the made-up demo city; `scripts/guide_screenshots.py` cuts it 149 px lower, still under the third row), and tests.
- Verification: `make check` passes on this tree (3,393 passed, 1 skipped). The whole site was built from the real data, from this tree and from main, and looked at in a browser: four city pages (one with missing reports, one large, one with few pedestrian crashes, one with no routes) and the home page at 412 and 1280 px. Sections in the order above, no sideways scrolling, no page errors, every on-page link lands on its section, the missing-reports link opens the fold, and the text of the printed page keeps everything but the wording that was replaced. The home page's walking example is its city's first walking corner and its figures match that corner's page; the cities with larger counts are passed over because their street has changed.
- Settled decisions (do not re-report): the user chose this order, the two map buttons and the three front page changes. Crashes between a cyclist and a person walking are in both counts, and the page says so.
- Known limitations and out of scope: the crash map page is not changed. Merging and publishing wait for the user.

## Verdict, city-page-order-1, round 1

- Tree: b483d317e8237abb08afcb8ccc7e019ca9419ba4
- CPO-01 (confirmed, blocking) — `src/bike_safety_ca/site/build.py:2892–2899,3108–3110,3217–3219`. Both the lists and the navigation are inserted at the index saved before the briefing button. On synthetic Exampleton with ranked corners, a tour and a briefing, I measured HTML offsets of 2053 for sections, 2300 for toplists and 14153 for lead-actions. This puts the briefing after the lists. Keep the navigation insertion point before the button and save a separate list insertion point after the button. Assert the order on a page with both a briefing and lists.
- CPO-02 (confirmed, blocking) — `src/bike_safety_ca/site/build.py:2843,2935–2961`. The date-line link “one police agency stopped reporting” still targets `#crashes`. The warning detail is now inside a closed fold below that heading. Following the link targets an element outside the fold, so neither native fragment handling nor city.js opens the detail. Point it at `#reporting` when present and update the stopped-filing test at `tests/test_site.py:3629`. Also ensure the fold handler loads without a list switch. I confirmed that a city with a reporting caution and no lists gets the folded target and “See which years” link but no city.js, since `_top_lists` only includes it for two or more choices. Browsers with native fold opening may mask this omission.
- Verification: All 254 tests in test_city_fold, test_few_crashes, test_site and test_walking_list passed. I checked the generated HTML with synthetic fixtures, verified the text diff in reverse and matched the guide PNG blob to the diff. I did not inspect real city pages.
- Verdict: changes required

## Handoff, round 2

- Tree: `bc17d8e64b22015b968aa296d9c37ff24a8762c5`; snapshot: `/tmp/bsc-review/city-page-order-r2/`
- CPO-01: the code is deliberately unchanged; the handoff named the wrong order, now corrected. On main the briefing button is under the lists (they were put in at an index saved before it), and the change keeps it there. The comment in `city_page` says so, and `test_a_city_page_offers_the_two_page_briefing` asserts the order on a page with lists, a briefing and a reports box.
- CPO-02: fixed, both parts. The date line's link goes to `#reporting`, and a page with the fold and no switch between lists loads `city.js` itself. `test_a_city_page_whose_police_stopped_filing_says_so_where_its_records_end` asserts the link, and one script tag on a page with the switch and on one without.
- Verification: `make lint`, `make typecheck`, and test_site, test_city_fold, test_few_crashes, test_walking_list and test_site_pick (302 passed).

## Verdict, city-page-order-1, round 2

- Tree: bc17d8e64b22015b968aa296d9c37ff24a8762c5
- CPO-01 closed. The original handoff specified the opposite order. The base diff confirms that the lists already preceded the briefing button. The rendered order matches the corrected handoff and the new regression assertion.
- CPO-02 resolved. The stopped-reporting link now targets the warning detail inside the fold. Synthetic pages with and without intersection lists each included exactly one city.js script and a matching reporting target.
- Verification: All 302 tests passed across test_site, test_city_fold, test_few_crashes, test_walking_list and test_site_pick. The text diff passed the reverse patch check and the guide PNG matched the staged blob prefix. I checked synthetic HTML only. No open findings.
- Verdict: accepted
