# Review: crash-review-fixes

## Current state

- Status: complete
- Next action: none (accepted in round 2)
- Base commit: `9b6690f`; snapshot: `/tmp/bsc-review/crash-review-fixes-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-review-fixes-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-cse_01DV634HkthVFQbiXhcn8646`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T01:08:21Z`

## Handoff, round 1

- Tree: `d057689ff846f31501c1b85019a05dbaf5576ec6`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff, 2026-12-21: "Let's fix the things you recommend fixing now"):
  1. No page says a stand-out corner is "unlikely to be chance alone". A corner at 95% or more is "hard to explain by chance"; one from 90% to 95% has nothing said about chance ("–" in tables). Two-crash corners still say "too few to be sure". The list's rule and order do not change.
  2. `crashes.merge.duplicate_reports` also pairs two reports of one agency, on one day, within 60 minutes, 100 m and the same road pair, that name the same cyclists by sex and exact known age, however the other party is coded. The other two rules pair what they did before.
  3. The model's estimate is called "Our estimate for this intersection", not "Expected at an intersection like this", which read like the similar-intersection figure beside it. Corner pages also give it over the count's own years (`wl`).
  4. City slides: risky corners are "Judged by crashes there and along its streets."; the crash-pattern slide and its question use the first stand-out corner inside the city where at least half the crashes share one conflict (`Facts.alike`), and are left out where there is none.
  5. "some reports missing" beside the crash count on the home page, the city name on "Cities side by side", the total in the site's deck; and the city's reporting sentence on both printed lists. Only for cities whose pages already carry `reporting_caution`.
- Changed areas and affected producers and consumers: `crashes/merge.py`; `report/ranking.py` (words, printed lists), `report/__main__.py`, `report/movement_map.html`; `site/{build,city_report,corner_pages,deck,route_popups}.py`, `style.css`; `actions/narrative.py` (allowed words); the methods page.
- Pattern inventory: `grep -rniE "unlikely to be chance|very unlikely|Expected at an intersection"` over `src`, `site` and `tests` finds no reader-facing use. `docs/demo/crash_movement_map.html` is an older committed export and is left as made.
- Verification: `make lint`, `make typecheck` pass; full test run without the slow ones, 2,335 passed; run by the implementer on this tree.
- Seen in a browser: the home page at 1200 and 390 px, the side-by-side page, the deck total and, on a map made again with this tree: at 390 px, the stand-out view, a risky corner opened from a shared `?corner=` link (the pop-up has the new estimate line) and a shared link to a place's crashes; the print preview of the stand-out view; and 1200 px. Labels, circles, key and panels as before apart from the words.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | same cyclist: minutes ≤ 60 | `test_one_agency_s_two_reports_of_the_same_cyclist_are_one_crash` at 60 and 61 | caught | |
  | same cyclist: agency, road pair, age, number of cyclists | same test | caught | |
  | unknown sex or age is no match | `test_a_cyclist_of_unknown_age_or_sex_is_not_known_to_be_the_same` | caught | |
  | half the crashes share a conflict | `test_the_crash_pattern_slide_needs_half_the_crashes_to_share_one` | caught | 3 of 6 yes, 2 of 5 no |
  | no chance words below 95% | `test_templated_joins_read_for_none_one_and_many`, `tests/test_report_ranking.py` | caught | |
  | mark only with a reporting caution | `test_a_city_with_missing_reports_has_a_mark_beside_its_count`, `test_the_printed_list_says_where_police_reports_are_missing` | caught | |

- Settled decisions (do not re-report): the wording above; the 60 minutes; the 90% and 95% cuts stay.
- Known limitations and out of scope: the cities' tables, rankings and maps are made again after this merges, in a change of their own (`site/cities.yaml`). Until then the published maps keep the old words. Road size as a model input is not changed.

### Verdict, crash-review-fixes-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: d057689ff846f31501c1b85019a05dbaf5576ec6
- CRF-01 (confirmed, blocking), src/bike_safety_ca/site/city_report.py:1961–1967 and actions/facts.py:1567–1583,1612–1619. A risky corner that stands out but misses the report's main list still gets “more than chance would likely explain” whenever it has over two crashes. I rendered the test_actions town with Main / Pine at 3 crashes, background 2.1, estimate 2.2 and probability 0.92, plus enough higher-extra corners to put it past the 25 places. The risky section printed that claim. The risk rows carry no 95% flag and the risk.standout unit also describes the whole group as beyond chance. Carry the threshold through to this section, omit the claim below 95% or when unknown, retain the few-crash caveat and align the unit. Test an unlisted risky stand-out at 92% and 95%.
- CRF-02 (confirmed, blocking against criterion 2), src/bike_safety_ca/crashes/merge.py:808–811,831–837. The new rule uses place(), which substitutes the road pair when distance is unknown. In a synthetic same-agency pair at Main / Oak at 09:10 and 09:50 with signatures 1:M:30,4:F:41 and 4:F:41,9:M:998, points 101 m apart gave zero matches, but removing the second point gave one. The road pair alone cannot establish the required 100 m limit. Require a known distance within 100 m for the new branch and keep the existing fallback for the two older rules. Cover missing geometry alongside 100 and 101 m.
- The staged diff reversed cleanly. All 357 targeted tests passed across merge, deck, ranking, report ranking, route popups, site, corner states, school, city summary and few crashes. I used synthetic inputs and did not repeat the browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `fbf6823a5a88ffec16b407f366ae157ba7e10752`
- Snapshot: `/tmp/bsc-review/crash-review-fixes-r2/`
- CRF-01: confirmed and fixed. The risk rows carry `very_likely` (`actions/facts.py`, false when the chance is not known); the risky section says "hard to explain by chance" only then, and nothing about chance otherwise; the few-crash caution is kept; the `risk.standout` unit no longer speaks of chance as an explanation. Tests: `tests/test_actions.py`, the column and both wordings.
- CRF-02: confirmed and fixed. The new branch needs a known distance within 100 m; the two older rules keep their fallback. Tests at 100 m, 101 m and with no second point. The rule still finds every pair it found before in the 22 cities' tables.
- Correction, minutes after the first request: that tree failed the type check on one test line in `tests/test_merge.py`; fixed, the tree and snapshot above replaced.
- Verification: `make lint`, `make typecheck`, and the merge, actions, city summary, report ranking and few-crash tests (279) pass.

### Verdict, crash-review-fixes-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: fbf6823a5a88ffec16b407f366ae157ba7e10752
- Reviewed the replacement snapshot including the corrected tests/test_merge.py. All staged blob IDs matched and the diff reversed cleanly. Reverting only the handoff's own tree line and correction in memory reproduced the requested tree ID.
- CRF-01 resolved. With Main / Pine outside the report's first 25 places, the risky section said nothing about chance at 92% and 94.99% and said “hard to explain by chance” at 95%.
- CRF-02 resolved. The same-cyclist rule matched at 100 m and rejected 101 m and a missing point. Both older rules retained their missing-point fallback.
- All 279 targeted tests passed on the replacement snapshot, including the Chrome briefing print test. I used synthetic inputs and did not repeat the real-city comparison. No open findings.
- Verdict: accepted
