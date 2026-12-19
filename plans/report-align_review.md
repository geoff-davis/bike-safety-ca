# Review: report-align

The private city reports (staff report, briefing, residents' report, findings deck)
say what the public site says. Stacked on PR #454 (`city-fold`, a3c73df), itself on PRs
452 and 451.

## Current state

- Status: complete (loop `report-align-4` accepted in round 1)
- Next action: commit and push to PR #455 (not to be merged or published until Geoff says)
- Base commit: `7277b42eb8c1b36917517a781643c27b57d1ff1e` (loop 3's accepted commit); snapshot: `/tmp/bsc-review/report-align-4-r1/`
- Open findings: none (loops 1 to 4 closed)
- Decisions needed from the user: none

## Loop

- Loop ID and round: `report-align-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-align`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T10:48:00Z`

## Handoff, round 1

- Tree: `3a0a79e23da656ad7e1998f1aa8d311553563337`
- Tier: Standard
- Intended behavior and acceptance criteria (items as the task numbered them):
  1. One reporting caution on every report. `build.with_caution` now wraps the briefing
     and the residents' report too (the staff report had it); the briefing no longer
     gets its own `notes` list. Where both reporting checks find something, the yearly
     check (`short_years`/`short_caution`) sets the years everywhere and the fall check
     (`city_drops`) keeps only its department and counts (`reporting.drop_details`),
     without its own "fell in", "picked up again" or "by late" words. Used by the city
     page (`build.reporting_notes`) and the `report` command (`reporting.notes`).
     Why the yearly check: it judges every year against the area's trend, it is the set
     of years the before/after tools exclude, and it already leads the caution; the
     fall check dates a step in one department's counts from its window's first year
     and to the year its counts rose again, which can still be short of the trend.
  2. "Changed, still watching": `facts` adds `changed_watching_below` (strong watched
     corners below the list's cut, counted, not named) and names watched corners on too
     few crashes that are not places to watch (with "Only N crashes: too few to be
     sure."), as the city page does; places to watch keep their own note (CS-04). The
     section is in the residents' report too, and shows with a count alone.
  3. Report headings use the site's list names: "Places to start: more crashes than
     similar intersections" (`ranking.UNUSUAL`), "Risky intersections: where the model
     expects the most bike crashes"; residents' "The places: more crashes than similar
     intersections"; findings deck slide uses `ranking.UNUSUAL`. Tour deck: "More than
     similar corners" in place of "More than expected" (#132).
  4. Site: "On school routes used by about N students a day (modeled, not counted)";
     the school-kept line says "modeled routes to school".
  5. Site: "records into <month>" where the last month is partial (`Glance.partial`
     from `records_partial`), in the city page's date line and the yearly chart's note.
  6. Road-owner tags ("On a state highway", "On a county expressway", from
     `build.road_owner`) on listed places (by corner for corridors), places to watch and
     risky corners, in the full report, briefing and residents' report.
  7. `shared_street` takes the street as a corner's name writes it ("8th Street"), else
     title case with ordinals kept lower case; never "8Th Street".
  8. Briefing: each place's chance line is a new optional part (`fill("chance")`), last
     in `FILL`, so it takes only room nothing else wants; where it is cut, one line says
     what being listed means (`instead`, unwrapped by `unfill`, dropped by `settle` while
     the part is kept), joined to the "N more places" line when there is one. Findings
     deck place slides carry the place's dated change note (`_change_notes`).
  9. A risky corner's estimate over the record's years also gives the site's per-10-year
     figure where it reads differently ("(about 4.8 per 10 years, as the site's risky
     list gives it)"); the briefing says once in its risky list's intro why the site's
     figures differ, to keep two pages. A count of places that groups intersections says
     how many intersections ("25 places (28 intersections)") in the headline tile and
     summary.
- Changed areas and affected producers and consumers: `checks/reporting.py`
  (`drop_details`, `notes`), `report/__main__.py` (warnings via `notes`),
  `report/ranking.py` (`school_words`), `actions/facts.py` (`shared_street`,
  `_road_owner`, watched few, `changed_watching_below`), `site/build.py` (caution
  wiring, `reporting_notes`, `Glance.partial`, date line, chart note, school-kept line,
  `print_briefing` calls `settle`), `site/city_report.py` (headings, tags, chance part,
  `instead`/`settle`, `_per_ten`/`_risk_estimate`, `_corners_in`, `_changed_watching`),
  `site/advocate_report.py`, `site/deck.py`, `site/findings_deck.py`; tests.
- Pattern inventory: report headings "Where the model expects the most bike crashes"
  (full report, briefing, step label) all changed; "Places to start" h2 (briefing) and
  the staff report's list (new h2); "More ... than expected" in deck.py (both: tour key
  and slide h2); `.title()` on street keys in facts.py (only `shared_street`).
- Verification:
  - `make check` | staged tree before the last docstring-only edit in reporting.py (a
    made-up example in place of a real-looking one) | pass, 2296 tests | slow deselected | bsc-implementer-3
  - `make lint` after that edit | pass
  - New tests: `tests/test_report_align.py` (17, made-up data); updated
    `tests/test_actions.py`, `test_city_summary.py`, `test_deck.py`, `test_school_kept.py`.
  - Before/after of the 10 report cities, built into a temporary folder outside the
    snapshot and deleted: each report has at most one caution block; the two-span
    wording is gone from the city pages and briefings of the two cities that had it; the
    ordinal bug is gone; every briefing still prints on two pages (measured with
    `print_briefing`). Counts only; no record text here.
  - Browser: a briefing (2 pages) and a city page printed and looked at: the road tags
    render as the boundary tags do; the date line reads "records into December 2026".
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | yearly years flagged + falls | test_one_span_of_years... | caught | detail has no when-words |
  | no yearly years | same test | caught | old caution + drop_notes |
  | stop (after 0, to_month) | test_a_stop_keeps_its_counts... | caught | |
  | to_date + city_month branch | none | not exercised | wording mirrors drop_notes |
  | three reports, one block | test_every_report_carries_the_one_caution | caught | |
  | below > 0 / rows empty | test_watched_corners_below_the_cut... | caught | |
  | weak watched, not a place to watch | test_a_watched_corner_on_too_few... (render) | caught | facts side not exercised on made-up data |
  | partial month | test_a_partial_last_month... | caught | |
  | road owner corner / corridor | test_road_owners_are_tagged... | caught | |
  | ordinal from name / from key | test_a_corridor_street_keeps... | caught | |
  | chance kept / cut / joined to "more" | test_the_briefing_gives_each_places_chance... | caught | |
  | per-10 differs / same / brief | test_the_risky_figure..., test_the_briefing_says_once... | caught | |
  | places != intersections | test_places_that_group... | caught | |

- Settled decisions (do not re-report):
  - The yearly check's years win (item 1, reason above); the department detail stays on
    the city page, not in the reports.
  - Chance is last in `FILL` (placed second, it pushed the places to watch or risky
    corners out of most briefings).
  - The decks name no risky corner in text (the city deck's risky slide is a map
    picture), so a risky corner's change note has no place there; the findings deck's
    place slides carry their own dated change note instead.
  - The strong stand-out order is out of scope (owner deciding).
- Known limitations and out of scope:
  - Briefing fit moved in some cities from the added tags, headings and the one chance
    line (each still two pages): the parts kept differ in a few cities (named in the PR).
  - A city with fall notes but no caution sentence would lose the notes in its briefing;
    none can arise, since both come from the same table.

## Verdict, report-align-1, round 1

- Tree: 3a0a79e23da656ad7e1998f1aa8d311553563337
- The staged diff passed the reverse check. All 440 focused tests passed, including the two-page print test on a separate rerun after Chrome exited with SIGTRAP in the sandbox. A synthetic watched two-crash corner outside the places to watch reached changed_watching with its warning.
- RA-01 (confirmed, blocking, criterion 5). In src/bike_safety_ca/site/build.py:903, years_chart treats every December as a complete year. With two annual rows and area_records.csv ending 2024-12 and dated December 15, records_partial returned true but the chart had neither 2024* nor “into December 2024”. Include a partial December when the chart ends at the records month. Keep a completed December unmarked and preserve the distinct chart_to date for a reporting stop.
- RA-02 (confirmed, blocking, criterion 9). In `src/bike_safety_ca/site/city_report.py:2354` and 2421 the singular branches skip `_corners_in`. Keeping just the first three ranked rows of `test_actions._city` gives one Main Street corridor. `_corners_in` returns “ (3 intersections)” but the headline says “1 place listed” and the summary says “at this place”, both missing the count. Include the count in both singular branches when one place groups multiple intersections. Retain the ordinary single-intersection wording.
- Verdict: changes required

## Handoff, round 2

- Tree: `0acd82016c59e6acedaa3cada09b7b6f9ed32571`
- Snapshot: `/tmp/bsc-review/report-align-r2/` (staged.diff is the whole change against the base, as in round 1)
- RA-01 fixed: `years_chart` (build.py) marks the last year as part of one when the
  records end in it before December, or in December where `records_partial` says the
  records hold only part of that month (`inside`: `to` is the page's `records_to` and
  the table was written in that month). Its line reads "2024 (January into December)"
  and the note "the records run into December 2024". A December that was over stays
  unmarked; a reporting stop's later `chart_to` month is not `records_to`, so it keeps
  "through" and its old marking. Test: `test_a_partial_december_is_part_of_a_year_on_the_chart`.
- RA-02 fixed: the singular headline tile ("place listed (3 intersections)") and the
  singular summary ("at this place (3 intersections)") carry `_corners_in`; a single
  intersection is unchanged (`_corners_in` gives "" when the counts match). Test:
  `test_one_place_of_several_intersections_says_how_many` (the made-up town cut to
  its three Main Street corners, one corridor).
- Verification: `make lint` pass; `make typecheck` pass; `pytest tests/test_report_align.py
  tests/test_site.py tests/test_actions.py` 354 passed (bsc-implementer-3). Full `make
  check` runs again before the commit.

## Verdict, report-align-1, round 2

- Tree: 0acd82016c59e6acedaa3cada09b7b6f9ed32571
- The staged diff passed the reverse check. All 442 focused tests passed across report_align, actions, city_summary, deck, school_kept, site and reporting, including the two-page Chrome print test run separately.
- RA-01 resolved. A partial December now marks the year in both chart layouts and says “into December”. A complete December stays unmarked, and a later March chart endpoint retains “through March”.
- RA-02 resolved. A single corridor with three intersections now gives that count in both the headline and summary. A single intersection retains its original wording.
- No blocking findings remain.
- Verdict: accepted

## Loop 2

- Loop ID and round: `report-align-2`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-align`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T11:31:00Z`

## Handoff, loop 2 round 1

- Tree: `6479de9e8e92c9d5c54be004737b95a1c836126b`
- Snapshot: `/tmp/bsc-review/report-align-2-r1/` (`staged.diff` is against `e026f93`, loop 1's accepted commit)
- Tier: Small
- Intended behavior and acceptance criteria (follow-up asked for on PR #455):
  - In the two-page briefing the places' chance lines give way to every other part: they
    never push out the crash patterns, the risky list, the card facts or any other part.
    `build.print_briefing` now tries "chance" after all other parts, whatever the order
    `filled` gives (it was last in `FILL` already).
  - Where they fit beside every part kept, they stay. Where they do not, the closing line
    that already points to the full report says it has them: "Each place's details, how
    sure each listing is, estimated routes and plans: <url>" (`instead("chance", ...)`).
    In round 1 of loop 1 this was a line of its own, which cost a line, and so in one city
    the risky list did not fit while the pointer stood, after which the chance lines fitted
    in its place: chance effectively displaced the risky list. In the existing closing
    line it takes no room.
  - The "too few to be sure" caution on the places to watch always stays: where their
    list (`fill("watch")`) is cut and the opening does not already say it (a written
    opening may not), one line says "The full report also lists N places to watch, with
    too few crashes to be sure." (`instead("watch", ...)`). The template opening already
    says it, so it is not said twice.
- Verification:
  - `make check` | this snapshot | pass, 2300 tests | slow deselected | bsc-implementer-3
  - Tests: `test_chance_lines_give_way_to_every_other_part` (print fit with a fake page
    count: room for all but the chance lines keeps every other part and says the pointer;
    room for all keeps the chance lines and no pointer), `test_the_too_few_caveat_stays_when_the_places_to_watch_are_cut`,
    updated `test_the_briefing_gives_each_places_chance_or_one_line` and one assertion in
    `test_actions.py::test_the_briefing_keeps_the_reports_essentials` (now read after
    `settle`, since the closing line holds the marked pointer).
  - Print fit of the 10 report cities' briefings, measured with `print_briefing` in a
    scratch folder: the parts kept with the chance lines equal the parts kept with no
    chance lines at all (a run with `_chance` returning ""), plus "chance" where it fits.
    Every briefing prints on two pages. Counts and part names only.
- Settled decisions (do not re-report): the pointer's place in the closing line; chance
  tried last; loop 1's decisions stand.
- Known limitations: the pointer is a clause in the closing line, not a sentence of its
  own, so that it never costs a line.

## Verdict, report-align-2, round 1

- Tree: 6479de9e8e92c9d5c54be004737b95a1c836126b
- The staged diff passed the reverse check. All 178 tests in test_report_align.py and test_actions.py passed, including the two-page Chrome print test run separately.
- Verified that print fitting tries chance last. Eight synthetic combinations of written or template openings and retained or cut watch and chance sections preserved the caution and showed the closing pointer only when chance lines were cut. I did not repeat the ten-city print comparison.
- No blocking findings.
- Verdict: accepted

## Loop 3

- Loop ID and round: `report-align-3`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-align`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T12:07:00Z`

## Handoff, loop 3 round 1

- Tree: `aec2e730aeb49844a74735880371c3f9f887bb2a`
- Snapshot: `/tmp/bsc-review/report-align-3-r1/` (`staged.diff` is against `39d4e9f`, loop 2's accepted commit)
- Purpose: no two-page briefing may lose a part it had before PR #455. The crash
  patterns, the risky list and the card facts stay wherever a city's briefing had them
  on main; the labels #455 added give way first, in this order: (1) chance lines,
  (2) "(N intersections)" counts in headings, (3) list names in headings, (4) road tags
  last. The reporting caution and the "too few to be sure" caveat are never cut.
- The change:
  - `city_report.LABELS = ("chance", "count", "names", "roads")`. Inside `briefing()`
    only (a `contextvars` flag, `_MARKING`), the shared helpers mark these labels with
    `_label(part, text, plain)` = `fill(part, text) + instead(part, plain)`: road tags
    (`_road_tag`, `_city_lines`) as "roads", `_corners_in` as "count", and the list and
    risk headings, the steps row and the risk per-10 sentence as "names", whose plain form
    is main's wording (`LIST_HEADING_BEFORE`, `RISK_HEADING_BEFORE`, `RISK_STEP_BEFORE`).
    Other pages are unmarked.
  - `filled(page)` gives the FILL parts, then the labels present. `FILL` now has "risk"
    before "findings" (risk is one of the three fixed parts; route findings came after it
    on main's pages and must not take its room).
  - `build.print_briefing`: if everything fits, keep all; otherwise keep parts greedily
    in `FILL` order with no labels, then add labels back in reverse give-way order (roads,
    names, count, chance) up to the first that does not fit: the order is strict, so a
    later label is never kept while an earlier-to-stay one is cut.
  - The screen copy of the briefing (`plain`) cuts the FILL parts as before but keeps its
    labels. `bare(page)` (settle and strip markers) is for tests.
  - The briefing's reporting caution is main's compact `<p class="reporting">` again (via
    the briefing's notes), not the larger band block of #452, which alone cost one city
    its card facts. Staff and advocate pages keep the band block.
  - The chance pointer goes in the "N more places" line where there is one (it wrapped
    the closing line in one city and cost the risky list); else in the closing line as
    before.
- Verification:
  - `make check` | this snapshot | pass, 2302 tests | slow deselected | bsc-implementer-3
  - Tests (made-up data): `test_the_newer_labels_never_take_a_parts_room`,
    `test_the_newer_labels_give_way_in_their_order` (with a strict-order case and the
    screen copy), the caution test now checks the briefing's notes, the chance test
    checks the pointer in the more-line; `test_actions.py` reads the briefing via `bare`.
  - Local check, not committed: the 10 report cities' briefings built on origin/main
    (545ab10) and on this snapshot in scratch folders, print fit measured with
    `print_briefing` (small maps off, so no picture parts on either side). Every branch
    briefing keeps every part its main briefing had, except one city's risky list, and
    all 10 print on two pages. Labels cut: chance in 8 of 10, count in 1 (most
    briefings have no count label), names in 3, roads in 1. Counts and part names only.
  - The one exception: that city's risky list does not fit even with every label cut,
    because of the risky list's "Changed: ..." notes added by the base PRs #452/#454; at
    #454's head (a3c73df) the same briefing already lacked the risky list. Not caused by
    #455; reported to the coordinator rather than cut here.
- Settled decisions (do not re-report): loops 1 and 2's decisions stand; the strict label
  order; labels never displace a part; risk before findings in `FILL`.
- Known limitations: greedy fitting; the 10-city check ran without the small maps.

## Verdict, report-align-3, round 1

- Tree: aec2e730aeb49844a74735880371c3f9f887bb2a
- The staged diff passed the reverse check. All 358 focused tests in test_report_align.py, test_actions.py and test_site.py passed, including the separate Chrome two-page print test.
- Verified that fitting tries the existing parts before restoring labels in strict priority order. Across all 256 combinations of the synthetic briefing’s eight marked options, the watch caution remained, the heading followed the names setting, and each version had either chance lines or the full-report pointer.
- I did not repeat the ten-city print comparison. The handoff identifies one risky list already absent at the base of PR #455. No new blocking regression found in this snapshot.
- Verdict: accepted

## Loop 4

- Loop ID and round: `report-align-4`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-align`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T12:23:00Z`

## Handoff, loop 4 round 1

- Tree: `0a5819a37e73733501c968c04b9e902ec0094f8e`
- Snapshot: `/tmp/bsc-review/report-align-4-r1/` (`staged.diff` is against `7277b42`, loop 3's accepted commit)
- Purpose: loop 3 left one briefing without the risky list it had on main, pushed out by
  the risky list's dated "Changed: ..." notes from the base PRs. Those notes now give way
  too, in the briefing only, so every briefing keeps every part it had on main.
- The change:
  - `LABELS = ("chance", "count", "names", "changes", "roads")`: the change notes go
    after the list names and before the road tags.
  - `_brief_risk` marks each change note with `_label("changes", ...)`. `_risk` (staff
    and advocate pages) and the change notes elsewhere are unmarked and always kept.
  - Where the briefing's risky list (its first `BRIEF_RISK`) has a change note, the
    closing line gets `fill("risk", instead("changes", " changes made at each place,"))`
    (`CHANGES_CUT`): shown only when the risky list is kept and its notes were cut; it
    goes with the risky list when that list is cut, and is absent where no note exists.
- Verification:
  - `make check` | this snapshot | pass, 2303 tests | slow deselected | bsc-implementer-3
  - Tests (made-up data): the two label tests now include "changes" (five labels, the
    order checked step by step); new `test_a_cut_change_note_stays_findable_and_only_where_one_was_cut`
    (note kept with room, cut with the pointer in the closing line, no pointer once the
    risky list is cut or when no note exists, `_risk` keeps the note unmarked).
  - Local check, not committed: the 10 report cities' briefings built on origin/main
    (545ab10) and on this snapshot into scratch folders, print fit with `print_briefing`
    (small maps off on both). All 10 keep every part their main briefing had, and all 10
    print on two pages. Labels given way: chance lines in 8 of 10; one city also cut its
    counts, list names and change notes, and shows both pointers. Labels sitting only in a
    risky list that was also absent on main are not counted as cut. Counts and part names
    only.
- Settled decisions (do not re-report): loops 1 to 3's decisions stand; the label order
  above; the pointer shown only where a note was cut.
- Known limitations: greedy fitting; the 10-city check ran without the small maps.

## Verdict, report-align-4, round 1

- Tree: 0a5819a37e73733501c968c04b9e902ec0094f8e
- The staged diff passed the reverse check. All 181 tests in test_report_align.py and test_actions.py passed, including the separate Chrome two-page print test.
- Verified the label order and the briefing-only scope. Across all 512 combinations of the synthetic briefing’s nine options, the closing pointer appeared exactly once when the risky list stayed and its note was cut. Removing that list removed both the pointer and note. The watch caution and chance fallback behaved as intended.
- I did not independently repeat the ten-city print comparison. No blocking findings.
- Verdict: accepted

## Handoff, report-align-merge, round 1 (merge recheck)

- Implementer: bsc-implementer-3 (pane wF:p9)
- Reviewer: bsc-reviewer
- Loop: report-align-merge, limits 3 rounds and 60 minutes, started 2026-12-19T14:36:16Z
- Accepted head: `4ff8ae237900201b74f2b6339ba7d946e0f5f7df`; new head: `faab65519ee2e822d35903af7ef6ea137860071c`
- Snapshot: `/tmp/bsc-review/report-align-merge-r1` (tree/, since_accepted.diff, pr_vs_main.diff)
- Tree: `cb6319b5d99f38a5b68f33434997d02a042d1598`
- Purpose: the lower pull request squash-merged into main. I merged its final
  GitHub head (`1364aa30ff921ab6ad840824372363a1442ac4da`) into this branch, then main; main's tree equals that
  head's tree, so the main merge kept the branch side. Please confirm
  `since_accepted.diff` holds only files main already had (no change to this
  pull request's own work), and that `pr_vs_main.diff` is this pull request's
  accepted change and nothing else.
- Checks: make check passed on the merged head (ruff, mypy, 2303 passed).

## Verdict, report-align-merge, round 1

- Tree: cb6319b5d99f38a5b68f33434997d02a042d1598
- Confirmed the merge preserved PR #455’s work. Both diffs reverse cleanly and the merged tree hash matches. The five files changed since the accepted head are already on main and absent from the PR diff. They comprise four planning and review records and site/published-corners.txt.
- The PR diff contains the report-align handoff and 14 source and test files. All 14 match the blob IDs recorded in their last accepted diffs. The handoff includes later review updates, so I checked the implementation files individually instead of relying on equality with the earlier whole-tree hash. No tests rerun for this merge-only review.
- Verdict: accepted
