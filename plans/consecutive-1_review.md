# Review: consecutive-1

One handoff file for this task. The implementer and the reviewer take turns
appending; neither rewrites the other's text.

## Current state

- Status: complete (accepted in round 1)
- Next action: commit, push and open the pull request; no merge until Geoff says
- Base commit: `88a9ac0e55e76d3550b4c1566f7b6b63c6db1e90`; snapshot: `/tmp/bsc-review/consecutive-1-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `consecutive-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-consecutive`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only (Geoff's standing yes for Codex loops)
- Started (UTC): 2026-12-19T16:40Z; expires (UTC): 2026-12-19T17:40Z

## Handoff, round 1

- Tree: `88cd0253676579c16b2bd94bf9e4c20176825ae4` (staged snapshot, without this file)
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff, 2026-12-19): one order for the
  stand-out corners everywhere on the site, numbered 1..N with no gap. Before, the city
  page's table showed the crash map's numbers with gaps (e.g. 1, 2, 3, 5, 6), because the
  shared list put a 2-crash corner with a serious crash ahead of 2-crash corners on school
  routes, while the table takes only the stronger corners and the school-route ones.
  The shared list (`report/corner_states.py`, `ORDER["few"]`, `few_key`) now orders:
  (A) the stronger corners by extra crashes; (B) 2-crash corners on routes to school used
  by 50+ students a day (the only corners the states give a `school` count:
  `facts.heavy_school`); (C) the other 2-crash corners. Within B and C the key is as
  before: serious first, then students, then extra crashes. `listed` is numbered in that
  order, so the city page's table (A then B, `first_listed`) and its fold are the list's
  first numbers, and the map, printed list, corner pages, region page and search read
  the same `listed`.
  - The reports' places to watch keep main's order and selection exactly ("keep serious
    crashes first", Geoff 2026-12-19): a separate `ORDER["watch"]`, read through
    `corner_states.watch_how` (a file written before it falls back to `WATCH_ORDER`,
    the same three keys as main's `few`). `facts._watch_order` uses it; facts'
    watch wording is unchanged from main.
  - The city page's "Map #" column goes back to "Rank" and the stacked-phone "#" CSS
    mark is removed (both came in with #454 for the skipping numbers).
  - The printed list's sentence on the order of the 2-crash corners (`ranking._order`)
    now says school-route corners first; docs/guide.md says the two orders.
  - `actions/plan_check.py` (internal, not published) numbers a stand-out by the site's
    `listed` where the states are written, not by its place in order of extra crashes;
    an off-list (changed) one is named without a number.
- Changed areas and affected producers and consumers: `corner_states` (producer of
  `listed` and `order`); readers unchanged in logic: `site/build.py` (`first_listed`,
  `numbered`, `standout_page`, region, search, road notes), `site/corner_pages.py`,
  `report/movement_map.html` (reads `c`), `report/ranking.py` (printed list words),
  `actions/facts.py` (places to watch, now on `ORDER["watch"]`), `actions/plan_check.py`.
- Pattern inventory: every sort of stand-out corners goes through `corner_states._listing`
  (site) or `facts._watch_order` (reports); no other sort found (grep: `few_key`,
  `listing(`, `ORDER[`).
- Verification:
  - `make check` | staged tree above | 2303 passed, lint and types clean | slow skipped | bsc-implementer-3
  - New test `tests/test_corner_states.py::test_every_list_numbers_the_stand_outs_a_then_b_then_c_with_no_gap`
    (made-up corners where the old order left a gap): map list, city table and fold,
    corner pages, printed list, region page all give A, B, C as 1..8; search holds the
    table rows.
  - `tests/test_actions.py::test_the_reports_and_the_site_each_order_the_few_crash_corners_as_the_file_says`:
    reports keep serious first ([5, 2, 3, 4, 1]), the site puts school routes first
    ([5, 3, 2, 4, 1]); an old file without "watch"; a file naming other orders.
  - Real data, done locally (names and counts only): 22 cities' maps rebuilt with this
    tree into scratch folders; per city the shared file's corner set, risky places and
    every field but `listed` are unchanged (apart from a stale `score` field #456 stopped
    writing); `listed` is 1..N, in A, B, C order; the crash map's list and the printed list
    carry the same numbers. 22 corners change number in 4 cities (Berkeley 2, Cupertino 7,
    Los Altos 5, Oakland 8). Site built from those folders vs a baseline built from main:
    city pages differ only in numbers, row order and the "Rank" heading, except Cupertino,
    whose fold (the list's first 10) now holds two school-route corners in place of two
    others; corner pages differ in numbers only; maps differ only inside `UNUSUAL` (order
    and `c`); the tour deck differs only because the baseline had no thumbnails. All 240
    addresses in `site/published-corners.txt` resolve; no city page's numbers have a gap;
    97 corner-page stand-out numbers match the map.
  - Browser (headless Chrome): Los Altos and Oakland at 390 px (city page table and fold
    read 1-5 then 6-10 under "Rank"; map rings numbered 1-10), print preview of the city
    page (fold opens, 6-10 in order) and the map's printed list (1-10), and a shared
    corner link (`?view=unusual&corner=...`): Los Altos Harwalt / Oak opens as "3 of 10",
    Oakland's first as "1 of 62".
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | weak with `school` sorts before weak without, serious or not | new A/B/C test; `test_a_school_route_corner_comes_before_a_serious_one_and_numbers_have_no_gap` | caught (fails on main's order) | |
  | reports' watch order unchanged | parity test, `test_a_serious_two_crash_corner_is_a_place_to_watch_and_comes_first` (main's, unchanged) | caught | |
  | old file without "watch" | parity test | caught | |
  | plan_check uses `listed`, off-list unnumbered | `test_plan_check` | caught | |

- Settled decisions (do not re-report): the A/B/C order and its no-gap numbering
  (Geoff); the reports' places to watch keep serious first (Geoff); "Rank" heading;
  the risky (top 20) list unchanged; Cupertino's fold membership following the new
  order is a consequence of the decision, not a bug.
- Known limitations and out of scope: published folders keep files written with the
  old `order` until their maps are rebuilt; their `listed` follows the order they name.

## Verdict, consecutive-1, round 1

- Tree: 88cd0253676579c16b2bd94bf9e4c20176825ae4
- The staged diff passed the reverse check. All 384 focused tests passed across actions, city_fold, corner_states, few_crashes, site and school_kept, including the separate Chrome print test.
- Verified that new states number strong corners first, then qualifying school-route corners, then other two-crash corners. The city table and fold share those numbers. The report watch list retains serious crashes first, including for files without a watch key.
- I also ran plan_check on a synthetic corner with extra-crash position 4 and site number 6. It printed #6 and correctly omitted the number when the corner was marked off-list. I did not repeat the real-city builds or browser comparisons.
- No blocking findings.
- Verdict: accepted
