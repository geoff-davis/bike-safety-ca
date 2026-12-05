# Review: unusual-corners

## Current state

- Status: complete (accepted, round 1)
- Next action: the user reads the page's wording; commit when the user asks
- Base commit: `8cd0a5e`; snapshot: `/tmp/bsc-review/unusual-corners-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `unusual-corners-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T01:17:33Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (issue #73):
  - The ranking table gains two columns, written by `model/ranking.py`:
    `background_bike_crashes` (the fit's `predicted`: the figure before the
    corner's own bike count is used) and `chance_above_background`
    (`crash_history.chance_above`: the share of the corner's gamma posterior,
    shape `prior_shape + observed` and rate `prior_shape / predicted + 1`,
    that lies above `predicted`). Both are empty for the hand-built blend.
    No existing column changes: the four site cities' rankings were rebuilt
    and every old column is identical.
  - `crash_history.unusual(observed, chance)` is the one rule for a corner
    with unusually many crashes: chance of 0.90 or more and two or more bike
    crashes on record.
  - `report/ranking.py`: `unusual(path)` gives the city's such corners (the
    same in-city rule as `top`: in the city or on its line), ordered by
    `expected_bike_crashes - background_bike_crashes`, with each corner's
    `place` in the city's ranking; `None` when the ranking has no background
    (columns absent, or all empty), an empty table when no corner qualifies.
    `stands_out(row)` is the corner's line.
  - `site/build.py`: a city page with a ranking that has a background shows
    "Corners with unusually many crashes" (an `h3` with a `title` hint) under
    the top corners: the first `TOP` (5), a note for a corner that is also
    among the page's top five, "No corner in the city stands out this way."
    for an empty list, and nothing at all when the ranking has no background.
  - `checks/unusual.py`: follows the corners picked by the rule in each
    hold-out window into the later years, against the background and the
    model's estimate, each scaled to the area's later total; a command like
    `checks.holdout`'s, with `--synthetic`.
  - `site/methods/risky-intersections.md` and `docs/guide.md` describe the
    list, the columns and the check.
- Changed areas and affected producers and consumers:
  - Producer: `python -m bike_safety_ca.model` (CSV and GeoJSON).
  - Consumers of the ranking file: `report/ranking.py` (`top`, `circles`,
    `markers`, `period` read columns by name and are unchanged), the site
    build. A ranking file written before this change still builds a site:
    it has no list.
- Pattern inventory (class-level fixes): not a class-level fix.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree on `8cd0a5e` | 789 passed, coverage 93% | slow tests deselected | implementer |
  | `python -m bike_safety_ca.checks.unusual --synthetic` | same | listed corners 2.4 times their background, 0.99 of the model's estimate | none | implementer |
  | rankings of four cities rebuilt and compared column by column | same | old columns identical; two added | none | implementer |
  | site built from the rebuilt rankings, city pages read | same | lists of 5 of 11, 9, 20 and 271 corners | thumbnails off | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Chance for counts 0, 1, 5 against a known gamma | `test_the_chance_of_being_above_the_background_follows_the_count` | caught | checked against Poisson tail values |
  | One crash on record, however sure, is not unusual | same test | caught | |
  | Blend: both columns empty | `test_ranking.py` blend test | caught | |
  | Fitted model: no-crash corners below background, chance under 0.5 | `test_the_command_writes_the_ranking_as_a_table_and_a_map_file` | caught | |
  | Ranking with no background columns, or all empty: `None` | `test_corners_with_unusually_many_crashes_are_listed_by_their_extra_crashes` | caught | |
  | Outside the city, one crash, chance under 0.9: left out; order by extra crashes | same test | caught | |
  | No corner qualifies: empty table, page says so | same test and `test_a_city_page_lists_the_corners_with_unusually_many_crashes` | caught | |
  | Corner also in the page's top five says so | site test | caught | |
  | More than five qualify: "are listed, of N" | not exercised | | seen on the real pages only |
  | A window with no fit or no later crash gives no rows | `follow_up` on the synthetic city | not exercised | the report of an empty table is tested |

- Settled decisions (do not re-report):
  - The rule (0.90 and two or more crashes), the order (extra crashes), five
    corners on the page and the heading are the user's decisions.
  - The wording on the page and in the methods page is the user's to settle.
  - The model is not changed and not re-chosen; the list is a second reading
    of the same fit.
  - The figures quoted in the methods page come from runs on real crash
    tables, which the reviewer does not see.
- Known limitations and out of scope:
  - The crash map's "Show" menu has no choice for these corners yet, and a
    corner's repeated collision pattern and a mark for school routes are not
    shown yet: later changes.
  - The how-to guide (branch `how-to`, not merged) does not mention the list.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Reviewed the gamma posterior tail calculation, unchanged model estimates, added CSV/GeoJSON columns and blend behavior, shared selection rule, in-city filtering/place numbering, extra-crash ordering, city-page rendering and follow-up normalization. The formulas match the stated conditional gamma–Poisson model.
- Validation: focused snapshot run excluding `tests/test_ranking.py` completed with **96 passed, 1 failed**; that failure was an existing config test encountering the missing snapshot file `demo/claremont/area.geojson` before reaching its intended validation. Including `tests/test_ranking.py` stopped collection for the same missing file. These are snapshot-fixture limitations, not a regression found in the change.
- Additional synthetic checks passed: ran `checks.unusual --synthetic` (listed corners: 2.37 times background, 0.99 times model); exercised `model.ranking.rank` with synthetic placed intersections/crashes and its CSV consumer, verifying positive backgrounds, valid probabilities, unchanged score/estimate equality, and more than five qualifying corners in descending excess order. Independently exercised no-fit and no-later-crash follow-up paths.
- Review confined to `/tmp/bsc-review/unusual-corners-r1/` and this handoff, with temporary synthetic probe data only. No real crash records or generated outputs inspected; real-city results and unchanged-column comparisons remain the implementer's reported verification. Wording remains the user's decision.
- Acceptance does not authorize a commit, push, merge or deployment.
