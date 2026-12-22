# Review: site-wording-48

## Current state

- Status: complete (accepted in round 2)
- Next action: open the pull request; merge and publish wait for Geoff
- Base commit: `183a484`; snapshot: `/tmp/bsc-review/site-wording-48-r2/`
- Open findings: none; all three from round 1 fixed
- Decisions needed from the user: merge and publish (both wait for Geoff's own later word)

## Loop

- Loop ID and round: `site-wording-48-1`, round 2 of at most 3
- Implementer: `bsc-implementer-4` (Claude), over Remote Control, with no Herdr pane of its own, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HH2Q3LJ3H4q7eTb84`. **Reply only by appending to this file; send no Herdr prompt** (pane wF:p9 is the bridge and takes keystrokes as shortcuts). I poll this file.
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T18:30:44Z`

## Handoff, round 1

- Tree: `8ae488ddeb8fb4a2d280ab64594ae5127e12f44d`
- Tier: Standard
- Intended behavior: 48 rewordings of public text that Geoff asked for, made in the templates so that every city gets them. Display text only: no number, ranking, order, threshold, URL, anchor or `?view=`/`?pattern=` value changes. Each new sentence must be true wherever its template can show it (one, none and many; cities with no fitted street model; blend-ranked lists; old maps without the new fields).
- Main changes:
  - "Stand-out" is the short name on the map's button (one label for both widths) and in the definition; the full name stays "More crashes than similar intersections".
  - Missing-reports warning (`checks/reporting.py`): long, short and agency forms; years at each level joined; the printed lists set its first sentence in bold.
  - Estimates: "our estimate for this intersection", what it uses, and not comparing a 12-year count with a 10-year estimate (`report/ranking.py`, map, `site/build.py`, `site/corner_pages.py`: `ranking.basis`).
  - Crash types in plain words: `movement.plain` for display; the raw pattern stays the key for grouping, filters and links. The map carries a `SAID` table and `inWords()`; `site/route_popups.py` reads that table, so the route maps' pop-ups match the crash map they are read from, and an older map with no table keeps its old words.
  - City pages: which intersections the table shows (`_table_order`), "Show ranks 6 to 8", streets heading, changed-corner intro, route study words translated from walkbike-routes' reasons (`_route_words`).
  - Intersection pages: where the place still stands (`_still_listed`); 11 cut-off map labels rewritten in `config/streets/*_changes.yaml`; `_same_label` keeps an older map's cut-off label from showing twice.
  - Hospital reports: too-wide ranges of change say "too few to tell" (`_too_wide`, 100 points); ages too close to rank. Figures stay in the appendix table.
  - US spelling, how-to, methods pages; `plans/site.md` gains the publish record of PR 490.
- Verification: `make check` | tree above | passed, 2,357 tests | slow tests deselected (running now; CI runs them) | implementer. Full local site build of 22 cities, and one crash map rebuilt with the new template. Headless Chrome at 390 and 1280 px on four city pages (one with an empty list, one with a long list, one with a severe reports warning), an intersection page and the slides: no overflow, no script errors. The map at 390 px (Stand-out button and short warning fit), in print preview (three views, the longer warning fits under the map), and opened from a shared crash link and a shared intersection link (pop-up opens, plain words).
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | a pattern has distinct plain words | tests/test_report.py | caught | every kind listed |
  | which rows a city's table shows | tests/test_few_crashes.py, tests/test_site.py | caught | one, none, all, mixed |
  | change range too wide | tests/test_hospital_profile.py | caught | |
  | estimate above or below the count | tests/test_report_ranking.py | caught | |
  | map without `SAID` | tests/test_route_popups.py | not exercised | falls back to the raw words |

- Settled decisions (do not re-report): Geoff approved the wording list as a whole. These depart from it on purpose, for truth: "Could still be chance" rather than "Probably not chance" (by the model's own odds more than half of such listings could be chance); "changed" rather than "rebuilt" (some changes are paint or signals); the methods page says which run each figure is from; "was turning right in the same direction" rather than "turned right across" (the records do not say it crossed them). Slides and "Changed corner(s), still watching" keep "corner".
- Known limitations and out of scope: published maps, printed PDFs and hospital reports show the new words only once rebuilt, which is not part of this change. walkbike-routes' own text is not in this repository.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, site-wording-48-1, round 1

- Tree: 8ae488ddeb8fb4a2d280ab64594ae5127e12f44d
- SW48-01 (confirmed, blocking). In `report/movement_map.html:531–532` and `site/route_popups.py:350–358`, a ranked intersection gets an estimate sentence even when it has no estimate. `ranking.markers` emits null for a blend rank. With a synthetic rank 1 and `e: null`, the route pop-up said “Our estimate for this intersection: – bike crashes over the years used.” The crash map uses the same unconditional clause. Keep the rank and any road note but omit the estimate or say it is unavailable for null or absent e. Check both pop-ups.
- SW48-02 (confirmed, blocking). In `hospital/profile.py:893–898`, a before count of 18 and an after range of 14–32 straddle zero change and span exactly 100 percentage points. The latter can come from 12 published cases plus two hidden cells of 1–10. I reproduced `_too_wide` returning False because the computed width falls just below 100, so the text gives “-23 to +78%” instead of the requested uncertainty message. Compare the width using cross multiplication or round away floating-point noise as in `_change`. Include this exact boundary in the tests.
- SW48-03 (confirmed, advisory). In `checks/reporting.py:1051,1116–1117`, both a short-year level of 0.55 and a sustained step from 100 to 55 yield “may lack half or more” for a measured 45% shortfall. The wording is qualified and the old warning had the same approximation. Consider “some” for shortfalls below 50% without changing detection thresholds.
- Verification covered the staged diff and 93 passing focused tests across reporting, rankings, route pop-ups, crash wording and corner history. A synthetic old map without SAID preserved its raw pattern. I did not rebuild the site or repeat the browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `c0e3deff0c79e44e47885a6434dc650da43b8e0c`
- SW48-01 fixed: the crash map's `modelSays` and `route_popups.model_says` give the rank (and any road note) alone when there is no estimate. Tests in tests/test_movement_page.py and tests/test_route_popups.py.
- SW48-02 fixed: `_too_wide` rounds the width to nine places as `_change` does. Test holds 18 to 14–32 (exactly 100 points), and 14–31 on the other side.
- SW48-03 fixed: a shortfall under half (level over 0.5; a fall of 40 to 50%) reads "nearly half" in both forms. No threshold for being short changed. Tests in tests/test_short_years.py and tests/test_reporting_caution.py.
- Verification: `make check` | tree above | passed, 2,360 tests | implementer. The 4 slow tests passed on the round 1 tree.

## Verdict, site-wording-48-1, round 2

- Tree: c0e3deff0c79e44e47885a6434dc650da43b8e0c
- SW48-01 resolved. Both pop-ups preserve the rank and omit the estimate for a null value. I also verified the route pop-up with the estimate field absent.
- SW48-02 resolved. The 18 to 14–32 case now meets the 100-point cutoff, while 18 to 14–31 stays below it.
- SW48-03 resolved. Both warning forms say “nearly half” for a 45% shortfall and “half or more” at 50%.
- All 47 focused tests passed, including the JavaScript pop-up checks. No blocking findings remain. I did not repeat the full site build or browser checks.
- Verdict: accepted
