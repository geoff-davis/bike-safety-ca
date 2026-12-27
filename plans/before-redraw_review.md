# Review: last changes before the maps are redrawn

## Current state

- Status: complete
- Base commit: `4920e54` (main with PR 562); snapshot: `/tmp/bsc-review/before-redraw-r1/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `before-redraw-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-before-redraw`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-27T19:28:59Z`

## Handoff, round 1

- Tree: `db43091fde81268e7d039accc7b0561b59943d9e`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - Cause code 10 has a name of its own on the maps, "Did not yield to a pedestrian", where it was under "Other / unknown".
  - The crash and walking maps have a "Cause" choice in More filters: the causes on that map, the commonest first and "Other / unknown" last. It works as the other filters do: address, count of filters set, Reset, "Show every crash here", printed heading. A map whose records give no cause has a hidden empty menu.
  - Credits name shops and bus stops with the streets wherever the walking estimate is used: the walking map (on the map, under the lists, in print), a city page that has walking, and the credits page when any city has a walking map. Biking maps and pages are as they were.
  - Each map carries the city's own count by severity (`const TOWN`, `movement.in_town`): crashes recorded in the city and placed inside the outline, which is the rule of the summary the page's bike total comes from. The city page reads its bike severities and its pedestrian figures from it, so every city can say its fatal and serious counts. Two cities could not before (Mountain View and San Francisco: their maps also draw 3 and 2 crashes placed just outside the outline, `eg`). A map drawn before this has no `TOWN`; it is counted as drawn, without the `eg` crashes.
  - `scripts/share_picture.py` makes the shared-link picture with a biking and a walking map side by side. It is run after the redraw; `site/images/share.png` is not changed here.
- Changed areas: `report/codes.py`, `report/movement.py`, `report/movement_map.html`, `report/words/fi.json`, `site/build.py`, `site/walking_corners.py`, new `scripts/share_picture.py`, tests.
- Verification: `make check`, staged tree, 3,026 passed, 1 skipped. The new count was worked out from the real tables for the 22 cities, biking and walking: each biking count equals the summary's total, and each walking count the one on the page now. The demo city's map was looked at with the filter set: at 390 px and 1,280 px (menu whole, nothing past the edge), printed (the heading says "cause: Unsafe speed"), and opened at 390 px from a shared link to a corner with the filter in the address.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Order of causes, unknown last though commonest; choice, Reset, address and reopening | `test_the_cause_filter_lists_the_causes_on_record_and_shows_only_the_one_chosen` | caught | |
  | Crash just outside the outline | `test_a_crash_just_outside_the_outline_is_drawn_but_not_counted` | caught | |
  | City's count with a view, a crash at the edge, another city's | `test_the_map_gives_the_city_s_own_count_whatever_its_view` | caught | |
  | Count given, empty, null | `test_the_city_s_totals_are_the_map_s_own_count_where_it_gives_one` | caught | |
  | Credit on walking and biking maps, city page, credits page | `test_a_walking_map_credits_...`, `test_a_built_city_page_with_and_without_a_walking_map` | caught | |
  | The picture script | run on the current maps of one city | not in a test | needs Chrome and real maps |

