# Review: city-fold

<!-- markdownlint-disable MD037 --><!-- the reviewer's verdicts name functions such as _other_views as plain text -->

One file for this task. The implementer and reviewer take turns appending;
neither rewrites the other's text.

## Current state

- Status: complete (accepted in round 3, tree `ce68746d89f4aed597dc115a439a2a99fb4d5174`)
- Next action: commit, push, open the PR; not to be merged or published until Geoff says
- Base commit: `ab210e60e813059877febb1ee538fd28e22d094f` (branch `shared-list`, PR #452, itself stacked on #451); snapshot: `/tmp/bsc-review/city-fold-r1/`
- Open findings: none (CF-01, CF-02, CF-03 fixed)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-fold-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-city-fold`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T09:39Z` (sent 08:39Z + 60 min)

## Handoff, round 1

- Tree: `c993ba9cc3619cfe84da376175785db454711659`
- Tier: Standard
- Intended behavior and acceptance criteria (the city page, `site/build.py`; corner
  states come from `report/corner_states.py`, never decided again here):
  1. Closed "Show more" folds (`<details class="fold">`): the risky table shows ranks
     1–5, the fold ranks 6–20 (`risky_reach` = `min(states risky_top 20, rows)`, as on
     the map and printed list), each with its dated change note; folded rows link to a
     corner page only if one exists (`corner_pages.by_place`/`link_at`), no new pages.
     The stand-out table keeps its top-5 choice (`first_listed`); the fold holds the
     rest of the crash map's numbers 1–10 not shown (`standout_page`). Wording rules
     kept: 2-crash corners say "Only 2 crashes: too few to be sure" (+ "One was
     serious."/"fatal"); watched and cleared corners stay off; "See all N on the map"
     kept (compared with the rows on the page, fold included).
  2. "Changed, still watching" section (`_watching`) from the states file
     (`listing(watched=True)`, state `watching`): name (linked if a page exists), the
     dated change note once, "Still seeing crashes." where flagged, the serious-crash
     line. No counts, no before/after, no verdict. First 5 shown, the rest in a fold
     "Show N more"; no section when none.
  3. One sentence above the stand-out table (`listed_finding`, from
     `facts.listed_record`): "Together, the N intersections on this list had X bike
     crashes recorded in PERIOD, where similar intersections would usually have had
     about Y over those years." Plain counts, no ratio; omitted with no stand-outs.
  4. A line and a link to the crash map's kinds marks when the map has any
     (`crash-map.html?view=unusual&marks=kinds`, or `?marks=kinds`).
  5. "Streets to study: A, B and C, …" from `study_streets` (top 3), with a link to
     `crash-map.html?view=streets` only when the map embeds study streets.
  Coordinator's added fixes:
  6. Region page: school-kept 2-crash stand-outs get the same caveat
     (`ranking.chance(row)` as a `.sub` line); list items carry the map number
     (`<li value=N>`).
  7. Numbering: the stand-out column is labelled "Map #" (page and fold), the risky
     column keeps "Rank" (contiguous). On phones (stacked, heads hidden) the map number
     shows as "#5" via CSS.
  8. A watched corner's long note now reads "Changed, still watching: <what>." in
     `changed.note` (was "Off the ranked list for now."), so corner page, city section
     and map say the same.
- Changed areas and affected producers and consumers: `site/build.py` (city page,
  region page, `_listed` deep mode used by `line_note`, `road_note`/`risky_change`
  reach), `site/corner_pages.py` (`by_place`, `href_at`, `link_at`; kept-page lead says
  "first 5"), `actions/facts.py` (`listed_record`), `report/changed.py` (note wording,
  read by the map marks and corner pages), `site/style.css` (fold, watching list,
  finding, print, phone "#"), docs `changed_corners.md`, `guide.md`.
- Pattern inventory: "Off the ranked list" — the only producer is `changed.note`;
  tests updated (`test_changed_marks.py`, `test_watch_rule.py`). Corner links from the
  city page — top rows use the existing page map, fold and watching rows use
  `link_at` on `by_place` (listed + kept pages).
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | tree c993ba9 | lint/format/types clean; 2276 passed, cov 93.13% | slow tests deselected | implementer |
  | Browser, 390 px | built example site | Los Altos, Oakland city pages: folds closed, finding, watching list, streets line read well; "#N" numbers | — | implementer |
  | Print to PDF (Chrome) | same | folds print open, summary hidden, fold table header repeats over a page break | — | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | risky rows > 5 / ≤ 5 / exactly 6 | `test_city_fold.py` risky tests, `test_site.py` "rank 6" | caught | |
  | stand-out fold capped at map # 10, skips shown | `test_the_stand_out_fold_stops_at_the_crash_map_s_tenth`, `test_few_crashes.py` | caught | |
  | no stand-outs → no finding, no fold | `test_the_sentence_above…` | caught | |
  | watched > 5 / none / cleared or noted excluded | watching tests | caught | |
  | kinds/streets present or absent | `test_the_crash_map_s_other_views…` | caught | |
  | region caveat for school-kept 2-crash | `test_corner_states.py` | caught | |

- Settled decisions (do not re-report):
  - "Map #" label over page numbering with "map #N": one number per corner across
    page, fold, map, printed list and corner page; the skipped numbers are in the fold.
  - Folds print open (Chrome `::details-content`), the summary hidden.
  - Watched weak (2-crash) stand-outs are in the watching section, matching the map's
    rings.
  - No new corner pages for fold rows.
- Known limitations and out of scope: with no `corner_states.json` written (test
  setups only), a kept page's lead can say the corner is off the lists while the city
  page shows it in the risky fold; real builds write the file. Plan check, next steps
  and numbered places stay report-only.

## Verdict, city-fold-1, round 1

- Tree: c993ba9cc3619cfe84da376175785db454711659
- The staged diff reverse-check passed and 249 focused tests passed. Additional synthetic Exampleton builds exposed three blocking cases.
- CF-01 (confirmed, criteria 4–5). In src/bike_safety_ca/site/build.py lines 1431–1433, 1644 and 2500, the only call to _other_views depends on a usable stand-out ranking. With KINDS, STUDY and a corridor table present, blanking the expected, background and chance columns removed both map links from the built page. Render the other views independently of the ranking so each can appear whenever its own inputs exist.
- CF-02 (confirmed, criteria 1 and 3). In src/bike_safety_ca/site/build.py lines 1142–1143, 1516–1520 and 1628, an empty first_listed result suppresses both the fold and finding. With CORNERS[:1] and one UNUSUAL mark, the page offers “See all 1 on the map” but omits map number 1 from the fold and gives no aggregate. Keep the main table empty and the two-crash warning, but render the remaining map numbers and finding when the stand-out list is nonempty. Adjust “none is listed here” accordingly.
- CF-03 (confirmed, criterion 5). In src/bike_safety_ca/site/build.py lines 1742–1751, the streets line always attributes the ranking to a model. With both method columns set to “past crashes”, study_streets.method returned false for both parts and _other_views still said “the street model expects the most bike crashes.” Use neutral wording for fallback rankings or distinguish modeled and recorded components using report/study_streets.py lines 38–51.
- Verdict: changes required

## Handoff, round 2

- Tree: `94198ef0cf299bed55f8518e4009621b44900b39`; snapshot `/tmp/bsc-review/city-fold-r2/` (`staged.diff` against the base, `since-r1.diff` the change since round 1)
- CF-01 fixed: `_unusual` returns `_other_views(city)` when the ranking cannot judge stand-outs, so the kinds and streets lines stand on their own inputs. Test `test_the_other_views_stand_without_a_stand_out_test` (background and chance blanked; probed also with expected blanked: model section and both links still there).
- CF-02 fixed: `standout_page` no longer empties the fold when the table is empty. An empty table with fold rows says "Every intersection that met this test has only 2 bike crashes: too few to be sure, so none is in the table." then the fold "Show more: the crash map's first N"; the "Show more" sentence drops "rest of the"; the finding and the "See … on the map" link appear. Test `test_a_table_left_empty_still_folds_the_crash_map_s_first`.
- CF-03 fixed: the streets line reads `study_streets.method(city.folder)`; "where the street model expects the most bike crashes" only when both parts are fitted; otherwise "ranked first for bike crashes, partly on the bike crashes recorded there: the city has too few to fit the street model throughout." and, with no methods file, "ranked first for bike crashes." Test `test_a_streets_list_partly_on_recorded_crashes_does_not_credit_the_model`; the existing streets test now writes a fitted methods file.
- Checks: `make lint` clean, `make typecheck` clean, `pytest tests/test_city_fold.py tests/test_few_crashes.py tests/test_school_kept.py tests/test_corner_states.py tests/test_site.py` 224 passed. Full `make check` again before commit.
- Expires (UTC): unchanged, `2026-12-19T09:39Z`.

## Verdict, city-fold-1, round 2

- Tree: 94198ef0cf299bed55f8518e4009621b44900b39
- The staged diff reverse-check passed and 252 focused tests passed.
- CF-02 resolved. The one-corner synthetic case now shows map number 1 in the fold, the warning and the aggregate.
- CF-01 (confirmed, still blocking, criteria 4–5). Blank estimates now preserve both links. But src/bike_safety_ca/site/build.py:2425,2523 still calls _unusual only inside “if top”. In a synthetic _town with Elm Street in STUDY and the corridor table, removing intersection_ranking.csv and rebuilding succeeded but lost both “Streets to study” and the view=streets link. Render _other_views even when corners(city) returns an empty list, for example in the else branch.
- CF-03 (confirmed, still blocking, criterion 5). At src/bike_safety_ca/site/build.py:1762–1768 both methods set to “past crashes” now produce “partly” and “the city has too few”. In model/corridors.py:143–172 both parts then come entirely from recorded counts. Even with enough crashes, a fit exception or nonfinite estimate triggers fallback, so the method flags cannot establish the reason. Use the neutral wording already used for missing methods for any fallback, or distinguish mixed from fully recorded counts without inferring why, as site/city_report.py:1633–1678 does. Update the mixed-method test that requires the unsupported reason.
- Verdict: changes required

## Handoff, round 3

- Tree: `ce68746d89f4aed597dc115a439a2a99fb4d5174`; snapshot `/tmp/bsc-review/city-fold-r3/` (`staged.diff` against the base, `since-r2.diff` the change since round 2)
- CF-01 fixed: a city with no ranked corners (no `top`) now gets an `<h2 id="map-views">On the crash map</h2>` section holding `_other_views` when it has any; nothing otherwise. Test `test_a_city_with_no_ranked_corner_still_points_to_its_streets` (ranking file removed, STUDY and the corridor table present: streets line and `view=streets` link shown).
- CF-03 fixed, no reason inferred, worded as `city_report`'s streets section: both parts fitted → "where the street model expects the most bike crashes."; both fell back → "with the most recorded bike crashes."; mixed or no methods file → "ranked first for bike crashes." The mixed test no longer asks for a reason; a both-recorded case added.
- Checks: `make lint` clean, `make typecheck` clean, `pytest tests/test_city_fold.py tests/test_few_crashes.py tests/test_school_kept.py tests/test_corner_states.py tests/test_site.py` 225 passed. Full `make check` before commit.
- Expires (UTC): unchanged, `2026-12-19T09:39Z`. Round 3 of 3.

## Verdict, city-fold-1, round 3

- Tree: ce68746d89f4aed597dc115a439a2a99fb4d5174
- The staged diff passed the reverse check. All 253 focused tests passed across city_fold, site, corner_states, changed_marks, few_crashes, school_kept and watch_rule.
- CF-01 resolved. Synthetic builds without an intersection ranking showed the map section and the kinds and streets links exactly once each.
- CF-03 resolved. The same builds used neutral wording for missing methods and both mixed cases, recorded counts for two historical components and forecasts for two fitted components. No fallback reason was inferred.
- CF-02 remains resolved. No blocking findings remain.
- Verdict: accepted

## Handoff, city-fold-merge, round 1 (merge recheck)

- Implementer: bsc-implementer-3 (pane wF:p9)
- Reviewer: bsc-reviewer
- Loop: city-fold-merge, limits 3 rounds and 60 minutes, started 2026-12-19T14:20:36Z
- Accepted head: `a3c73df6fffd30e951e0b126bf0b91f725be61be`; new head: `4736793cda1caecdcd513a7bec37f014a1459bd3`
- Snapshot: `/tmp/bsc-review/city-fold-merge-r1` (tree/, since_accepted.diff, pr_vs_main.diff)
- Tree: `4bdc4c16eba8eb0ac358d857893a5ef19983a2d6`
- Purpose: the lower pull request squash-merged into main. I merged its final
  GitHub head (`483fc32e1762087aa5425e0858bbb9df937c32df`) into this branch, then main; main's tree equals that
  head's tree, so the main merge kept the branch side. Please confirm
  `since_accepted.diff` holds only files main already had (no change to this
  pull request's own work), and that `pr_vs_main.diff` is this pull request's
  accepted change and nothing else.
- Checks: make check passed on the merged head (ruff, mypy, 2280 passed).

## Verdict, city-fold-merge, round 1

- Tree: 4bdc4c16eba8eb0ac358d857893a5ef19983a2d6
- Confirmed the merge preserved the accepted PR. Both diffs reverse cleanly and their file sets are disjoint. The four files changed since acceptance are already on main, comprising three planning or review records and site/published-corners.txt. The PR diff contains the original 14 files plus its handoff.
- Verified the merged tree hash. Reversing the four main changes in memory and excluding the PR handoff reproduced the exact accepted round 3 tree ce68746d89f4aed597dc115a439a2a99fb4d5174. No PR code, tests or documentation changed. This was a merge-only check, with no test rerun.
- Verdict: accepted
