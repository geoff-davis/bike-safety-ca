# Review: city-page-top

## Current state

- Status: complete
- Next action: none (accepted, round 1)
- Base commit: `a53214a6a30245973d001e84c10847915b73a1f6` (the head of pull request #491, on which this is stacked); snapshot: `/tmp/bsc-review/city-page-top-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-page-top-1`, round 1 of at most 3
- Implementer: `bsc-bridge-design` (Claude, a remote session with no Herdr pane of its own), worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HbtU1oGc4grLPzrWx`. Send it no prompt: it reads this file for the verdict.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T19:01:22Z`

## Handoff, round 1

- Tree: `195a11af9b8d1b03118e0b40aa7c6ccb2fa8ed38`
- Tier: Standard
- Intended behavior and acceptance criteria (the site's owner approved mockups of these on 2026-12-22):
  - A city page starts with its totals in one sentence, then its two lists of intersections, each with a map whose pins carry the list's numbers, beside its first five rows. A switch, "Stand-out" or "Risky", shows one list at a time, the stand-out one first. It works by keyboard and screen reader. Without the script, and in print, both lists show. A city with nothing on the stand-out list has no switch: its one line stands above the risky list.
  - The lists' order, numbers, caveats, notes, links and folds do not change. The method text moves into a "How this is worked out" fold under each list, still in the page and open in print.
  - A city whose police reports appear to be missing says so in a short line above the lists, never folded, linking to the detail and the yearly chart further down.
  - The section links, the routes, the hospital figures, the prints and the credits follow. The anchors unusual, model, crashes, routes, hospital, prints, streets, kinds and watching still work, and an address that points into the hidden list shows it.
  - The home page's four menus become one menu of cities that fills four answers, with one real example finding under them, worked out at each build. Without the script each answer links to the table of cities or counties.
  - A street to study links to the crash map's streets view at that street, only where the map has a street of exactly that name.
- Changed areas: `site/build.py` (`city_page`, `_unusual`, `_top_list`, `_top_lists`, `standing`, `_other_views`, `_finding`, `_home_tasks`, the two pictures made in `build`), new `site/top_maps.py` and `site/city.js`, `site/home.js`, `site/style.css`, the how-to page and the guide.
- Verification: `make check` on this tree: pass (run by the implementer). Six cities built and looked at in Chrome at 390 px and 1280 px (Los Altos, San Rafael, Oakland, Hayward, San Francisco, Palo Alto): no sideways scroll, no script error, first intersection 847 to 952 px down on the phone. The switch was driven by keyboard, by address, in print and without scripts. The pins were laid over the crash map's own marks for three cities and fell on them. Los Altos was printed to PDF. The crash map page itself is not changed.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | switch or not | `test_the_switch_shows_one_list_and_both_are_there_without_it` | caught | both and an empty stand-out list |
  | a pin is moved when it would cover another | `tests/test_top_maps.py` | caught | crowded, spread, one and two places |
  | the example's city and record | `test_the_example_on_the_home_page_is_the_surest_record` | caught | reports missing; could be chance |
  | a street links or not | `test_a_street_to_study_opens_the_map_at_it_only_where_the_map_knows_it` | caught | another street's name starts the same |
  | short line on missing reports | `test_a_city_page_warns_of_a_lasting_fall_in_police_reports` | caught | |

- Settled decisions (do not re-report): the owner chose the layout, the order of the two lists and the fold for the method text. The totals' cards and the old lead sentence are dropped on purpose. The how-to page's picture shows an earlier layout and says so; it is to be retaken after the merge.
- Known limitations and out of scope: the wording itself belongs to pull request #491. A name on the streets list with no exact match on the map stays plain text.

## Verdict, city-page-top-1, round 1

- Tree: 195a11af9b8d1b03118e0b40aa7c6ccb2fa8ed38
- No blocking findings. I checked the list order, folds, reporting link, street-name matching, home answers and no-script fallbacks. All 57 focused tests passed. Both scripts passed Node syntax checks. A simulated DOM check confirmed that an initial #model address, switch clicks, a repeated #model link and a hash change kept visibility and aria-pressed in sync.
- CPT-01 (confirmed by calculation, nonblocking). In `site/top_maps.py` (APART and spread) and `site/style.css` (.pins > *), the pin diameter stays at 28 CSS pixels while spacing scales with the picture. Five places spaced 0.0002 degrees apart on one meridian near latitude 37.38 give a minimum center spacing of about 24 px at a 320 px viewport (278 px image), so the edges overlap by about 4 px. The numbers remain separate. Consider scaling the pins or allowing more spacing for narrow phones.
- I did not independently repeat the browser, screen-reader or print checks.
- Verdict: accepted
