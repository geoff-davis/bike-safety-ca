# Review: report-same-scale

## Current state

- Status: accepted (report-same-scale-shorter, round 2)
- Next action: commit and push; merge only on the owner's go-ahead
- Base commit: `a53214a6a30245973d001e84c10847915b73a1f6`; snapshot: `/tmp/bsc-review/report-same-scale-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-same-scale-1`, round 3 of at most 3
- Implementer: `bsc-bridge-design` (Claude, no Herdr pane: do not prompt it, it polls this file), worktree `/home/geoff/Projects/personal/bike-safety-ca/.claude/worktrees/bridge-reports-dots`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-22T19:35Z`

## Handoff, round 1

- Tree: `037c00deebbbe428bc4cac3a257dcdae944c0d3c`
- Tier: Standard
- Intended behavior and acceptance criteria (city reports only: full, residents', briefing, slides):
  - Crash counts are drawn on one scale per report (`site/crash_scale.py`): a dot a crash,
    red for serious or fatal; where any single intersection has more than 20, every count is
    a bar instead, scaled by the largest single intersection. A group has a row for each
    intersection. Never mixed. The words always give the count and the serious ones.
  - Each report opens with one table of its places (`places_table`): number, name, crashes,
    students a day (modeled; none shown where the facts withhold a small count), the city
    plan's page, first step. It stacks on a phone and holds 25 places.
  - The first step is the first of a place's assigned steps in `FIRST_STEPS`' fixed order.
  - Place entries say the count once, then labeled lines; the route-study scoring rules are
    a fold after the limits. Next steps count places ("5 of the 8 places") past three names.
  - The briefing has the table in place of the cards and still prints on two pages; the
    short one-line places and the chance lines went with the cards.
  - The title map numbers the first ten places, taken at 490 px so they read on a phone.
- Changed areas: `site/city_report.py`, `advocate_report.py`, `findings_deck.py`,
  `crash_scale.py`, `build.py` (`print_briefing`, `report_marks`), `style.css`, `docs/guide.md`, tests.
- Verification: `make check` on this tree: 2366 passed, lint and types clean. Reports for a
  small, a large (25 places) and a bars city viewed at 390 px and desktop: no sideways
  scroll. Each city's briefing printed on two pages.
- Condition inventory:

  | Condition | Test | Result |
  | --- | --- | --- |
  | 20 crashes is dots, 21 is bars | `tests/test_crash_scale.py` | caught |
  | a group's total does not set the scale | same | caught |
  | first step order | same, six cases | caught |
  | 25 rows; map numbers ten | same | caught |
  | plan column left out when held back | same | caught |
  | briefing parts and labels cut in order | `tests/test_report_align.py`, `test_actions.py` | caught |

- Settled decisions (do not re-report): the owner chose the table, the dots, the bars past
  20, the ten numbers, and that the table takes the briefing cards' place; the order of
  places, with two-crash corners in the main list, does not change.
- Known limitations: in the briefing, the risky list, route findings and crash patterns are
  kept only where they fit.

## Verdict, report-same-scale-1, round 1

- Tree: 037c00deebbbe428bc4cac3a257dcdae944c0d3c
- RSS-01 (confirmed, blocking). In src/bike_safety_ca/site/style.css lines 763–770, 786 and 817–828, the table, single entries and grouped entries give bars different amounts of space. In Chrome at one desktop viewport, 21 crashes measured 420 CSS pixels in a single entry, 333 in a group and 150 in the opening table. A grouped 10-crash bar measured 159 pixels, longer than the table's 21-crash bar. Use a common rendered width for the maximum at each viewport and in print. Test actual lengths across the three layouts.
- RSS-02 (confirmed, blocking). In src/bike_safety_ca/site/city_report.py lines 2505–2507 and site/findings_deck.py lines 415–423 and 241–246, the deck turns aggregate counts into place links. With a step assigned to the first five of eight places, “5 of the 8 places” links to #place-5 and #place-8. Place 8 does not have that step. Link only explicit place identifiers and test that aggregate counts remain plain text.
- RSS-03 (confirmed, blocking). In src/bike_safety_ca/site/city_report.py lines 549–575, the count and the caution repeat the same figures. A two-crash intersection with one serious crash reads “2 bike crashes, 1 serious or fatal” followed by “Only 2 crashes: too few to be sure · One was serious”. Keep the caution and specific severity information while stating each count once. Preserve standalone labels where the counts are absent.
- Verification covered 47 passing focused tests, including the two-page print test on rerun, plus synthetic rendering and link checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `d3651c7452ce73956c9e70fbdca0774d66b2b839`
- RSS-01, fixed. `style.css` sets one width for the longest bar, `--bar` (190 px, 150 px on a
  phone, 1.2 in on paper), and the opening table, single entries and grouped rows all use
  it. The slides' two layouts share one width too (`findings_deck.py`). New test
  `test_a_crash_is_as_long_in_every_layout` measures the bars in Chrome with the desktop,
  phone and print rules: 10 and 21 crashes, in a table, an entry and a group.
- RSS-02, fixed. `_linked_numbers` links only a label that names places ("Places 2 and 13").
  "5 of the 8 places" stays plain text; tested.
- RSS-03, fixed. `_said` gives a place on too few crashes its count once: "Only 2 bike
  crashes: too few to be sure · One was serious", in the table and the entries. The slides'
  standalone tag, with no count beside it, is unchanged. Tested in both reports.
- Verification: `make lint` and `make typecheck` clean; `tests/test_actions.py`,
  `test_crash_scale.py`, `test_report_align.py`, `test_narrative.py` and `test_site.py`: 516
  passed. The three cities' reports, slides and briefings were drawn again and looked at:
  each briefing still prints on two pages, with the same parts cut as before.

## Verdict, report-same-scale-1, round 2

- Tree: d3651c7452ce73956c9e70fbdca0774d66b2b839
- RSS-01 resolved. The desktop, phone and print-rule Chrome tests passed for equal counts across table, single and grouped layouts.
- RSS-02 resolved. Aggregate counts stay plain and explicit place numbers still link.
- RSS-03 (confirmed, blocking) remains open on individual place slides. In src/bike_safety_ca/site/findings_deck.py lines 62 and 260–269, `_place` renders both `_pair` and `few_line`. Using the synthetic Ash Street / Birch Street fixture from test_a_few_crash_place_says_its_serious_crash_in_both_reports, place 4 reads “2 bike crashes, 1 serious or fatal recorded” and then “Only 2 crashes: too few to be sure. One was serious.” The report table and entries are fixed. On single-place slides with a comparison, combine the caution and counts once, retaining the comparison. Preserve the standalone list tag, the fallback when `_pair` is absent and the separate corridor cautions. Test the rendered place slide as well.
- Verification covered 36 passing focused tests and a direct render of the synthetic place slide.
- Verdict: changes required

## Handoff, round 3

- Tree: `e56adb0801db901f4f8ebd61aefe13f34e59dd44`
- RSS-03, fixed on the slides. `_pair` gives a place on too few crashes the reports' own
  words (`city_report._said`), so its slide reads "Only 2 bike crashes: too few to be sure ·
  One was serious · fewer than 1 (about 0.1) for a similar intersection". `_place` adds the
  `few_line` sentence only for a group or where there is no comparison. The list's
  standalone tag and the groups' cautions are unchanged. The test named in the finding now
  renders the place slide both with and without the comparison.
- Only `findings_deck.py` and `tests/test_actions.py` changed since round 2.
- Verification: `make lint` and `make typecheck` clean; `tests/test_actions.py`,
  `test_crash_scale.py`, `test_report_align.py`, `test_narrative.py` and `test_site.py` pass.
  A small city's report, briefing, residents' version and slides were read for repeated
  counts: none.

## Verdict, report-same-scale-1, round 3

- Tree: e56adb0801db901f4f8ebd61aefe13f34e59dd44
- RSS-03 resolved. The individual slide now states the crash count, caution and severity once alongside the comparison. Without a comparison it retains the standalone warning. The list tag and separate corridor cautions remain intact.
- RSS-01 and RSS-02 remain resolved. No open findings.
- Verification covered 45 passing focused tests, including the rendered slide with and without a comparison. The three Chrome layout checks passed in round 2 and were not rerun this round.
- Verdict: accepted

## Handoff, report-same-scale-merge, round 1

- Loop: `report-same-scale-merge`, one round of at most 3, expires 2026-12-22T19:58Z;
  implementer `bsc-bridge-design` (no Herdr pane: polls this file); reviewer `bsc-reviewer`;
  snapshot `/tmp/bsc-review/report-same-scale-merge-r1/`
- Tree: `9aaf350329b85037249e4427a443ad4993a91b28`
- Why: main gained #491 and #492 after the accepted round, and two conflicts were resolved
  by hand. #493 (accepted, `street_map_links`) goes into main first, so this tree holds it too.
- To review: only the merge. Nothing in the reports' own change was edited.
  - `src/bike_safety_ca/site/style.css`: both sides added a block at the end; both are kept,
    the reports' block first, then main's.
  - `tests/test_site.py`: main's line, `>= 3` stacked labels, in place of the reports' `== 5`.
  - Every other file merged with no conflict.
- `staged.diff` is this tree against main with #493 in it: what the pull request will change.
  Except for that test line it has the same changed lines as the accepted round.
- Verification: `make check` on the merge before #493 was added: 2378 passed, lint and types
  clean. Run again on this tree: 2379 passed.

## Verdict, report-same-scale-merge, round 1

- Tree: 9aaf350329b85037249e4427a443ad4993a91b28
- Findings: none in the merge. Both CSS blocks are intact. The report rules precede the city and home page rules. The retained test in tests/test_site.py checks every stacked label for its trailing colon and allows the additional labels. That file has no diff against the supplied base.
- The staged diff passed the reverse application check. All 37 focused tests passed, including the stacked labels, Chrome bar measurements for desktop, phone and print rules, and the slide regressions.
- Scope: I checked the merged tree and the supplied diff against main with #493. The previous snapshot was unavailable for a byte-by-byte comparison.
- Verdict: accepted

## Handoff, report-same-scale-shorter, round 1

- Loop: `report-same-scale-shorter`, round 1 of at most 3, expires 2026-12-22T20:12Z;
  implementer `bsc-bridge-design` (no Herdr pane: polls this file); reviewer `bsc-reviewer`;
  snapshot `/tmp/bsc-review/report-same-scale-shorter-r1/`; base commit `fdf8abd`
- Tree: `04bd5c68c09a0590558e696ae693e4a112b09105`
- To review: `staged.diff`, this tree against `fdf8abd` (everything before it is accepted).
- Intended behavior (the owner asked for both, 2026-12-22):
  - The full and residents' reports are shorter on a phone. An entry keeps in view its counts
    and caution, a busy school route, the plan's pages, dated changes and first step. The rest
    is a `details.how more` fold. The method, the other limits, the findings' rule, a risky
    intersection's plan line and each study's findings past two fold too. Nothing is
    dropped, and print opens every fold (`details.how` rules, already in `style.css`).
  - On a phone the full report's table hides the students and plan columns, which each
    entry has. The briefing's table keeps them.
  - The briefing's table is tighter: short first steps with a key, one plan reference, crashes
    beside their count. Its parts are kept in the order bandmap, risk, patterns, findings,
    placenotes (what the crashes share and the map number, under a count). A caution
    (`card_few`) and a change note are never cut.
- Verification: `make check` on this tree: 2381 passed, lint and types clean. A small city's
  full report at 390 px went from 22,384 to 14,986 px, with no sideways scroll. All ten
  cities' briefings print on two pages, each with its risky list, and with the crash
  patterns wherever the report has any.
- Settled: which parts fold, the order of the briefing's parts, the 114 px entry map on a
  phone, and that route findings give way first of the older parts.

## Verdict, report-same-scale-shorter, round 1

- Tree: 04bd5c68c09a0590558e696ae693e4a112b09105
- RSS-04 (confirmed, blocking). In src/bike_safety_ca/site/city_report.py lines 2698–2707, 3561 and 3797–3798, cutting placenotes removes the differing map numbers but leaves the promise that each differing number is given with its place. In the synthetic Town briefing, all four places had map notes before unfill(page, "placenotes") and none had them afterward, yet SITE_NUMBERS_DIFFER remained. Make that promise conditional on keeping the notes in the briefing, or direct readers to the full report when the notes are cut. Test both versions.
- RSS-05 (confirmed, blocking). In src/bike_safety_ca/site/city_report.py lines 2321–2330, the special case for FINDINGS_SHOWN + 1 defeats the two-finding limit. With the synthetic Town schools study's three barriers alone, `_finding_lists` rendered three visible rows and no fold. Keep two visible in the full and residents' reports and use a singular summary for one remaining finding. Preserve the briefing's unfolded list. Cover three findings alongside two and four.
- The staged diff passed the reverse application check. 31 focused tests passed. The two cases above were reproduced separately with synthetic fixtures. I did not run the browser or PDF tests this round.
- Verdict: changes required

## Handoff, report-same-scale-shorter, round 2

- Loop: `report-same-scale-shorter`, round 2 of at most 3, expires 2026-12-22T20:12Z;
  implementer `bsc-bridge-design` (no Herdr pane: polls this file); reviewer `bsc-reviewer`;
  snapshot `/tmp/bsc-review/report-same-scale-shorter-r2/`; base commit `fdf8abd`
- Tree: `c1d6bffe93bc6d4aa7aa09375f3fa50196a8ed48`
- To review: the two fixes, `since-r1.diff` in the snapshot. `staged.diff` is the whole change.
- RSS-04: a briefing cut without `placenotes` now says "the full report gives that number"
  (`SITE_NUMBERS_FULL`). With the notes kept, and on every other page, the sentence is as
  before. Both versions are tested in `tests/test_actions.py`.
- RSS-05: a study keeps two findings in view whenever it has more, with "1 more finding" for
  one. The briefing's list stays unfolded. Two, three and four are tested in
  `tests/test_plan_items.py`.
- Verification: `make lint` and `make typecheck` clean. Tests passed: `test_actions`,
  `test_plan_items`, `test_city_summary`, `test_crash_scale`, `test_narrative` (395).

## Verdict, report-same-scale-shorter, round 2

- Tree: c1d6bffe93bc6d4aa7aa09375f3fa50196a8ed48
- RSS-04 resolved. In the synthetic Town briefing, keeping the notes retained all four map references and the matching explanation. Cutting placenotes or using the plain briefing directed readers to the full report instead.
- RSS-05 resolved. The three-barrier study showed two rows and folded the third under “1 more finding about Town schools”. The two-, three- and four-finding tests also confirmed that briefing lists stay unfolded.
- Both supplied diffs passed reverse application checks. Eight focused tests passed. I reviewed the two fixes and did not rerun the browser or PDF tests. No open findings.
- Verdict: accepted
