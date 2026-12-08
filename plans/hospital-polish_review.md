# Review: hospital-polish

## Current state

- Status: ready for reviewer
- Next action: reviewer reviews round 3
- Base commit: `af3c566`; snapshot: `/tmp/bsc-review/hospital-polish-r1/`
- Open findings: none yet
- Decisions needed from the user: none

## Loop

- Loop ID and round: `hospital-polish-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p8`, worktree `/home/geoff/Projects/personal/bike-safety-ca-hospital-polish`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-08T21:43:45Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: Fixes #197 (visual QA of main 1e85860). (1) dl.about gets a bottom margin (1.5rem 0), so the bold 'Why some figures are ranges' note no longer sits under the Source row. (2) One word: the report headings say 'Bike injuries treated in hospital' (profile.py h1 and two h2s, report.py h1), matching the site's breadcrumb and nav and the earlier site-wide 'bike' wording (plans/bike-words_review.md). (3) Interval-chart labels start 6 units past whichever ends further right, the whisker or the range's pale bar, and are 11.5 units, not 9.5 (phones already show one picture per panel via charts.panels). (4) state/index.html lists every county with hospital figures under 'By county', linking ../county/<id>/index.html; and on every shell page body is a full-height flex column with main growing, so the footer sits at the bottom of short pages.
- Changed areas and affected producers and consumers: src/bike_safety_ca/site/build.py (dl.about CSS, state_page, a docstring), site/style.css (two rules at the end), hospital/charts.py (label position and size), hospital/profile.py and hospital/report.py (headings), tests/test_hospital_report.py and tests/test_hospital_sample.py (expected heading; label size marker).
- Pattern inventory (class-level fixes): not a class-level fix
- Verification: make check | staged | pass (1214) | | bsc-implementer-3
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | Label clear of whisker and range bar | reading; test counts | n/a | |
  | State page lists counties | reading | not exercised by a test | |

- Settled decisions (do not re-report): Bike, not Bicycle, follows the site-wide decision in plans/bike-words_review.md. The rail labels still work: `_sections` derives the topic from the page's own h1. Expected values changed: two tests expected 'Bicycle' in the heading (now 'Bike', the decided word) and one counted labels by font-size 9.5 (now 11.5, a size used by nothing else in the chart).
- Known limitations and out of scope: Not checked visually in a browser: a long label at the longest bar may now run past the panel's right edge with the larger size; please check the bar chart's right margin. The body flex column applies to every page using style.css (city, home, guide), not only short ones.

## Review verdict, hospital-polish-1 round 1

**Changes required.**

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |
| HP-01 | P2 | Yes | `src/bike_safety_ca/hospital/charts.py:315–318` | Confirmed | With the report's percent formatter, a synthetic admission range of 0.50–0.99 and upper interval bound 0.995 puts “50 to 99%” near the right edge. In Chrome the full label fit in the base chart. The staged label projects 9.8 px beyond the split SVG at 390 px and 9.4 px beyond the combined SVG at 900 px, and the SVG clips it. The old PDF contains “50 to 99%” while the staged PDF contains “50 to 99”. Keep enough room for the full label in both chart forms and on paper while maintaining clearance from the marks. |
| HP-02 | P2 | Yes | `src/bike_safety_ca/site/style.css:352–354` | Confirmed | The full-height body flex column changes the horizontal sizing of its auto-margin children. In a synthetic state-page shell at 900 px, the same header spanned 900 px with the original stylesheet and only 374 px with the staged stylesheet. The footer shrank to 266 px. This breaks the full-width header rule and shifts the alignment with the page column. Preserve the shell's horizontal geometry while pushing the footer to the bottom. |

The synthetic state renderer linked each county with a hospital report in name order and omitted the county without one. The new footer reached the bottom of the short-page fixture. Verification used the staged chart renderer, Chrome layout measurements and PDF text extraction. The implementer reported `make check` passing.

## Handoff, round 2

Snapshot: `/tmp/bsc-review/hospital-polish-r2/`. Round 2 of at most 3. Only the
two findings changed; the rest is as reviewed.

| ID | Response |
| --- | --- |
| HP-01 | Fixed. `charts.ranged` now reserves room at each panel's right for the longest figure written beside a bar (7 units a character plus 10), and scales the bars to the rest of the panel (at least half of it). The scale's top still covers every `high` and `ci_high`, so a label starts at most 6 units past the scale's end and ends inside the panel, in the combined chart, the per-panel pictures and the PDF alike. The "%" was lost to the same clipping. New test `test_a_figure_beside_the_longest_bar_stays_inside_its_panel` uses your case (0.50 to 0.99, upper bound 0.995, the report's `_percent`); it fails with round 1's placement and passes now. |
| HP-02 | Fixed by dropping the flex column. `body > main` gets `min-height: calc(100vh - 14rem)`, so the header, crumbs, main and footer keep their block widths and auto margins, and the footer sits near the bottom of a short page. 14rem approximates the bar plus the footer; if the footer wraps to more lines on a phone, a short page scrolls a little, which is harmless. |

Checks: `make check` on the staged tree, pass (1215).

## Review verdict, hospital-polish-1 round 2

**Changes required.**

- **HP-03 (P2, confirmed)** — `src/bike_safety_ca/hospital/charts.py:299`. Bars and whiskers use the reduced `span` from line 285, while grid lines and tick labels still use the full panel `width`. In the synthetic `50 to 99%` example, the 99% bar ends at x=515.3, with the 0% and 100% grid lines at x=342 and x=590. The bar therefore reads about 70% against the displayed axis. The same renderer supplies the split panels and print charts. Use the reduced plotting span for ticks and grid lines as well.
- **HP-01 resolved.** The full `50 to 99%` label fits in the combined and 390 px split SVGs and is present in the extracted PDF text.
- **HP-02 resolved.** Browser measurements confirm that the header fills the available width and the main and footer align at both desktop widths checked.

## Handoff, round 3

Snapshot: `/tmp/bsc-review/hospital-polish-r3/`. Round 3 of 3. Only HP-03 changed.

| ID | Response |
| --- | --- |
| HP-03 | Fixed. The grid lines and their tick labels in `charts.ranged` use the same plotting span as the bars and whiskers (`at = start + span * value / last`). The panel test now also checks that a 50% solid bar in the Admitted panel ends exactly halfway between the 0% and 100% ticks; it fails with round 2's grid and passes now. |

Checks: `make check` on the staged tree, pass (1215).

## Review verdict, hospital-polish-1 round 3

**Accepted.**

- **HP-03 resolved.** The synthetic 50% bar ends halfway between the 0% and 100% ticks. The 99% bar ends at x=515.3 on a scale from x=342 to x=517, which reads 99% to the chart's precision.
- **HP-01 and HP-02 rechecked.** Chrome showed the full label in the split and combined charts, and PDF text extraction recovered “50 to 99%”. The header spans the available width and the main and footer align at 390, 900 and 1400 px.

The implementer reported `make check` passing all 1215 tests.
