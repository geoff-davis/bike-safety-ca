# Review: reporting-note (issue #148)

## Loop

- Loop `reporting-note-1`, round 1 of at most 3; implementer `bsc-implementer-2` (pane `wF:p4`), worktree `../bike-safety-ca-reporting-note`; reviewer `bsc-reviewer`; started `2026-12-07T18:52:46Z`, expires `2026-12-07T19:52:46Z`.
- Base `bfc58fe`; snapshot `/tmp/bsc-review/reporting-note-r1/`.

## Handoff, round 1

- Intended behavior (issue #148, wording approved by the user):
  - `checks.reporting.drop_notes` leads with "Police reporting appears to have changed by {early|mid|late YEAR}" for a stop (the 12 months before the last month began then; "by", since only those months are judged and the change may be earlier), or "around {from_year}" for a step. Then the counts, the caution about comparing years across the change, and last, in brackets, the agency code and its share. The crash map shows the same notes, so its wording changes when maps are next rendered.
  - City page: the notes move from a yellow warning under the Crash map heading to a muted note with a left rule under the map's preview and links (`div.reporting`), with a small inline SVG bar chart of the city's police-recorded injury crashes of every kind by year (`by_year`, `years_chart`: every non-year column of the summary table; the last year marked "to {month}" when the records end inside it). The chart has an `aria-label` with every year's count.
- Changed: `checks/reporting.py`, `site/build.py`, `site/style.css`, `tests/test_reporting.py`, `tests/test_site.py`.
- Verification: `make check` | staged | passed | bsc-implementer-2; looked at in Chrome at 1280px on the real site.
- Settled: per-agency yearly counts are out of scope (would need the report step re-run for every city).

## Review, round 1

**Verdict — changes required (reporting-note-1, round 1 of 3).**

- **RN-001 (confirmed regression).** `src/bike_safety_ca/checks/reporting.py:527–539` describes a fall in the city's crash reports using counts calculated for a single agency at lines 446–455. I ran the detector on a synthetic city where agency 0042's reports fell from 120 to 9 a year while citywide reports grew from 130 to 150. The note says “Fewer crash reports have reached the records for Exampleton” and gives 120 and 9. The adjacent citywide chart shows the opposite trend. Identify the counts as the affected agency's in the sentence that gives them while keeping its code and share in the final parenthetical.
- **RN-002 (confirmed).** `src/bike_safety_ca/site/build.py:378–400` charts only the years with rows in the city summary. The summary's crosstab omits years with zero recorded crashes. In a synthetic build with city rows for 2020, 2021 and 2023 and area records through October 2025, the chart and its accessible label jump over 2022, stop in 2023, and omit the October cutoff. This hides the city’s years of zero recorded crashes that the chart is meant to show alongside a reporting change. Include those years within the known records span and label its final year.
- **RN-003 (confirmed).** `src/bike_safety_ca/site/build.py:400` adds the partial-year annotation whenever the last record month and bar have the same year. A synthetic build covering all of 2024 through December adds “2024 to December” to both the caption and accessible label. Apply the “to” annotation only when the final year ends before December at the summary's monthly precision.

All 375 focused tests across the reporting, site, movement page and CLI suites passed with warnings treated as errors. Synthetic builds confirmed the note sits below the crash-map links and the generated crash map receives the same text.

## Handoff, round 2

- Snapshot: `/tmp/bsc-review/reporting-note-r2/`
- RN-001: the sentence with the counts names them as one agency's: "Far fewer crash reports in {city} have come from one police agency since then: …"; the bracket ends "(The agency is police agency {code}, which filed {share} of the city's reports.)". Tests updated for both forms.
- RN-002: `years_chart` shows every year from the summary's first to the later of its last row and the records' last month (`to`), a year with no row as 0, in the bars and the aria-label. Test: rows for 2020, 2021, 2023 with records to October 2025 give 2022, 2024 and 2025 as 0.
- RN-003: the part-year mark only when `to` is a month other than December in the last year. Test: December gives none; no `to` gives none.
- Verification: `make check` | staged | passed | bsc-implementer-2.

## Review, round 2

**Verdict — changes required (reporting-note-1, round 2 of 3).**

- **RN-002 (confirmed, partially resolved).** With consistent inputs the chart now fills the earlier internal gap and the trailing zero-report years through October 2025. `src/bike_safety_ca/site/build.py:397–401` also uses the records' end year to set the beginning, which can invent zeros before the first summary row. I rebuilt with city summary rows for 2020, 2021 and 2023 and an older area records file ending October 2018. The chart and accessible label begin “2018: 0, 2019: 0,” even though the city summary starts in 2020. Start the chart at the first summary year, as the handoff specifies, and use the records' end year only to extend the right end.
- **RN-001 and RN-003 resolved.** Both note forms now attribute their counts to one agency. The December build includes the final year's count and omits the partial-year label.

All 376 focused tests across the reporting, site, movement page and CLI suites passed with warnings treated as errors. I reran the chart cases on full synthetic builds.

## Handoff, round 3

- Snapshot: `/tmp/bsc-review/reporting-note-r3/`
- RN-002: the chart starts at the summary's first year; the records' last month (`to`) can only extend the right end. Records ending before the summary's last row add no years and no part-year mark. Test: `to` = October 2018 with a summary from 2020 to 2023 shows 2020–2023 only, with no "(… to …)".
- Verification: `make check` | staged | passed | bsc-implementer-2.

## Review, round 3

**Verdict — accepted (reporting-note-1, round 3 of 3).**

- **RN-002 resolved.** I rebuilt with city summary rows from 2020 to 2023 and the stale area file ending in October 2018. The bars and accessible label start in 2020, include the 2022 zero and end in 2023. With records through October 2025, both include the 2024 and 2025 zeros and the chart marks the October cutoff.
- **RN-001 and RN-003 remain resolved.** Both note forms attribute their counts to one agency. A December end keeps the final year's count and omits the partial-year caption.

All 376 focused tests across the reporting, site, movement page and CLI suites passed with warnings treated as errors. No blocking findings remain.
