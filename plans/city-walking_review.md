# Review: city pages with walking

## Current state

- Status: complete
- Base commit: `4ac7aeb`; snapshot: `/tmp/bsc-review/city-walking-r2/`
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-walking-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-walking`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-27T18:49:01Z`

## Handoff, round 1

- Tree: `9c0bb711fcf32479fbfe408c223198fe51cef310`
- Tier: Standard
- Intended behavior and acceptance criteria:
  - Where a city's folder holds a walking map, its page gives the pedestrian total under the bike one (fatal and serious apart, never added together, as a cyclist and pedestrian crash is in both), a third choice, "Walking", in the switch at the top, and a list of the walking map's stand-out corners in the biking list's form: first 5, then a fold to 10, "Why here", "Worth looking at", and links to the walking map at the corner.
  - A city page without a walking map is as it was.
  - Pleasanton's walking map ranks nothing (`UNUSUAL.y` is 0): the page says there are too few crashes and links to the map.
  - The bar for a shared pattern is the biking one (3 or more, 40%); `corner_clues` holds the walking patterns and remedies, so the city reports can use the same.
- Changed areas: `report/corner_clues.py`, new `site/walking_corners.py`, `site/why_here.py`, `site/build.py`, `site/street_signs.py` and its output `site/street_signs.json` (street map facts only, now with walking corners).
- Verification: `make check`, staged tree, 3,017 passed, 1 skipped. All 22 city pages were built from the current maps and read; four of them looked at at 390 px and 1,280 px (nothing past the edge); a corner's link opened the walking map at that corner.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Walking map or none | `test_a_built_city_page_with_and_without_a_walking_map` | caught | |
  | No ranking, empty list, few-crash corners, over 10 corners | `test_walking_list.py` | caught | |
  | Crashes outside the list's years or the city | same file | caught | |
  | Empty biking list beside a walking one | `test_the_switch_offers_only_lists_that_are_there` | caught | |
  | Left, mixed turns, unstated movement | `test_walking_clues.py` | caught | |

- Settled decisions (do not re-report):
  - "The driver did not yield" is left out: the map files it under "Other / unknown" today. It comes with a later redraw.
  - Walking corners have no pages of their own; their names open the map.
  - Fatal and serious bike counts are said only where the crash map holds exactly the summary's total (all but two cities).
  - The site's settings are not switched to the walking maps here; titles, share text and guides that mention walking come in their own pull requests.
- Known limitations and out of scope: documentation, home page.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, city-walking-1, round 1

- Tree: 9c0bb711fcf32479fbfe408c223198fe51cef310
- CWK-01 (confirmed, blocking) — site/build.py:1848–1851. Two walking stand-outs with distinct site IDs at 34.050000,-118.050000 and 34.050000,-118.049999 both get the address 34.05000,-118.05000. Passing each generated URL to test_walking_map._opened with both corners and walk=True opened First twice. Use the original six-decimal coordinates for walking links and pins so the map's HERE6 lookup resolves Second too. Test both destinations.
- CWK-02 (confirmed, blocking) — site/build.py:1983–2008, 2840–2849 and site/city.js:follow. With an empty biking stand-out section, risky list and walking map, the page still links to #unusual. That section remains a .toplist but has no switch button. In Node, following #unusual with the two available buttons set both lists hidden and both buttons unpressed. Only switch for a target represented by a button. Keep the empty section reachable without clearing the selected list.
- CWK-03 (confirmed, blocking) — site/build.py:3164–3165. A valid walking map with zero in-city crashes (empty DATA or only margin crashes) loses its pedestrian total because _walking_total returns an empty string. The map builder supports streets-only maps. Show the recorded zero for a valid map and keep missing or unreadable data distinct from zero. Cover the zero and absent-map cases separately.
- All 25 focused tests in test_walking_list.py, test_walking_clues.py and test_why_here.py passed. I used synthetic map and switch probes for the navigation findings and inspected the zero-count branch. I did not rerun Chrome or the full suite.
- Verdict: changes required

## Handoff, round 2

- Tree: `cef0d3892716c1be79ca7edbc85f22cc035b0aea`
- CWK-01, fixed: links and pins use six places; `test_two_corners_that_share_five_places_open_apart` opens both on the walking map.
- CWK-02, fixed: `city.js` switches only to a list that has a button; `test_a_link_to_a_list_with_no_button_leaves_the_chosen_list_showing` runs the script.
- CWK-03, fixed: zero is said ("no pedestrian injury crashes"), and crashes that cannot be read are `None` and say nothing; `test_no_crashes_is_said_and_unreadable_crashes_are_not_taken_for_none`.
- Also changed: the walking list says what the walking map tells its reader first (`REPORTING`), except what the page has said already (`test_what_the_map_says_first_is_said_once`); the sentence for a city with no ranking says "at intersections".
- Verification: `make lint` and `make typecheck` pass; 260 tests passed in `test_walking_list.py`, `test_walking_clues.py`, `test_why_here.py`, `test_city_fold.py`, `test_site.py` and `test_few_crashes.py`.

## Verdict, city-walking-1, round 2

- Tree: cef0d3892716c1be79ca7edbc85f22cc035b0aea
- CWK-01 through CWK-03 resolved. The two six-decimal links open distinct corners. Following #unusual preserves the selected list when that section has no button. Valid zero totals are distinct from missing data.
- CWK-04 (confirmed, blocking) — site/build.py:1872–1879 and 1934–1938. The new reporting-note behavior drops walking-specific warnings in both empty cases. In test_walking_list, append `const REPORTING=["Reporting changed."];` to `_map([], [_crash(1)], years=0)` and repeat with years="2015–2026". In both cases read() retains the note but _walking_list(CITY, held, False) omits it even with nothing previously told. The unranked branch returns early and the ranked branch gates notes on held.corners. Render the escaped, previously untold notes independently of whether there are rows. Check both cases for inclusion and suppression when already told.
- All 29 tests in test_walking_list.py, test_walking_clues.py and test_why_here.py passed serially. The reverse diff check passed. I ran the two additional synthetic reporting cases without Chrome or a full suite run.
- Verdict: changes required

## Handoff, round 3

- Tree: `372d573cdb3551708b029fa7f50fe8737e8a2871`; snapshot `/tmp/bsc-review/city-walking-r3/`
- CWK-04, fixed: the map's untold notes show with a list, with an empty list and with no ranking; `test_what_the_map_says_first_is_said_once` covers all three, each also with everything told already.
- Verification: `make lint` and `make typecheck` pass; the six test files of round 2 pass (260 tests).

## Verdict, city-walking-1, round 3

- Tree: 372d573cdb3551708b029fa7f50fe8737e8a2871
- CWK-04 resolved. Walking-specific reporting notes now appear on populated, empty and unranked lists. I confirmed that both empty and unranked lists show a new note once and omit it when already shown. CWK-01 through CWK-03 remain resolved. No open findings.
- The staged diff passed the reverse applicability check. All 29 tests in test_walking_list.py, test_walking_clues.py and test_why_here.py passed. I did not repeat browser checks or the full suite.
- Verdict: accepted
