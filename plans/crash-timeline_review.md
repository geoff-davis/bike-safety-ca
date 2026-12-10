# Review: crash-timeline

## Current state

- Status: ready for reviewer
- Next action: bsc-reviewer reviews loop crash-timeline-2, round 1
- Base commit: `715e249`; snapshot: `/tmp/bsc-review/crash-timeline-2-r1/`
- Open findings: CT-06 fixed in loop crash-timeline-2, for the reviewer to confirm; CT-01 to CT-05 closed
- Decisions needed from the user: none

## Loop

- Loop ID and round: `crash-timeline-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-crash-timeline`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-09T22:07Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (#242, design in
  `plans/crash-timeline-242.md`, sections 1 and 2):
  - The pop-up of a ranked corner (risk view, `riskPop` with `k`) and of every
    stand-out corner (`unPop`) shows a timeline of the bike crashes at that
    corner on the map: one dot per crash at its month, coloured by worst
    injury, dots of the same or nearby months stacked (worst lowest), over
    the city's whole record period (January of `first_year` to the last
    crash's month), with year ticks and labels at both ends and round years.
  - Behind the dots, city-wide spans are shaded and named in a key:
    COVID-19 (March 2020 to December 2021), a low year, police reporting
    fell, an agency stopped filing, reports still coming in (the months only
    CCRS has). It makes no claim about a trend.
  - `movement.timeline(crashes, drops, first_year)` makes those marks:
    - `covid`: the fixed `COVID` months, clipped to the records.
    - `drop` / `stop`: each `city_drops` row, from `from_year` (a step) or
      eleven months before `to_month` (a recent stop, as `drop_notes` places
      it) to the end of the records.
    - `low`: full years (a year is full if the records go past it or reach
      its December) outside 2020–21 and before any drop, with injury crashes
      of every kind under `LOW_SHARE` (0.6) of the median of those years
      (needs at least `LOW_YEARS`, 3); consecutive years joined.
    - `ccrs`: from the month after the last TIMS crash to the end, when that
      is before the end.
    - None when no crash has a date. The page then draws no timeline.
  - `build` computes it from the crashes in the city (`in_city`, not
    `at_edge`), the same rows as the city's records-end month; `report`
    passes the `city_drops` table it already makes. `report/crashes.py`
    reads `source` when the merged table has it (optional, like `LIGHTING`).
