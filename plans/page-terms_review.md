# Review: page-terms (#308, page wording)

## Current state

- Status: complete (accepted round 2)
- Next action: bsc-reviewer reviews round 1
- Base commit: `091950deaae42d653f8f6d0133d326dc7a2986ae`; snapshot: `/tmp/bsc-review/page-terms-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `page-terms-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-page-terms`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T03:37Z`

## Handoff, round 1

- Tree: `671582a006cffb742a905d84eab85adcc033296a`
- Tier: Standard
- Intended behavior and acceptance criteria: issue #308, the page side (the crash map side merged as PR 339). The two rankings keep their names ("Risky intersections", "Stand-out corners", Geoff's decision) and get one shared one-line definition each, the same text on the city page, the regional page, the guide and the crash map. The city page also says, beside the risky table, why its two columns do not compare as they stand (counts over the ranking's years, estimates per 10 years), in the words the crash map's `BASES()` uses.
  - `ranking.RISKY_DEF` / `ranking.STANDOUT_DEF`: identical to `RISKDEF` / `STANDDEF` in `report/movement_map.html` (a test checks the map's literals against them, and the guide's two bullets against them).
  - `ranking.bases(years)`: the map's BASES sentence; empty when years unknown or the span is 10 years.
  - City page: `_definition(RISKY_DEF)` after the "Risky intersections" heading; `bases` as a `p.sub` after the table when the table has an Expected column; `_definition(STANDOUT_DEF)` after the stand-out `h3`, its paragraph reworded to follow it.
  - Region page: the lead's own two-clause definitions replaced by the two shared definitions after the lead.
  - Guide (`site/how-to.md`, "Find intersections to investigate"): the two bullets give the shared definitions, the time-base explanation with a worked 12-year example, and that the city page calls the stand-out list "More crashes than similar corners".
- Changed areas: `report/ranking.py`, `site/build.py` (`_definition`, `region_page`, city page risky section, `_unusual`), `site/how-to.md`, `tests/test_site.py` (two new tests; one changed assertion: the stand-out paragraph's wording changed on purpose, see above).
- Pattern inventory: other places that name the rankings: the city page's stand-out card (#313, already defines with years, unchanged); the guide's table at the top and the map walkthrough (descriptive, unchanged); the printed city report (`city_report.py`) is outside this issue's listed surfaces.
- Verification: `make check` | staged tree | 1865 passed | none | bsc-implementer-5. Real site built into a temp folder: Los Altos's model section reads definition, sentence, table, then "The crash counts cover 2015–2026, 12 years; ... comes to 1.2 times the figure shown."; the region page shows both definitions after its lead. Plain paragraphs only, no new CSS, so phone and print layout follow the page's existing `p`/`p.sub` rules.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | span ≠ 10 → bases shown | test_a_city_page_lists_the_corners_with_unusually_many_crashes, test_the_time_bases_are_said_only_when_they_differ | caught | 2019–2020 → 0.2 |
  | span = 10 / years unknown → no bases | test_the_time_bases_are_said_only_when_they_differ | caught | |
  | no Expected column → no bases | not exercised by a dedicated test | not exercised | guarded by `expects` |
  | map, guide, pages share text | test_the_rankings_are_defined_alike_on_the_pages_the_guide_and_the_map + page assertions | caught | |

- Settled decisions (do not re-report): names Risky intersections / Stand-out corners stay (Geoff); the model is unchanged; definitions are text-escaped with `quote=False` (they hold an apostrophe-free text, bases holds "count's"); crash map file not touched.
- Known limitations and out of scope: no publish; printed city report wording unchanged.

## Verdict, page-terms-1, round 1

- PT-01 (confirmed, blocking wording regression) — `src/bike_safety_ca/site/build.py:1515` unconditionally describes the city's Risky list as the corners where the crash model estimates the most bike crashes. With the Exampleton ranking dated 2015–2026 and `expected_bike_crashes` set to NaN throughout, the page shows that definition and calls the ranking an estimate. The same section then says the model could not be fitted and the hand-built blend gives only an order. The table correctly has no Expected column or conversion. This contradiction also occurs with the blend fixture at `tests/test_site.py:2567`.
- Keep the shared definition for fitted rankings. For a blend, explain beside the heading that the city's order comes from the fallback and gives no expected count. Check the rendered introduction in the existing blend test. Where the regional list includes such a city, qualify the general definition for that exception too.
- All 149 site and ranking tests passed. Synthetic fitted rankings showed the conversion for 12 years and omitted it for 10 years.
- Verdict: changes required

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/page-terms-r2/`; Tree: `dcdf467feafded81fc06255ffa4bccf2c3191a2f`
- PT-01 fixed: `ranking.RISKY_BLEND_DEF` ("Risky intersections: here the crash model could not be fitted, so the corners are put in order by a hand-built blend of their crash records. An order for comparing corners, not an estimate, a per-trip risk or a forecast.") replaces `RISKY_DEF` on a city page when `estimated(city)` is false. The region page keeps the general definitions and adds a `p.sub` naming the cities whose risky list is the blend's order ("In X, the crash model could not be fitted, so the risky intersections are put in order by a hand-built blend of their crash records: an order, not an estimate."); none when every list is fitted.
- Tests: `test_the_model_text_fits_what_the_ranking_gives` now checks the blend definition, no fitted definition, no time-base sentence, and the region note; the region test checks no note when all are fitted.
- Checks: `make lint`, `make typecheck` pass; `pytest tests/test_site.py tests/test_ranking*.py`: 142 passed.

## Verdict, page-terms-1, round 2

- Tree: `dcdf467feafded81fc06255ffa4bccf2c3191a2f`
- PT-01 resolved. Synthetic builds with zero, one and two fallback rankings named exactly the affected cities in the regional note and omitted the note when both models were fitted. Only fitted rankings showed the 12-year conversion. The fallback definition explained that the order gives no estimate.
- All 162 site and ranking tests passed. No blocking findings remain.
- Verdict: accepted
