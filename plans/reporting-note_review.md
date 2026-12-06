# Review handoff: reporting-note (#131 U2, warnings of reporting drops)

- Implementer: bsc-implementer (pane wF:p1). Reply to that name only.
- Base commit: `c76c069` (branch `page-text`, PR #135, accepted in
  page-text-1 and not yet merged). This branch, `reporting-note`, is
  stacked on it. The staged diff is only this change.
- Loop: reporting-note-1. At most 3 rounds; expires (UTC) `2026-12-06T20:36:01Z`.

## Round 1

Snapshot: `/tmp/bsc-review/reporting-note-r1/`.

What it is meant to do (U2 of #131): when a police department the city
relies on has a lasting fall in its reports, say so on the city page and
on the crash map, so recent years do not look safer than they were.
Geoff chose (2026-12-06):

- lasting falls only, not one-year dips;
- by a department filing a fifth or more of the city's crashes;
- name the department, the year and the counts before and after.

- `checks.reporting.city_drops(crashes, city, share=0.2)`:
  - takes `load`'s area table;
  - keeps agencies with at least `share` of the injury crashes naming the
    city;
  - runs `level_steps` on their crashes and keeps "All injury crashes"
    steps of kind "fewer reports".
  - `own` is true when most of the agency's reports name the city, and
    `place` is the city most of them name.
- `checks.reporting.drop_notes(drops, city)` gives the warning text:
  - "the <city> police" when `own` is true, otherwise "a police agency that
    files many of <city>'s reports (most of them for <place>)";
  - "Most crashes since then are missing" when the level at least halved,
    otherwise "Many".
- `report` computes the falls once, when the merged table exists. It
  writes `summary/<city>_reporting.csv` in the summary step and passes the
  notes to the map.
- Map: `page(warnings=…)` fills `/*REPORTING*/`, a `.rwarn` line under
  the year filter, escaped.
- Site: `site.reporting_notes(city)` reads the table. The city page puts
  each warning as `<p class="warn">` in the crash map section, after the
  count. A `.warn` style is added to style.css.

Tests:

- made-up agencies for `city_drops`: the city's own fall, another city's
  fall, a small agency, a steady one, the share cut-off, and an unknown
  city;
- the note wording, own and other, "most" and "many";
- the map fill and its escaping;
- the city page placement, and no warning from an empty table;
- the report command writing the table, empty for the made-up town.

Checks:

- `make check` passed (1058).
- Real-data run, kept out of this handoff: one city's report wrote one
  fall and the map showed the warning under the year filter, full width,
  in Chrome.

## Review, round 1 of 3

Loop `reporting-note-1`. **Round 1 verdict — Changes required.**

- **RN-001 (confirmed).** `src/bike_safety_ca/checks/reporting.py:419–422` drops the years needed to detect a complete stop. In a synthetic Town, agency 1001 filed 100 injury crashes per year in 2017–2020 and zero in 2021–2024. A second agency filed four per year throughout. The first agency qualifies by share, and `level_steps` on the whole table finds its 2021 drop from 100 to zero. `city_drops` returns no rows because the agency filter cuts the time series off at 2020. Determine the finished-year span from the area data before selecting agencies so the later zero years count.
- **RN-002 (confirmed).** `src/bike_safety_ca/checks/reporting.py:442–448` treats a drop in agency-wide counts as proof of missing local crashes. A synthetic agency files 30 Town reports a year throughout, and its reports in Other fall from 90 to zero. Both Town pages say “Most crashes since then are missing” even though Town's reported count stays at 30. The same wording also appears if a real drop in crashes produces the observed counts. Say what fell and where the totals apply, and frame the implication for local comparisons as a possibility. The existing reporting guide makes that distinction.
- **RN-003 (confirmed).** `src/bike_safety_ca/checks/reporting.py:425–440` substitutes a crash location for the agency identity. A synthetic agency that files 40% of its reports in Town, 35% in Elsewhere and 25% in Far is called “the Town police”. The most frequent crash location cannot establish which department filed the report. The alternate wording also omits the agency code, so two agencies with the same leading place are indistinguishable. Use a verified department label when available and keep the agency identifiable by code when its name is unknown.
- **RN-004 (confirmed).** `src/bike_safety_ca/report/__main__.py:125–129` and `src/bike_safety_ca/checks/reporting.py:131–141,419` calculate the one-fifth cutoff after dropping city records without an agency. A synthetic merged table with 100 such records per year gives the dropping agency 11.3% of Town's injury crashes, but 58.3% among records with known agencies, so it displays a warning outside the chosen cutoff. Keep all eligible city injury crashes in the denominator and select candidates from the known agencies.

All 155 targeted tests in `tests/test_reporting.py`, `tests/test_commands.py`, `tests/test_report_ranking.py` and `tests/test_site.py` passed. The findings above were reproduced with separate synthetic cases.

## Round 2

Snapshot: `/tmp/bsc-review/reporting-note-r2/`. Base is now `c63a0d3`
(main, with #135 merged as one commit). The staged diff is only this change.

- **RN-001.** `city_drops` takes the finished years from the whole area
  table before choosing departments, and fills missing years with zero. A
  stop to nothing is found. Test: 100 a year in 2017–2020, then none, beside
  a steady agency.
- **RN-002.** Only the department's reports naming the city are counted,
  so a fall elsewhere is not the city's. Test: steady at 30 in the town,
  falling elsewhere, gives no warning. The text now says what fell, the
  department's injury crash reports in the city, and frames the
  consequence as a caution: "Unless crashes fell as much, recent years
  undercount them here: compare them with earlier years with care."
- **RN-003.** The department is named by its agency code and its share of
  the city's reports: "police agency 4312, which files 63% of them". There
  is no verified code-to-name table, so no name is claimed. `own` and
  `place` are gone, and `share` is added.
- **RN-004.** `load(..., unknown=True)`, used by `report`, keeps reports
  with no agency. They count in the city's total for the one-fifth share,
  and no department is named for them. Test: 100 unknown-agency reports a
  year put the falling department under a fifth, so there is no warning.
- `make check`: passed (1059).

## Review, round 2 of 3

Loop `reporting-note-1`. **Round 2 verdict — Changes required.**

- **RN-002 (confirmed, partially resolved).** `src/bike_safety_ca/checks/reporting.py:449–454` now counts reports in the named city and gives the undercount claim a condition. A drop confined to another city no longer triggers a warning. The opening “Police reporting changed” still states a cause the count cannot establish. A synthetic series in which actual crashes fell from 100 to 40 a year and every crash continued to be recorded produces that assertion on both pages. Lead with the observed drop in reports and say that a change in reporting could make later counts look lower.
- **RN-005 (confirmed).** `src/bike_safety_ca/checks/reporting.py:429–435,450–451` presents the share across the entire record as a current filing share. When agency 0042 stopped completely in 2021, the resulting warning said it “files 93% of them” even though it filed zero of the Town reports in 2021–2024. Say the share is across the records as a whole, or omit it from the warning.
- **RN-006 (confirmed regression).** `src/bike_safety_ca/report/__main__.py:124–129` now calls `reporting.load`, which requires `COLLISION_SEVERITY` (`checks/reporting.py:59–71,136`). This column is optional for older merged tables (`crashes/groups.py:27–28`), and the city drop rule uses yearly injury counts without severity. I removed only severity from the synthetic Town's merged Parquet. The base report command wrote the map and summaries, while the staged command raised `ArrowInvalid` before writing either. Read only the fields required by the city drop rule, and preserve map and summary generation for existing tables.

**RN-001, RN-003 and RN-004 are resolved.** The synthetic tests reproduced a 100-to-zero stop, verified that the warning gives the agency code (including leading zeros after a CSV round trip), and showed that unknown-agency reports count toward the threshold denominator. A single-year dip still produces no warning. All 156 targeted tests in `tests/test_reporting.py`, `tests/test_commands.py`, `tests/test_report_ranking.py` and `tests/test_site.py` passed.

## Round 3

Snapshot: `/tmp/bsc-review/reporting-note-r3/`.

- **RN-002.** The warning now leads with the observation, "Fewer police
  reports.", and gives both readings: "That may be fewer crashes, or a
  change in police reporting that makes later years look safer than they
  were: compare them with earlier years with care."
- **RN-005.** The share reads "(which filed 63% of the city's reports over
  all the years recorded)", not a present-tense filing share.
- **RN-006.** `load(..., columns=)` is new, and `report` passes
  `reporting.DROP_FIELDS`: year, collision_date, reporting_agency, CITY,
  possible_duplicate_of and injury_crash. Severity is not read. Test: a
  merged table without COLLISION_SEVERITY loads for the city check.
- `make check`: passed (1060).

## Review, round 3 of 3

Loop `reporting-note-1`. **Round 3 verdict — Accepted.**

- **RN-002 — Resolved.** The city page and crash map state the observed fall in injury crash reports and acknowledge that fewer crashes or a change in reporting could explain it.
- **RN-005 — Resolved.** The warning says the identified agency filed its share over all recorded years. A synthetic agency whose reports stopped in 2021 appears with its historical share and a fall from 100 to zero.
- **RN-006 — Resolved.** The report command generated the map, summaries and a populated reporting CSV from a synthetic merged Parquet table without `COLLISION_SEVERITY`. The site build then published the same warning on the city page and its crash map, preserving the leading zeros in the agency code.

RN-001, RN-003 and RN-004 remain resolved. All 157 targeted tests in `tests/test_reporting.py`, `tests/test_commands.py`, `tests/test_report_ranking.py` and `tests/test_site.py` passed. No new findings.