- Expected values changed in tests: the lists of filters, definition buttons and labels each gain one, for the new filter. The fake page in the tests now takes a menu's choices from the script that fills it.
- Settled decisions (do not re-report):
  - The name does not say "driver": in a bike crash the one at fault for code 10 can be the cyclist.
  - Code 11 (a pedestrian's violation) stays under "Other / unknown".
  - City pages do not name this pattern yet; that waits for redrawn maps.
  - The Finnish word is a draft.
- Known limitations and out of scope: documentation, home page, the city settings (PR 563).

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, before-redraw-1, round 1

- Tree: db43091fde81268e7d039accc7b0561b59943d9e
- No blocking findings. I checked code 10, cause ordering and filter state, walking credits, the city counts before view clipping, the legacy edge exclusion and the share picture script.
- BR-01 (confirmed, nonblocking). In src/bike_safety_ca/report/words/fi.json the existing Finnish test configuration renders, but adding "cause" to its records makes words.translated raise ValueError for six missing pieces, including the new Cause label and menu markup. This combination already lacked the cause popup translation and is outside the current Finnish configuration.
- The reverse diff check and 470 focused tests passed across test_movement_page.py, test_report.py, test_walking_list.py and test_walking_map.py. I did not repeat the browser, share image or real-city checks.
- Verdict: accepted

## Loop 2

- Loop ID and round: `before-redraw-2`, round 1 of at most 3. Loop 1 was accepted and pushed as `7ab025e`; this is one more change on top of it.
- Reviewer: `bsc-reviewer-2` (Codex); implementer `bsc-implementer`, as above
- Expires (UTC): `2026-12-27T19:43:43Z`

## Handoff, before-redraw-2, round 1

- Tree: `dbf83474f2657bc9b06e548db053679ce4d34b9f`
- Snapshot: `/tmp/bsc-review/before-redraw-2-r1/`. Its `staged.diff` is this change alone, against `7ab025e`.
- Intended behavior and acceptance criteria: a city's page and its map use one rule for the total, fatal and serious counts: recorded in the city, placed inside the outline, and in the part the map shows. Until now a crash recorded in the city but placed beyond the map was in the summary's total and in `TOWN`, and not on the map. `movement.city_crashes` is the one place the rule is written; the summary step and the map both use it.
- What it changes in the 22 cities: one biking total falls by one crash (166 to 165). The other 21 biking totals and all 22 walking totals are the same.
- Changed areas: `report/__main__.py` (summary step), `report/movement.py`, a docstring in `site/walking_corners.py`, tests.
- Verification: `make check`, staged tree, 3,027 passed, 1 skipped.
- Expected value changed in a test: the count with a near view is now 1, not 2, because the crash outside the view is no longer counted. That is the change.
- New test: `test_the_summary_and_the_map_count_the_same_crashes_of_the_city` runs the report command on the made-up town with a crash recorded in one city and placed in the next, and compares the summary with the map.
- Settled: the summary's other tables for the city (cause, hour, age) follow the same rule. The "area" tables are unchanged.

## Verdict, before-redraw-2, round 1

- Reviewer: bsc-reviewer-2
- Tree: dbf83474f2657bc9b06e548db053679ce4d34b9f
- No blocking findings. The summary and map apply the same city and view filters to crashes inside the outline. Edge-only markers stay out of TOWN, and the area tables and records end date keep their original scope.
- The reverse diff check and 82 selected tests passed across test_commands.py, test_report.py and test_walking_list.py. Synthetic checks through the site severity reader also returned the expected total, fatal and serious counts with no view limit, a boundary point, a positive buffer and an empty view. I did not verify the reported changes to real city totals or run the full suite.
- Verdict: accepted

## Loop 3

- Loop ID and round: `before-redraw-3`, round 1 of at most 3. Loop 2 was accepted and pushed as `6bed7c7`.
- Reviewer: `bsc-reviewer-2` (Codex); implementer `bsc-implementer`, as above
- Expires (UTC): `2026-12-27T20:06:22Z`

## Handoff, before-redraw-3, round 1

- Tree: `232d4be0c1c84e1e8e443c1d8d1c742e470a38ba`
- Snapshot: `/tmp/bsc-review/before-redraw-3-r1/`. This is a merge of main (`c8b0a08`, PR 563, itself reviewed) into the branch, so `staged.diff` is mostly that pull request. Only the resolution is new.
- Resolution to check: one conflict, in `site/build.py`, at the end of `city_page`: this branch chose the credit (`OSM_WALKING` where the city has a walking map), and main gave the page a title and description for both. Both are kept.
- Verification: `make check`, staged tree, 3,030 passed, 1 skipped.

## Verdict, before-redraw-3, round 1

- Reviewer: bsc-reviewer-2
- Tree: 232d4be0c1c84e1e8e443c1d8d1c742e470a38ba
- No findings. The city_page resolution preserves both changes. I built synthetic city pages with and without a walking map and verified the credit, browser title, description, Open Graph and Twitter tags together. Only the paired city received the expanded credit and biking and walking metadata.
- The staged diff passed the reverse application check. All 17 tests in test_walking_settings.py and test_walking_list.py passed. I reviewed the merge resolution and did not rerun the full suite.
- Verdict: accepted
