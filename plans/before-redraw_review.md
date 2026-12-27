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