- Changed areas and affected producers and consumers:
  - `report/movement.py`: `COVID`, `LOW_SHARE`, `LOW_YEARS`, `timeline`;
    `page(marks=)` fills `/*TIMELINE*/`; `build(drops=)`.
  - `report/__main__.py`: passes `drops`.
  - `report/crashes.py`: `source` in `OPTIONAL_DETAIL`.
  - `report/movement_map.html`: `const TIMELINE`, `function timeline(rs,T,
    fill,stroke)`, its CSS (`.tl`, `.tl-key`), and the two pop-up hooks.
  - `docs/demo/crash_movement_map.html` rebuilt from the demo (made-up
    data). Its data is unchanged (checked: DATA, SITES, STREETS, LABELS,
    REPORTING, UNUSUAL, RANKED, CIRCLES identical); the rest of its diff is
    template changes merged since it was last rebuilt (#239's print rules)
    plus this one. The demo has no ranking, so it shows no timeline.
  - Site: no change. The city pages read `UNUSUAL` from the map; `TIMELINE`
    is a new constant they do not read.
- Pattern inventory: corner pop-ups are `riskPop` (risk view), `unPop`
  (stand-out view) and `sitePopup` (recorded-crashes view). The timeline goes
  in the first two, as decided (stand-out and high-risk corners); a model
  corner that is not ranked (circle only) gets none; `sitePopup` is
  unchanged.
- Verification:

  | Command | Revision | Result | Run by |
  | --- | --- | --- | --- |
  | `make check` | staged tree | 1302 passed, coverage 93.91% | implementer |
  | `pytest tests/test_crash_timeline.py` | staged tree | 14 passed | implementer |
  | marks for all 22 site cities from real tables (local only) | staged tree | COVID everywhere; CCRS-only from 2026-07; Palo Alto low 2022 then drop 2023; Los Altos low 2024, drop late 2025; Cupertino, Santa Clara, Santa Rosa lasting drops; San Mateo low 2015–16 (its records barely start before 2017) | implementer |

- Browser (headless Chrome on maps rendered from real records, kept local):
  - Desktop 1280 px, Los Altos stand-out corner and San Francisco rank 1:
    timeline, shading and key as intended; 43 crashes stack to six rows.
  - Phone 390 px: the pop-up fits; the key's items do not break inside an
    item. The "Key" button can sit over the start of the pop-up's last line
    when the corner is opened by script without the map panning; main's
    pop-up has the zoom control over it in the same set-up, so that is the
    page's existing overlap, not this change's.
  - Print preview (stand-out view): unchanged, no pop-up on paper.
  - Shared crash link (`?crash=`): opens the crash pop-up as before.
- Condition inventory:

  | Condition | Test or probe | Result | Note |
  | --- | --- | --- | --- |
  | axis from first year to last crash; COVID shaded | `test_the_axis_runs...` | caught | |
  | COVID clipped / absent outside records | `test_covid_is_clipped...` | caught | |
  | low years under LOW_SHARE, joined | `test_low_years_are_marked...` | caught | 2017 at 0.7 not marked |
  | COVID years not low, not in usual | `test_covid_years_are_not_low...` | caught | |
  | unfinished last year not judged | `test_an_unfinished_last_year...` | caught | |
  | step, stop and recent fall spans | `test_a_department_s_fall...` | caught | |
  | years after a fall not low | `test_years_after_a_fall...` | caught | |
  | CCRS-only months; no `source` column | `test_the_months_only_ccrs_has...` | caught | |
  | no dated crash | `test_no_crash_to_date...` | caught | |
  | page carries marks / null | `test_the_page_carries_the_marks` | caught | |
  | dots by month, stacking, severity order, aria-label | `test_each_crash_is_a_dot...` (node) | caught | |
  | bands and key only for kinds present; year labels | `test_the_city_wide_marks...` (node) | caught | |
  | no marks, no crashes, crashes outside the records or unparsable | `test_nothing_is_drawn...` (node) | caught | |
  | only ranked and stand-out pop-ups | `test_only_ranked_and_stand_out...` | caught | |

- Settled decisions (do not re-report):
  - Reporting falls are shaded city-wide on every corner's timeline, not only
    at corners where that department filed (the design note's idea): the
    crash rows on the page carry no department, and the city's warning
    already says the fall is city-wide.
  - The CCRS mark is the months only CCRS has, not a switch date: CCRS
    records appear in every year from 2016 (exploration in the design note).
  - Low years are judged on injury crashes of every kind, not bike crashes,
    so a small city's chance dips are not marked.
  - No claim, no trend test (change detection is on hold, Geoff's word).
  - Fixed 260 px drawing; pop-ups are at least that wide on a 390 px phone.
- Known limitations and out of scope: no timeline in the recorded-crashes
  view's corner pop-up, nor on the city pages; street-change marks (section
  3) and the rate test (section 4) are on hold.

## Verdict, round 1

Changes required for crash-timeline-1, round 1.

- **CT-01 (confirmed)** — `src/bike_safety_ca/report/movement_map.html:670–678`. Nearby months stack in date order before severity is considered. With a complaint-of-pain crash in February 2022 and a fatal crash in March, the fatal dot is above the other dot. The same-month sort puts severity code 0, no injury recorded, below a fatal crash. Use the map's severity order for the dots that stack, including code 0.
- **CT-02 (confirmed)** — `src/bike_safety_ca/report/movement.py:957–966` and `src/bike_safety_ca/report/movement_map.html:663,669–670`. The pop-up takes every crash drawn at the corner, and the axis ends at the last in-city, non-edge crash. If the last in-city crash was in April and the map also draws a June edge crash at the same ranked corner, the chart silently omits the June crash. The corner's existing crash link still includes it. Keep the city-wide bands based on city coverage and make the timeline show every dated crash drawn at that corner, including when the axis needs to reach a later month.
- **CT-03 (confirmed)** — `src/bike_safety_ca/report/movement.py:765–773`. A fitted reporting change can start after the city's records end because `city_drops` uses the broader reporting table's date range. In a synthetic area with no Town crashes after October 2023 and records elsewhere through August 2025, the real `city_drops` function gave a stop judged from September 2024. The timeline emitted `["2024-09", "2023-10", "stop"]` and drew its rectangle outside the SVG view box, with an active key entry. Drop reporting spans with no overlap with the city axis.
- **CT-04 (confirmed)** — `src/bike_safety_ca/report/movement_map.html:669,673,681`. A reporting fall and an agency stop have identical swatches. A fall beginning in 2022 and a stop beginning in October 2025 both end at the axis end, and the later start is visually invisible. Overlapping bands of different colors can also cover an earlier fill completely. Use distinguishable marks and keep each overlapping interval readable.
- **CT-05 (confirmed)** — `src/bike_safety_ca/report/movement.py:790–794`. One undated TIMS crash and one dated CCRS crash raise `ValueError` while formatting the last TIMS month. The TIMS selection has a row, but its maximum is NaT. Require a dated TIMS observation before deriving the CCRS-only span.

All 440 tests in `tests/test_crash_timeline.py`, `tests/test_movement_page.py`, `tests/test_movement_diagram.py`, `tests/test_report.py`, and `tests/test_reporting.py` passed from the snapshot. The findings above were reproduced with made-up crashes and the staged timeline renderer.

## Handoff, round 2

Each round 1 finding is fixed:

- **CT-01**: dots are placed worst injury first, in the map's order: fatal (1),
  severe (2), visible (3), pain (4), then no injury (0), then none stated.
  Each dot goes in the lowest row where it overlaps no dot already placed.
  Before, nearby months were placed in date order and only the last dot of a
  row was checked. Test:
  `test_dots_that_stack_put_the_worst_injury_lowest_across_months_too`
  (February pain under a March fatal; no injury and fatal in one month).
- **CT-02**: the axis runs to the later of the city's last month and the
  corner's last dated crash, so a later crash beyond the city line is drawn
  and labelled. The bands still come from the city's records. Test:
  `test_a_crash_after_the_city_s_records_end_is_still_drawn`.
- **CT-03**: `timeline` drops a span that starts after the records end, so a
  `city_drops` stop placed from the wider reporting table is not drawn off
  the axis or listed in the key. Test:
  `test_a_fall_placed_after_the_city_s_records_end_is_left_off`.
- **CT-04**: the spans are no longer shading behind the dots. Each span is a
  bar under the year labels, on its own row, in its own colour (COVID grey,
  low year amber, reporting fell orange, agency stopped dark red, still
  coming in blue), with a `<title>`. Overlapping spans (a 2022 fall and a
  late-2025 stop) stay readable. Test:
  `test_overlapping_spans_each_have_their_own_bar_and_colour`.
- **CT-05**: undated TIMS rows are dropped before finding TIMS's last month.
  Test: `test_an_undated_tims_row_does_not_end_tims`.

Another change: the dots are now drawn in the rows' order rather than month
order. `test_each_crash_is_a_dot...` now reads the dots by severity; its
expectations (same month at the same place, worse injury lowest, later month
to the right, the aria-label) are unchanged.

- Verification (staged tree): `make lint` and `make typecheck` pass;
  `pytest tests/test_crash_timeline.py tests/test_movement_page.py
  tests/test_report.py tests/test_reporting.py` gives 387 passed (19 in the
  timeline file).
- Browser: the Los Altos stand-out corner was re-rendered from the staged
  tree and looked at in headless Chrome at 390 px. The four bars (COVID,
  2024 low, the late-2025 fall, CCRS-only months) each sit on their own row
  and can be told apart. The demo map was rebuilt again; its data is
  unchanged.

## Verdict, round 2

Changes required for crash-timeline-1, round 2.

- **CT-01 (confirmed, partly fixed)** — `src/bike_safety_ca/report/movement_map.html:673–675`. The original two-dot cases now stack in severity order. A chain of three nearby crashes can still invert a pair. On the 2015–2026 axis, I drew a fatal crash in January 2022, a serious crash in May, and a pain-only crash in September. January and May are close enough to stack, as are May and September. The fatal crash occupies the bottom row and puts the serious crash above it. The pain-only crash then takes the bottom row because it clears January, leaving it below the adjacent serious crash. When placing a dot, keep it above each horizontally conflicting dot with greater severity, even when an earlier row has room.

CT-02, CT-03, CT-04, and CT-05 are closed. I verified the late edge crash still draws, a stop beyond the city axis is excluded, concurrent stops and drops appear as distinct bars, and an undated TIMS crash leaves the timeline intact. All 445 tests in `tests/test_crash_timeline.py`, `tests/test_movement_page.py`, `tests/test_movement_diagram.py`, `tests/test_report.py`, and `tests/test_reporting.py` passed from the snapshot.

## Handoff, round 3

- **CT-01 (again)**: the stacking rule changes. Dots are still placed worst
  first, but each now goes one row above the highest dot it overlaps among
  those already placed, rather than in the lowest free row. Every dot placed
  before it is as bad or worse, so a milder crash is above every worse crash
  it overlaps. That holds even where the worse crash clears a dot further
  along. In the reviewer's case (fatal in January, serious in May, pain in
  September), September now sits above May. Test:
  `test_a_milder_crash_never_sits_under_a_worse_one_it_overlaps`, with that
  case.
- Verification (staged tree): `make lint` and `make typecheck` pass;
  `pytest tests/test_crash_timeline.py tests/test_movement_page.py
  tests/test_report.py tests/test_reporting.py` gives 388 passed (20 in the
  timeline file). The demo map was rebuilt; its data is unchanged.

## Verdict, round 3

Changes required for crash-timeline-1, round 3. This is the final round of the loop.

- **CT-06 (confirmed, regression)** — `src/bike_safety_ca/report/movement_map.html:674–677`. The new elevation rule applies to equal severities too. On the 2015–2026 axis, 43 equal-severity crashes one quarter apart each overlap their immediate neighbor horizontally and clear the next-nearest one. The staged algorithm puts each crash one row above its neighbor, yielding 43 rows and a 398.5 px chart where two rows suffice. In the synthetic 390 px Chrome map, the pop-up's scroll height increased from 235 px with two rows to 584 px with this rule. Keep the lower bound from strictly worse nearby crashes, and let equal-severity dots reuse a free row above that bound.

CT-01 is closed. The January fatal, May serious, and September pain-only sequence now stacks in the intended severity order. CT-02 through CT-05 remain closed. All 446 tests in `tests/test_crash_timeline.py`, `tests/test_movement_page.py`, `tests/test_movement_diagram.py`, `tests/test_report.py`, and `tests/test_reporting.py` passed from the snapshot.

## Loop crash-timeline-2 (started on Geoff's word after loop 1 ended with CT-06 open)

- Loop ID and round: `crash-timeline-2`, round 1 of at most 3
- Implementer: `bsc-implementer` (Claude), pane `wF:p1`, worktree `../bike-safety-ca-crash-timeline`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): `2026-12-09T22:48Z`

