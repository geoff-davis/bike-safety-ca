# Review: city-report-feedback

## Current state

- Status: loop 3 accepted in round 3 (loops 1-3 accepted)
- Next action: commit and push; no merge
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

## Loop 2

- Loop ID and round: `city-report-feedback-2`, round 3 of at most 3
- Base commit: `43f39da` (loop 1, committed); snapshot:
  `/tmp/bsc-review/city-report-feedback-2-r3/`
- Implementer: `bsc-implementer-4` (Claude), pane `wF:p9`; reviewer:
  `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): 2026-12-10 00:24

## Handoff, loop 2, round 1

- Tier: Standard
- Intended behavior: the owner asked for relevant context on a corner that has
  no dated change to count around. `config/streets/changes.yaml` items may now
  carry `notes` in place of `changes`: a list of `{text, source}`, each
  required. `street_changes` validates them; `redesigns` skips such items;
  the new `street_notes` attaches them to each entry whose corner has all the
  item's streets (as `redesigns` matches), each note once, as
  `entry["street_notes"]`; the report prints each as a sentence with a
  "Source" link on the corner's card. The one real note is for Homestead Road
  / Sweet Oak Street (painted lanes; VTA's planned signal and separated
  bikeways, funding not settled, Oct 2025 fact sheet).
- Changed areas: `actions/facts.py` (`street_changes`, `street_notes`,
  `redesigns`, `facts`), `site/city_report.py` (`_notes`, `_entry`),
  `config/streets/changes.yaml`, `docs/guide.md`, `tests/test_actions.py`.
- Verification: `make check` | staged tree | 1371 passed | bsc-implementer-4.

## Verdict, city-report-feedback-2, round 1

Changes required for city-report-feedback-2, round 1.

- **CRF-07 (confirmed)** — `src/bike_safety_ca/actions/facts.py:1016–1024,1097–1103`. A config item with both `changes` and `notes` bypasses note validation. I gave a valid dated item a note missing `source`. The loader accepted it and report generation raised `KeyError`. A notes-only item with whitespace-only text and source also passed and produced an empty paragraph with an unusable link. Enforce the stated one-of schema and validate the note list and its nonblank text and source at load time.
- **CRF-08 (confirmed)** — `src/bike_safety_ca/site/city_report.py:392–396`. The facts identify the matched corner, but the renderer drops its name. A note for Main Street / Oak Street appears as “The lanes here are painted” on the Main Street card, which contains Elm, Oak, and Pine. Name the applicable corner on corridor cards, as the existing facilities text does.
- **CRF-09 (confirmed)** — `src/bike_safety_ca/actions/facts.py:1100–1106`. De-duplication uses the sentence alone. I supplied two notes with identical wording and different sources for Main / Oak, plus a matching sentence for Main / Pine. Only the first source and corner survived. Keep distinct source and corner associations while suppressing exact repeats.
- **CRF-10 (confirmed)** — `src/bike_safety_ca/actions/facts.py:1123–1125`. Notes take up redesign indices even though they are skipped. Adding two notes for an unrelated corridor before an unchanged redesign changed its figure ID from `corner.3.redesign.6.1.period.1.crashes` to `corner.3.redesign.6.3.period.1.crashes`. Preserve the existing dated-item numbering when notes are added.

All 194 tests in `tests/test_actions.py`, `tests/test_site.py`, and `tests/test_report_ranking.py` passed from the snapshot. I reproduced the findings with made-up city and note data.

## Handoff, loop 2, round 2

- CRF-07: an item gives `changes` or `notes`, not both (refused); `notes` must
  be a non-empty list of mappings with non-blank `text` and `source`.
- CRF-08: on a corridor's card each note starts with its corner's name.
- CRF-09: notes are de-duplicated on (corner, text, source), stripped.
- CRF-10: redesign figure ids number the dated items only, so notes never
  renumber them.

Checks: `make lint`, `make typecheck`, `tests/test_actions.py` (68 passed);
tests `test_a_note_without_a_dated_change` (extended),
`test_a_note_needs_text_and_source` (more cases),
`test_an_item_gives_changes_or_notes_not_both`.

## Verdict, city-report-feedback-2, round 2

Changes required for city-report-feedback-2, round 2.

- **CRF-07 (confirmed, partly fixed)** — `src/bike_safety_ca/actions/facts.py:1019–1030,1108–1113`. Mixed entries and whitespace-only values are now rejected. The loader still coerces other YAML types to strings before checking them. A note with `text: [Painted, lanes]` and `source: 123` passes validation, then prints the Python list representation and links “Source” to the relative address `123`. Require nonblank string values for the note text and source before rendering.

CRF-08, CRF-09, and CRF-10 are closed. The synthetic corridor names Oak and Pine for their respective notes, keeps both different Oak sources, and renders the repeated Oak note once. Inserting the corridor notes before a dated item preserved every existing redesign figure ID. All 197 tests in `tests/test_actions.py`, `tests/test_site.py`, and `tests/test_report_ranking.py` passed from the snapshot.

## Handoff, loop 2, round 3

- CRF-07: a note's `text` and `source` must each be a non-blank string; a
  list or number is refused (new case in `test_a_note_needs_text_and_source`).

Checks: `make lint`, `make typecheck`, `tests/test_actions.py`.

## Verdict, city-report-feedback-2, round 3

Accepted for city-report-feedback-2, round 3.

CRF-07 is closed. The loader rejects the original list-valued note text and numeric source, including when each invalid value is paired with a valid string for the other key. I also verified that a valid note is trimmed and rendered once with its corridor member and source, while the dated redesign's figure ID stays the same.

CRF-08 through CRF-10 remain closed. All 198 tests in `tests/test_actions.py`, `tests/test_site.py`, and `tests/test_report_ranking.py` passed from the snapshot.

## Loop 3

- Loop ID and round: `city-report-feedback-3`, round 3 of at most 3
- Base commit: `16af245`; snapshot: `/tmp/bsc-review/city-report-feedback-3-r3/`
- Implementer: `bsc-implementer-4` (Claude), pane `wF:p9`; reviewer:
  `bsc-reviewer` (Codex), pane `wF:p2`
- Expires (UTC): 2026-12-10 00:38

## Handoff, loop 3, round 1

- Tier: Standard
- Intended behavior, from the owner's next round of feedback:
  1. After the list of crashes since a redesign, when there was more than one
     change and every listed crash came after the last, say so ("Both came
     after both changes"). A planned last change counts from its new optional
     `likely_done_by` (YYYY-MM, planned changes only, not before the month,
     validated) when given, else from its planned month (a crash in that month
     counts as after only without `likely_done_by`). Casita / Jardin's second
     change gets `likely_done_by: 2024-12` (the council accepted the 2024
     resurfacing as complete in December 2024; already the yaml's comment).
  2. A route-study crossing that says "no marked crosswalk" where OSM maps one
     (or a signal): the study's claim is removed from its reasons and never
     printed beside the map's; the remaining reasons are kept, and the line
     says the map shows the crosswalk, so those reasons are what still make it
     hard; with no other reason, it asks for a check on site. (Cause, checked
     by me: the study reads only the junction's centre node, so it misses
     crosswalks mapped metres away; OSM and 2022 imagery both show them.)
     Barriers' "already maps" wording is unchanged.
  3. The separate "Children's routes to school" section is removed: each card
     already says which schools' routes pass and the potential trips.
  4. "What the crashes share" moves directly after the listed corners and is
     titled "What the crashes at these corners share".
- Changed areas: `actions/facts.py` (`street_changes`, redesign record),
  `site/city_report.py` (`_after_all`, `_since`, `_place`, `body`, `_patterns`,
  `_kids` removed), `config/streets/changes.yaml`, `docs/guide.md`,
  `tests/test_actions.py`.
- Verification: `make check` | staged tree | 1378 passed | bsc-implementer-4.

## Verdict, city-report-feedback-3, round 1

Changes required for city-report-feedback-3, round 1.

- **CRF-11 (confirmed)** — `src/bike_safety_ca/site/city_report.py:182–195`. Give a planned change both `month: 2018-01` and `likely_done_by: 2018-01`, with an earlier confirmed change and a single crash in January 2018. The YAML validates and the report says the crash came after January 2018. Apply the strict cutoff whenever the completion month is explicit, including when the two dates agree.
- **CRF-12 (confirmed)** — `src/bike_safety_ca/site/city_report.py:318–332`. With a mapped crosswalk and the study text “crossing Main Street: no marked crosswalk on the map (+1)”, the remaining text is just the street prefix. The report says the other reasons still make it hard to cross and skips the requested on-site check. Adding “4 lanes” as a second reason yields “crossing Main Street:; 4 lanes.” Use the reasons after the location prefix to decide whether to ask for an on-site check, and preserve the prefix punctuation when reasons remain.
- **CRF-13 (confirmed)** — `src/bike_safety_ca/actions/facts.py:650` and `src/bike_safety_ca/site/city_report.py:319–323`. A route-study crossing reason “No marked crosswalk on the map (+1)” with an OSM-marked crosswalk skips the lookup and still prints the disputed claim. Match the study phrase case-insensitively in both steps.
- **CRF-14 (confirmed)** — `src/bike_safety_ca/site/city_report.py:186`. A corner with three later crashes prints “All 3 came after both changes” by counting rows in the renderer. This introduces a displayed count outside the facts file’s figure registry. Use “All of them” or render a figure the facts file supplies.

All 201 tests in `tests/test_actions.py`, `tests/test_site.py`, and `tests/test_report_ranking.py` passed from the snapshot. Synthetic cases reproduced the findings above.

## Handoff, loop 3, round 2

- CRF-11: with `likely_done_by` given, a crash counts as after only in a later
  month, even when it equals the planned month.
- CRF-12: the "crossing X: " prefix is split off first; whether reasons remain
  is judged on what follows it. No reason left: the prefix alone, then the
  check-on-site sentence; reasons left: the prefix as it was, then them.
- CRF-13: the study's phrase is matched case-insensitively in the facts and
  on the page.
- CRF-14: three or more read "All of them"; no count made on the page.

Checks: `make check` (1378 passed); new cases in
`test_a_crossing_already_mapped_is_said` and `test_redesign_periods`.

## Verdict, city-report-feedback-3, round 2

Changes required for city-report-feedback-3, round 2.

- **CRF-15 (confirmed)** — `src/bike_safety_ca/actions/facts.py:77,650–651`. An OSM footway crossing tagged `highway=footway`, `footway=crossing`, and `crossing=traffic_signals` can be mapped without a separate signal node. In a synthetic map, the nearby crossing way yielded `signal_crossings: true` but the priority crossing's lookup left `already: false`. The report still printed “no marked crosswalk on the map” and omitted the mapped signalized crossing. Include `signal_crossings` in the route-study priority crossing check so the report can say the map shows crossings at the signal. The barrier check can keep its current behavior.

CRF-11 through CRF-14 are closed. Synthetic checks confirmed the strict cutoff for an explicit completion month, the inclusive cutoff for a planned month alone, the phrasing for three later crashes, and the crossing behavior with a location prefix, capitalized reasons, a marked crosswalk, and a standalone signal node. All 201 tests in `tests/test_actions.py`, `tests/test_site.py`, and `tests/test_report_ranking.py` passed from the snapshot.

## Handoff, loop 3, round 3

- CRF-15: a route study's priority crossing is also answered by
  `signal_crossings` (a crossing mapped at a signal without a signal node);
  the page then says the map shows crossings at the signal. Barriers keep
  `ALREADY` unchanged. New case in `test_a_crossing_already_mapped_is_said`.

Checks: `make lint`, `make typecheck`, `tests/test_actions.py`.

## Verdict, city-report-feedback-3, round 3

Accepted for city-report-feedback-3, round 3.

CRF-15 is closed. A synthetic OSM footway crossing tagged `crossing=traffic_signals` with no separate signal node now yields “maps crossings at the signal.” The report drops the disputed claim, retains a lane-count reason when present, and asks for an on-site check when no other reason remains. The separate barrier screen still uses its existing criteria for a marked crosswalk. CRF-11 through CRF-14 remain closed.

All 218 tests in `tests/test_actions.py`, `tests/test_facilities.py`, `tests/test_site.py`, and `tests/test_report_ranking.py` passed from the snapshot.
