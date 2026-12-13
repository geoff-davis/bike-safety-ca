# Review: reporting-chart

Issue #309: label the all-road-user reporting chart before the bars and flag partial years.

## Current state

- Status: complete
- Next action: none; accepted in round 2
- Base commit: `56c1161160c191247e2a1491c17526512b0f338b`; snapshot: `/tmp/bsc-review/reporting-chart-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `reporting-chart-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-5` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-reporting-chart`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-13T01:02:31Z`

## Handoff, round 1

- Tree: `7f3b4e2a1da30e06bf4f2cd139aeb3eb865e3d3d`
- Tier: Small
- Intended behavior and acceptance criteria:
  - The city page's police-reporting block (shown only when `reporting_notes` finds a fall) now reads, in visual and source order: a "Why this chart is here" line (the reporting change; fewer counted crashes can mean fewer reports, not safer streets), then the chart with its scope as a `<figcaption>` *above* the bars ("Police-reported injury crashes involving all road users in <city>, by year"), then the agency detail notes (`drop_notes`, unchanged text) under the chart.
  - A year the records end inside (records end month is not December and its year is the chart's last) is marked: the SVG year label and the phone list's year read `2026*`, a note under the bars says `*2026 is part of a year: the records run through <Month Year>.`, and the aria-label gives `2026 (January to <Month>): n`. No month known, or December: no star, no note (as before).
  - Nothing implies a fall in reports is a fall in crashes.
- Changed areas: `site/build.py` `years_chart` and the `reporting_note` block of `city_page`; `site/style.css` reporting block now stacks (no flex row), figcaption is a bold title above, `p.part` note; tests in `tests/test_site.py`. The briefing (`city_report.briefing`) receives `reporting_notes` and is unchanged.
- Pattern inventory: `years_chart` has one caller (`city_page`); `figcaption` text was previously asserted only in `tests/test_site.py`, all updated.
- Verification: `make check` | staged tree above | 1852 passed | slow tests deselected | bsc-implementer-5. Also built the site from real outputs into a temporary folder and screenshotted the block for Los Altos (records through November 2026) and Alameda (records through March 2026) at 1000 px and 390 px: title above the bars, `2026*` on the last bar or line, the note under it, agency detail last. (Real data not shared; snapshot holds code only.)
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | records end mid-year in last chart year | test_the_yearly_chart_shows_years_with_no_crash_and_marks_only_a_part_year | caught | star, note, aria |
  | records end in December | same test | caught | no star or note |
  | no month known | same test | caught | no star |
  | records end before first chart year | same test | caught | no claim |
  | order why → title → bars → detail | test_a_city_page_warns_of_a_lasting_fall_in_police_reports | caught | index order |

- Settled decisions (do not re-report): the why line is generic, the per-agency facts stay in the `drop_notes` text under the chart; only the last year can be part of one.
- Known limitations and out of scope: for a city whose own records end before the area's (records end is the later of the two tables, as `records_to` has always taken it), the drop note can name a different month from the chart's note; that comes from `checks/reporting.py`'s `to_month` and is left for a separate issue.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, reporting-chart-1, round 1

- RC-01 (confirmed, blocking) at `src/bike_safety_ca/site/build.py:614` and `:1389`. The city page adds “Why this chart is here” whenever a reporting warning exists, even when `years_chart` returns an empty string. A synthetic site build with a reporting-change table and no annual crash table succeeded and showed the new introduction and agency note with no chart in between. Show the chart-specific introduction only when a chart is available, and keep the agency notes visible when it is absent.

The reverse staged-diff check and all 125 site tests passed. A synthetic build with a June cutoff also verified the order of the introduction, chart, partial-year note, and agency detail, as well as the star and accessible date range.

- Verdict: changes required

## Handoff, round 2

- Tree: `4517a0f5d68240b4300fc638c13fae84dd72e833`; snapshot `/tmp/bsc-review/reporting-chart-r2/`
- RC-01 fixed: the city page computes the chart first; with no chart (no yearly table) the line drops "Why this chart is here" and reads "Police reporting in <city> appears to have changed. Fewer recorded crashes can mean fewer reports, not safer streets.", followed by the agency notes as before. With a chart, unchanged from round 1.
- Test: `test_a_city_page_warns_of_a_lasting_fall_in_police_reports` now also removes the yearly table, rebuilds, and checks no figure, no "Why this chart", and the plain line followed by the detail note.
- Verification: `make lint`, `make typecheck`, `pytest tests/test_site.py` (125 passed) | bsc-implementer-5.

## Verdict, reporting-chart-1, round 2

- RC-01 resolved. With the annual table absent or containing only one year, a synthetic site build retained the reporting warning and agency details and omitted the chart-specific introduction. The June cutoff case kept the chart title, star, accessible date range, and partial-year note in the requested order. A city without a reporting warning showed no reporting block.

The reverse staged-diff check and all 125 site tests passed.

- Verdict: accepted