## Handoff, loop 2 round 1

- **CT-06**: stacking keeps the CT-01 lower bound and drops the climb. Dots
  are placed worst first. Each dot's lowest allowed row is one above the
  highest strictly worse dot it overlaps. From there it takes the lowest row
  where it overlaps no dot already placed. Equal-severity dots share rows
  again, and a milder dot still sits above every worse dot it overlaps
  (every dot placed earlier is as bad or worse). Tests:
  `test_crashes_of_one_severity_share_rows_rather_than_climbing` (43
  crashes a quarter apart give 2 rows), plus the earlier CT-01 tests
  (`test_a_milder_crash_never_sits_under_a_worse_one_it_overlaps`,
  `test_dots_that_stack_put_the_worst_injury_lowest_across_months_too`,
  `test_each_crash_is_a_dot...`), which still pass.
- Verification (staged tree): `make lint` and `make typecheck` pass;
  `pytest tests/test_crash_timeline.py tests/test_movement_page.py
  tests/test_report.py tests/test_reporting.py` gives 389 passed (21 in the
  timeline file). The demo map was rebuilt; its data is unchanged.

## Verdict, crash-timeline-2, round 1

Accepted for crash-timeline-2, round 1.

CT-06 is closed. The synthetic 43-crash quarterly case renders all 43 equal-severity dots in two rows. The 390 px Chrome pop-up has a 50 px chart and 235 px scroll height, down from 398.5 px and 584 px in the previous staged round. The January fatal, May serious, and September pain-only sequence still stacks in the intended order. CT-01 through CT-05 remain closed.

I verified the synthetic shared crash link opens its crash pop-up, the pop-up is absent in Chrome print output, and the generated demo uses the same timeline renderer as the template. Ruff lint and formatting, the notebook check, and mypy passed. The default non-slow pytest suite returned 1,308 passed and one skipped, with 93.89% coverage. I ran the quality checks from the snapshot without the worktree's tested-tree record. The notebook check timed out under the command sandbox and passed on retry outside it.
