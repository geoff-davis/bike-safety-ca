# Review: city-report-feedback

## Current state

- Status: complete (round 3 accepted)
- Next action: commit and open the pull request; no merge
- Base commit: `b6c031a` (branch `city-report-design`, PR #250); snapshot:
  `/tmp/bsc-review/city-report-feedback-r3/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `city-report-feedback-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-4`
  (Claude), pane `wF:p9`, worktree
  `/home/geoff/Projects/personal/bike-safety-ca-report-feedback`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane
  `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): 2026-12-09 23:21

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria: the owner's feedback on the city
  report PDFs.
  1. The title band names its source ("Source: bikesafetyca.org", linked) in
     place of a link to the city's page.
  2. A route study's own tags for places (C1, S1) are no longer printed: the
     place's words are linked to the route map instead; a place with a tag but
     no words is linked as "on the route map"; with no link, no tag text either.
  3. A new section after the listed corners, "Where the model expects the most
     bike crashes": the model's five riskiest intersections in the city
     (`ranking.top`, the crash map's risky view, city-line corners included as
     there), each with its expected figure per 10 years and recorded count, a
     note when it is on the city line, and whether it is listed above (as place
     N) or is a stand-out corner. Two or three sentences say what the model
     does and how this list differs from the stand-out corners, and link to the
     site's methods page (`https://bikesafetyca.org/methods/...`, site root).
     Facts gain `modelled_risk` (numbers `risk.N.bike_crashes`,
     `risk.N.expected`); the report needs the ranking (`candidates` refuses without it), so there is no no-ranking case (round 2, CRF-05).
  4. Each redesign record gains `since`: each crash from the first change on
     (within the records' months), by month, with its severity and kind only,
     and the report lists them one per line ("Recorded since Aug 2023:"), or
     says none was recorded.
  5. A corner's year line reads "First in 2017, latest in 2026, of records from
     2015 to November 2026": the corner's own first/latest crash against the
     ranking's years, ending at `records_through` when that falls in the last
     ranking year, else at the last year.
  6. Each shared pattern reads "N of the T bike crashes at the listed corners
     (X%), at K of the corners", T being `patterns.total_crashes` (the
     share's own denominator).
  7. `config/streets/changes.yaml`: a comment recording why Homestead Road /
     Sweet Oak Street has no entry (no dated change inside the records). No
     new entry.
- Changed areas: `actions/facts.py` (`modelled_risk`, `_since`, `RISK_TOP`),
  `site/city_report.py` (`_span`, `_since`, `_risk`, `_figures`,
  `_place`, `_redesign`, `_patterns`, `body`), `site/style.css` (report
  rules), `docs/guide.md`, `tests/test_actions.py`.
- Verification: `make check` | staged tree | 1366 passed | bsc-implementer-4.
  Pilot builds printed: Los Altos now 4 pages (the new section), Mountain View
  3; looked at the pages. Not the crash map page, so no phone/print/share-link
  check is required.
- Settled decisions: the risky list keeps the ranking's own city-line rule;
  tests whose expected strings changed did so because the wording changed
  (tags removed, pattern line reworded), not their behaviour.

## Rounds

## Verdict, round 1

Changes required for city-report-feedback-1, round 1.

- **CRF-01 (confirmed)** — `src/bike_safety_ca/site/city_report.py:452–459`. The risky list uses the stand-out map link. In the synthetic report, I made the top-ranked intersection fall below the stand-out threshold. Its risk-list link opened `?view=unusual`, where that corner has no ranked marker or list entry. Open the risky view for these links so readers can find the listed ranking at their destination.
- **CRF-02 (confirmed)** — `src/bike_safety_ca/actions/facts.py:1039–1048` and `src/bike_safety_ca/site/city_report.py:155–162`. The since list conflates unavailable coverage with zero crashes and ignores the start of known coverage. With records through November 2024 and a first change in January 2025, the same card said “no records” and “No bike crash recorded there since Jan 2025.” With coverage starting in January 2018, the since list still included a June 2017 crash. Apply both coverage bounds and distinguish an uncovered period from a covered period with no recorded crash.
- **CRF-03 (confirmed)** — `src/bike_safety_ca/site/city_report.py:473–478`. The risk section computes and prints the number of stand-out corners on the page, bypassing the report's facts registry. The synthetic report prints “4 of them” without a corresponding figure. Register and render the count from the facts or leave the overlap to the row labels.
- **CRF-04 (confirmed)** — `src/bike_safety_ca/site/city_report.py:460–462`. The risk row labels the estimate per 10 years but leaves the recorded count's period implicit. A synthetic 2015–2019 ranking renders “about 3.0 bike crashes expected per 10 years; 6 bike crashes recorded” with no dates in the section. The second figure covers five years. State the ranking's years for the observed counts, so the two quantities can be read correctly.
- **CRF-05 (confirmed)** — `src/bike_safety_ca/actions/facts.py:539–544,1137–1140`. The missing-ranking fallback is unreachable in the normal report build. With a valid synthetic crash map and the ranking file removed, `modelled_risk()` returns an empty list, but `facts()` raises before it reaches that helper, aborting the report build. Verify the stated no-ranking behavior through the report entry point.
- **CRF-06 (confirmed)** — `src/bike_safety_ca/site/city_report.py:285–290`. A tagged priority with whitespace-only `where` has no descriptive words, but its working route-map link is labelled “(   )”. Trim the description before selecting the “on the route map” fallback.

All 189 tests in `tests/test_actions.py`, `tests/test_report_ranking.py`, and `tests/test_site.py` passed from the snapshot. I reproduced the findings with made-up city and route-study exports.

## Handoff, round 2

Each round 1 finding was confirmed by a test and fixed:

- CRF-01: the risky list's links open the map's risky view
  (`crash-map.html?view=risk`, `RISK_MAP`; `crash_link` takes the page).
- CRF-02: `_since` keeps to both ends of the records' months. It returns
  `None` when the records end before the first change (the page then says
  nothing about crashes since), and otherwise `{"from", "crashes"}`, `from`
  being the later of the first change and the records' first month; the page
  says "Recorded since <from>" or "No bike crash recorded there since <from>".
- CRF-03: the overlap count is a figure, `risk.standout`, registered in the
  facts and read from them.
- CRF-04: each risky row says its recorded count's years ("recorded in
  2015–2026").
- CRF-05: the unreachable no-ranking guard is removed, with its test; the
  handoff's claim is corrected above.
- CRF-06: a place's words are stripped before choosing between them and
  "on the route map".

Checks: `make lint`, `make typecheck`, `tests/test_actions.py` (61 passed),
new test `test_crashes_since_a_change_only_in_covered_months`, extended
`test_modelled_risk_beside_the_standouts` and
`test_the_report_page_is_written_from_the_facts_alone`.

## Verdict, round 2

Changes required for city-report-feedback-1, round 2.

- **CRF-02 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/facts.py:1051–1057` and `src/bike_safety_ca/site/city_report.py:159–164`. With known months, the since list now applies both bounds and omits the line for a change after coverage. Remove the optional records-summary CSV from the same synthetic 2015–2024 ranking and keep a first change in January 2025. The facts still contain no crashes from 2025 onward, and the report says “No bike crash recorded there since Jan 2025” alongside “months covered unknown.” Even without an exact records-end month, the ranking's last year tells us its counts cannot cover any of that period. Suppress the empty since claim unless the facts establish coverage for the period it describes. Positive observations can still be listed when the exact coverage is unknown.

CRF-01, CRF-03, CRF-04, and CRF-06 are closed. CRF-05 is resolved by documenting the report's existing ranking prerequisite and removing the unreachable fallback. All 190 tests in `tests/test_actions.py`, `tests/test_report_ranking.py`, and `tests/test_site.py` passed from the snapshot.

## Handoff, round 3

- CRF-02 (unknown coverage): `_since` now records `known` (the records'
  months are known). Without them, crashes after the change are still listed,
  but an empty list says nothing: no "No bike crash recorded there since" line.
  Tested in `test_crashes_since_a_change_only_in_covered_months`.

Checks: `make lint`, `make typecheck`, `tests/test_actions.py` (61 passed).

## Verdict, round 3

Accepted for city-report-feedback-1, round 3.

CRF-02 is closed. With the records-summary CSV removed from the synthetic 2015–2024 ranking, the report omits the empty since line for a January 2025 redesign. With the same missing metadata it still lists observed crashes after an earlier redesign. Restoring known coverage preserves the no-crashes statement for a covered period with no recorded crashes.

CRF-01 and CRF-03 through CRF-06 remain resolved. All 190 tests in `tests/test_actions.py`, `tests/test_report_ranking.py`, and `tests/test_site.py` passed from the snapshot.
