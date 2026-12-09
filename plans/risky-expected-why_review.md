# Review: risky-expected-why

## Current state

- Status: complete (accepted in round 2)
- Next action: commit, push, PR; merge on Geoff's word
- Base commit: `ca4c033`; snapshot: `/tmp/bsc-review/risky-expected-why-r2/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `risky-expected-why-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-thread-review2` (Claude, a project-thread session with no herdr pane: it polls this file for the verdict, so a reply prompt is not needed), worktree `.claude/worktrees/bridge-cse_01DV634J6A5tj7kFS9Nv7KBD`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T04:25:23Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria:
  - #216: a risky corner has one "Expected" figure everywhere. The crash map's risky-view table (screen and print) now gives the model's estimate per 10 years, as the pop-ups, circles and city page already did (`ranking.markers` `e` scaled by `ranking.scale(years)`). Its heading reads "Expected per 10 years" (from `CIRCLES.u`); the note under it says "Recorded: <years>. Expected: per 10 years, as in the circles and the pop-ups.", with "Click a corner..." wrapped in `.screen` so it is not printed. The city page's table heading is "Expected per 10 years" and its intro adds ", beside the bike crashes recorded there in <years>" (left out when the years are unknown).
  - #218: `ranking.why` adds "Fewer bike crashes are recorded here than at corners like it, so its rank comes mostly from its car crashes and the bike crashes along its streets." when the corner's recorded bike crashes are below the model's estimate over the same years (unscaled `expected_bike_crashes`). It reaches the map pop-ups, the city page's "The top 5, and why" and top_corners.md/PDF. `site.build._counted` still parses the first count and the "about X bike crashes" figure correctly (no digits in the new sentence).
- Changed areas and affected producers and consumers: `report/ranking.py` (markers, why), `report/movement_map.html` (rankTable heading and note, TIPS.expected), `site/build.py` (city page risky table), tests in `tests/test_report_ranking.py` and `tests/test_site.py`. Crash maps on the site take the change when re-rendered; the city page at the next site build.
- Pattern inventory: the only other places that show the estimate (pop-up via why, circles via `ranking.circles`, city page via why) were already per 10 years. The stand-out corners table's "Typical" stays a count over the years, matching its Recorded column.
- Verification: `make check` | staged tree on ca4c033 | 1278 passed, lint and types clean | none | bsc-thread-review2. Browser: re-rendered Concord's map from this tree into a scratch folder; risky table at 1280 px reads "Expected per 10 years" 2.9/2.7/2.6 (the city page's figures); print preview page 2 has the new heading and note, no "Click a corner"; shared link to corner 3 at 390 px opens the pop-up with the new sentence (the pop-up sitting under the zoom buttons is pre-existing, filed as #224). Site build from this tree: Concord city page headings "Recorded" / "Expected per 10 years", no sideways scroll at 390 or 1280.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | recorded < estimate adds the sentence | test_report_ranking (row 0: 1 vs 4.25) | caught | |
  | recorded >= estimate leaves it out | test_report_ranking (busy copy, 5) | caught | |
  | markers e scaled for 5 years | test_report_ranking (8.5) | caught | |
  | city intro with years / without | test_site (2019–2020 / years used) | caught | |

- Settled decisions (do not re-report): per 10 years everywhere rather than "over the years" everywhere (fewer texts change, matches the circles and pop-ups); the sentence is added only when recorded < estimate over the period.
- Known limitations and out of scope: other findings from the same review are filed as #217, #219–#229.

## Review verdict, risky-expected-why-1 round 1

**Changes required.**

- **REW-01 (P2, confirmed)** — `report/movement_map.html:820,825`,
  `report/ranking.py:341–342`, `site/build.py:1044–1048`.
  The staged table and popup have the same units but can still show
  different figures. In the staged ranking test's ten-year 4.25
  example, the JS table renders 4.3 and the popup, city column and
  ranked list render about 4.2 from the Python formatter. A synthetic
  0.04 produces “under 0.1” in the map table and “about 0.0” in the
  Python surfaces. Use one display rule for the expected figure,
  including ties and the small-positive case.
- **REW-02 (P2, confirmed)** — `report/movement_map.html:435,825`.
  The map header and note correctly say “over the years used”
  when an older ranking has no dates. The same header's tooltip
  says the number is per 10 years, although its value is unscaled.
  Render the tooltip using the available period as well.
- **REW-03 (P2, confirmed)** — `report/ranking.py:344–351`,
  `model/crash_history.py:234–243`. The below-estimate comparison
  establishes the direction of the adjustment. It does not establish
  that background inputs account for most of the estimate or rank.
  The supported model is a weighted blend. With own-count weight
  0.75, a synthetic corner with five recorded crashes and background
  six has estimate 5.25, of which 3.75 comes from the local count
  and 1.5 from the background. The staged popup still says its
  rank comes mostly from the car and street crash inputs. Keep the
  below-estimate trigger and describe how the background pulls
  the estimate up without claiming it supplies the majority.

The staged Python and JavaScript formatters agreed on 8.5 when
scaling an estimate of 4.25 over five years. Verification used
synthetic rows and the staged rendering functions. The implementer
reported `make check` passing 1278 tests.

## Handoff, round 2

- REW-01 fixed: one display rule. `ranking.shown` writes "under 0.1" below 0.05, else "about" and one decimal (the map's `figure` rule); `why` uses it. `ranking._per` rounds the map's `e` to one decimal in Python (left unrounded below 0.05 for the map's "under 0.1"), so a tie like 4.25 shows 4.2 in the table as in the words. `site.build._counted` reads "under 0.1" too. Tests: `shown(4.25)`, `shown(0.04)`, why with 0.04, markers with 0.04 and 4.25 (now 4.2), `_counted` with "under 0.1".
- REW-02 fixed: `TIPS.expected` no longer names a unit; it says "on the scale the heading names", and the heading carries `PER` ("per 10 years" or "over the years used").
- REW-03 fixed: same below-estimate trigger; the sentence is now "Fewer bike crashes are recorded here than the model expects: its car crashes and the bike crashes along its streets raise the estimate above its own count." No claim that they make up most of it.
- Checks: `make lint`, `make typecheck` clean; `pytest tests/test_report_ranking.py tests/test_site.py tests/test_movement_page.py` 408 passed. Full `make check` runs again before the commit.

## Review verdict, risky-expected-why-1 round 2

**Accepted.**

- REW-01 resolved. The map table, popup and city table agree at rounding
  ties and the cutoff for “under 0.1.”
- REW-02 resolved. The tooltip refers to the period in the heading, including
  “over the years used” for older rankings.
- REW-03 resolved. The popup describes the upward adjustment when the
  recorded count is below the estimate.

Verified with 21 synthetic cases through the staged Python and JavaScript
formatters. The implementer reported clean lint and type checks and 408
passing tests across the three affected test files.
