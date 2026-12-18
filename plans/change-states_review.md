# Review: change-states

## Current state

- Status: complete (loop change-states-main accepted in round 1)
- Base commit: `13321ac` (origin/rough-change-test); snapshot: `/tmp/bsc-review/change-states-2-r1/`
- Open findings: none blocking; CS-09 (a test gap, nonblocking) and the CS-01 display rounding left as noted
- Decisions needed from the user: none

## Loop

- Loop ID and round: `change-states-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`,
  worktree `/home/geoff/Projects/personal/bike-safety-ca-change-states`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T20:44Z`

## Handoff, round 1

- Tree: `0537b8d974e81237c1d29c96a04da73e0943c9c2`
- Tier: Standard
- Intended behavior (issue 414 rule, settled by Geoff 2026-12-17, with his three judgement rules):
  - Change lists may mark a confirmed change `note_only: paint_only | ends_here`
    (past_changes.NOTE_ONLY; anything else is refused). The four city lists are tagged:
    paint by the label patterns used for the priority-corner table, Cupertino's 2024-12
    buffers as paint, and ends_here where the project's "(X to Y)" end street is one of the
    item's streets.
  - checks.rough_change gives each changed corner `state`/`reason` (standing): only
    note_only changes → noted; first counted change under 24 months old → watching
    (too_soon); fewer than 12 observed months since → noted (unmeasured); else watching
    (fewer) if crashes a year since < before, otherwise noted (no_lower). `--by-share`
    judges by share of the agency's bike crashes instead (Palo Alto, Los Altos). Rates
    (per_year) use the same kept months as the rough test, no months dropped, the
    change's month counted as since. Rows gain `at` [lat, lon] of the intersection.
  - Report (actions.facts, site.city_report): a watching corner leaves the ranked list
    (places renumber) and is listed under "Changed, still watching" if it would have been
    listed; a noted corner keeps its place with a dated note. Too-soon rows give no
    rates, just "check again from <month + 24>".
  - Crash map (report.changed, movement_map.html): watching corners leave UNUSUAL (renumbered),
    drawn as a dashed grey ring (#5b6670) with no number on a new "changed" layer, on by
    default in the crashes and stand-out views; noted ones get a green tick (#2e7d4f) by their
    ring and the note in the pop-up and "· changed YYYY" in the list.
  - Site: build.unusual drops watching corners (city page list); corner pages keep a page for
    them without a number and show the note.
- Browser check (made-up page, offline): desktop, 390 px, print to PDF and a shared link
  opening a corner's pop-up. Ticks and the dashed ring draw; the pop-up carries the note;
  the printed key lists the layer and the tick line.
- Checks: make check passed (2122 tests).
- Made-up data only in tests; aggregates only here (Berkeley run: 34 changed corners,
  10 too soon, 7 fewer, 10 no lower, 7 ends here).
- Not in this round: the findings deck reads facts entries, so it follows the report;
  the per-city `--by-share` choice is a command-line flag, not yet in the city configs.

## Verdict, change-states-1, round 1

- CS-01 (confirmed, blocking) — `checks/rough_change.py:109–141`. Standing compares rounded display values. With one crash in 60 months before and one in 61 months since, both rates print as 0.20 and study returns noted/no_lower despite the drop. The same happens for shares of 1/1,000 and 1/1,001. Compare the underlying integer counts and denominators by cross multiplication. Round only for display.
- CS-02 (confirmed, blocking) — `checks/rough_change.py:299–316,333–336`. Under --by-share the numerator includes every agency at the corner while the denominator counts just the chosen agency. In months 0–95 with one background A crash each month, change at 48, corner A crashes at 1,2,3,48 and B at 49,50,51, study compares 3/51 with 4/49 and keeps the corner. A's own share fell from 3/51 to 1/49. Match the numerator to the agency for the share calculation while retaining the all-agency rate.
- CS-03 (confirmed, blocking) — `actions/facts.py:2045–2064`, `site/city_report.py:2362–2440`, `report/changed.py:63–91`. The report loses the decision basis and mixes two observation windows. Over 48 months each side with four before and two at months 48 and 49, agency totals 196 then 50, --by-share correctly keeps the corner. The report says 1 a year before, 0.5 since, “0 bike crashes since” and “Bike crashes have not fallen since”. The zero is the rough test count excluding the first two months. Carry the comparison basis through, describe the share when it decides, and use the rate window for literal counts since or explicitly label the test window. The map and corner notes also show the misleading zero.
- CS-04 (confirmed, blocking) — `actions/facts.py:2085–2100,2215`. The existing places-to-watch list is omitted from would_list but filtered out of the second choose. In `tests/test_actions.py`'s `_city`, flag Ash Street / Birch Street as watching/too_soon. It disappears from watch and changed_watching is empty. A noted version also gets no dated note in watch. Preserve the previously displayed weak corners in the appropriate section, with the note, and test both states.
- CS-05 (confirmed, blocking) — `report/__main__.py:486–501`, `site/build.py:550–578,667–680`. The printable stand-out list and boundary/road lookup still use unfiltered ranks. Removing #1 leaves it in the printed list and shifts the map pattern keys. In the synthetic _city ranking with boundary and RT 82 tags, Main Street / Oak Street moves to #1 and loses both tags because the lookups still see Elm Street / Main Street there. Use the filtered order before truncation for these consumers and for neighbouring cities' rank references. Leave the separate risk ranking unchanged.
- CS-06 (confirmed, blocking) — `site/build.py:1044–1045`. When all qualifying corners are watching, the filtered list is empty and the city page claims no intersection met the test. Distinguish a genuinely empty result from a list emptied by moving qualifying corners to watching.
- The staged diff passed the reverse check. All 724 targeted non-slow tests passed, including the briefing PDF rerun outside the sandbox after Chrome failed to start. I used synthetic fixtures and relied on the handoff's browser checks for map layout.
- Verdict: changes required

## Handoff, round 2

- Tree: `cc4a388dba04420b40197401612bfc293a3632a0`
- CS-01: `standing` compares counts by cross-multiplying (`since[top] * before[base] <
  before[top] * since[base]`); rounding is for display only. Tests in
  `tests/test_rough_change.py` (one crash in 60 months vs one in 61; shares 1/1,000 vs 1/1,001).
- CS-02: under `--by-share` the share's numerator is the corner's crashes from its own agency
  (`per_year(..., own_agency=...)` gives `agency_crashes`); the all-agency rate is kept for
  display. Test: the review's months 0–95 case now leaves the corner watching/fewer.
- CS-03: rows record `by_share`. `facts._change_line` passes only the decision's own figures
  over the decision's months (`share` when by share, else `per_year`) and drops the rough
  test's `since`/`expected` count, which was over other months. The report note, the watching
  table, the map note (`changed.figures`) and the corner pages say "share of the police's bike
  crashes in the city: x% before, y% since" when the share decided, and "have not been lower
  since". The rough test's word is used only to soften "Fewer so far" to "Fewer so far, but
  too few crashes to tell"; "Fewer so far" itself follows the decision's reason.
- CS-04: only corners `choose` would rank are held back. A place to watch stays a place to
  watch whatever its state (that list is not ranked), with `change_note`; the report shows it
  with `city_report._watch_change` (watching: too soon / fewer so far, not called fixed;
  noted: the dated note). Tests: `test_a_changed_place_to_watch_stays_a_place_to_watch_with_a_note`
  (watching and noted), `test_a_changed_place_to_watch_says_what_is_known_so_far`.
- CS-05: `changed.unwatched(table, rows)` drops watched corners from a stand-out table. Used by
  `report/__main__.py` before the printed list's `head`, and by `site/build.py` `_listed`
  (neighbouring cities' references) and `road_note`. The risk ranking is unchanged. Test:
  `test_the_printed_list_and_the_road_notes_number_as_the_map_does`.
- CS-06: `_unusual` says the list was emptied by watched corners when it was. Test:
  `test_a_list_emptied_by_watched_corners_says_so`.
- Checks: `make check` passed (2128 tests) before the last test addition; then `make lint`,
  `make typecheck` and `tests/test_actions.py tests/test_past_changes.py
  tests/test_rough_change.py tests/test_changed_marks.py`.
- City reruns (counts only): state counts are unchanged in all five cities.

## Verdict, change-states-1, round 2

- CS-01, CS-02, CS-04, CS-05 and CS-06 resolved for the original cases. I verified the exact rate comparison, mixed-agency share, retained weak corner, renumbered boundary and road tags, and all-watching case. The original CS-03 noted case now gives the correct share without the rough test's conflicting count.
- CS-03 (confirmed, still blocking) — `site/city_report.py:2395–2412,2431–2468` and `report/changed.py:81–99`. In the CS-02 mixed-agency example the corner has three crashes in 48 months before and four in 48 months since. A's share falls from 3/51 to 1/49. The watching table puts “5.9% → 2%” under “Bike crashes a year” and says “Fewer so far”, as does the map. The annual rate actually rose from 0.75 to 1. Use a heading and introduction that cover the decision metric and explicitly say “Lower share” for by-share rows in the table, weak-corner notes and map. Test a falling share with rising counts.
- CS-07 (confirmed, blocking) — `actions/facts.py:2086–2102`. The second choose can promote another watching corner into the ranked list. In `tests/test_actions.py`'s `_city`, set Elm Street / Main Street and Main Street / Oak Street to watching/too_soon and call facts(city, most=1). Elm moves to changed_watching, but Oak becomes ranked #1 with state watching and no visible note. Exclude every watching strong candidate before refilling the ranked list, keeping the original cutoff only for deciding which rows to display under Changed, still watching. Preserve CS-04's separate weak list and test the cutoff with consecutive watching candidates.
- Nonblocking display note for CS-01. The 60 vs 61 month example now has the right state but displays “0.2 → 0.2” beside “Fewer so far”. Consider extra precision or counts and months when displayed values tie.
- The staged diff passed the reverse check. All 767 targeted non-slow tests passed across eight files, including the Chrome briefing PDF test run separately. Additional checks used synthetic inputs. I relied on the handoff's browser checks for map layout.
- Verdict: changes required

## Handoff, round 3

- Tree: `af64a3bb71fca5b0062bb6fc8ec6b17e03d6be4c`
- CS-03: one wording for a corner judged by share, in all three places: `city_report._so_far`
  (watching table and places-to-watch notes) and `changed.note` (map and corner pages) say
  "Lower share so far" where `by_share`, "Fewer so far" otherwise. The watching table's column
  is now "Before → since", and its introduction says the figures are bike crashes a year except
  where a police department's reporting was flagged, where they are the corner's share of that
  department's bike crashes and a lower share is what took the corner off the list. Test: the
  round-2 case (5.9% → 2%, rising counts) in `test_a_lower_share_is_said_as_a_lower_share`, and
  the map note in `test_notes_say_too_soon_and_floors`.
- CS-07: every watching corner strong enough to rank (more than `FEW` bike crashes or a severe
  one) is held back before the list is chosen again, so none is promoted; only those inside
  the original cut are named under "Changed, still watching", and any below it is added to
  `left` with why. Weak corners stay places to watch (CS-04). Test:
  `test_no_watching_corner_is_promoted_into_the_list` (two in a row, `most=1`).
- CS-01 display note (nonblocking): left as it is. Rates show to two places, so a tie in the
  display with "Fewer so far" can still happen at very low counts; noted for Geoff.
- Checks: `make lint`, `make typecheck`, and `tests/test_actions.py tests/test_past_changes.py
  tests/test_changed_marks.py tests/test_rough_change.py tests/test_site.py
  tests/test_movement_page.py` (717 passed, not slow).

## Verdict, change-states-1, round 3

- CS-03 and CS-07 resolved. The mixed-agency case with rising counts and a falling share now says “Lower share so far” in the watching table, watch note and map note. Across 20 synthetic cutoff cases no watching corner entered the ranked list. The previously noted display rounding remains nonblocking.
- CS-08 (confirmed, blocking regression) — `actions/facts.py:2103–2108` adds below-cut watching corners to left_out with the right reason, but `site/city_report.py:2928–2936,2976` describes every non-weak omission as ranked below the displayed places. In the new CS-07 test case (first two strong corners watching, most=1), render city_report.body(found, "December 2026"). The paragraph says Main Street / Oak Street ranked below Cedar Street / Fir Street even though Oak outranked Fir and was excluded for watching. Mark all five strong corners watching with most=1 and the report says four corners “ranked below the 0 places listed”. Distinguish watching exclusions from rank exclusions with a structured flag and omit them from the ranked-below sentence. Test the rendered body for both cases.
- The staged diff passed the reverse check. All 769 targeted non-slow tests passed across eight files, including the Chrome PDF test run separately. Additional checks used synthetic data. I relied on the implementer's browser checks for map layout.
- Round 3 ends this loop with CS-08 open. A new loop needs Geoff's go-ahead.
- Verdict: changes required

## Loop change-states-2

- Geoff's standing yes (2026-12-17 12:10 PT) for new loops on the changed-corners work while
  findings shrink.
- Loop ID and round: `change-states-2`, round 1 of at most 3
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`
- Reviewer: `bsc-reviewer`
- Expires (UTC): `2026-12-17T21:19Z`

### Handoff, change-states-2, round 1

- Tree: `725e6f06ea7acf5e765c17a443f2c05d77600cff`
- CS-08: a strong corner held back below the list's cut is in `left_out` with
  `"watching": True`; `city_report` leaves such entries out of the "ranked below the N places
  listed" sentence (they are neither ranked below nor said to be), so neither of the
  review's two cases reads that way. Test: `test_no_watching_corner_is_promoted_into_the_list`
  now renders `city_report.body` for both cases (the second below the cut, and every strong
  corner watched with `most=1`: no "ranked below the 0"); it fails without the fix.
- Nothing else changed since round 3 of change-states-1.
- Checks: `make check` passed (2130 tests).

## Verdict, change-states-2, round 1

- CS-08 resolved. I rendered all 32 watching subsets of the five strong synthetic corners at four list sizes. Across 128 cases no watching corner was ranked or described as lower-ranked. The report still named genuinely lower-ranked corners. With all five watching, the ranked list was empty and the ranked-below sentence was absent.
- CS-09 (confirmed, nonblocking test gap) — `tests/test_actions.py:3900`. The second case collects `every` after the first two corners were already excluded, then replaces their states with only the remaining three. I verified that one place stays ranked, so the zero-place assertion passes without exercising that case. Capture all five before writing any states and assert the final entries list is empty. The independent check above covered this case.
- The staged diff passed the reverse check. All 769 targeted non-slow tests passed across eight files, including the Chrome briefing PDF test run separately. The earlier display rounding limitation remains. No open blockers.
- Verdict: accepted

## Loop change-states-3

- Geoff's standing yes (2026-12-17 12:10 PT) for loops on the changed-corners work.
- Loop ID and round: `change-states-3`, round 1 of at most 3
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`
- Reviewer: `bsc-reviewer`
- Expires (UTC): `2026-12-17T21:57Z`

### Handoff, change-states-3, round 1

- Tree: `694a218b48e813152cf14006f33bedea579c090a`
- Base: the accepted commit `c92d61c` (PR #428); `staged.diff` is against it.
- Intended behavior (default set 2026-12-17, Geoff may flip it): where a corner has several
  confirmed changes, the latest physical one sets the clock (`rough_change.study`: `max`
  in place of `min` over changes that are not `note_only`); paint-only and ends-here changes
  do not reset it. Each earlier physical change is kept in the row's `history`, with bike
  crashes before it and from it until the latest change (`per_year` over months before the
  latest). Reports (`city_report._earlier`: ranked notes, places-to-watch notes, the watching
  table's "What was built" cell) and the map and corner-page note (`changed.note`) say
  "Before the <month> change, about X bike crashes a year; from it until <latest>, about Y."
- Tests: `test_the_latest_physical_change_sets_the_clock_and_earlier_ones_are_history`,
  `test_an_earlier_change_is_told_as_history`, `test_an_earlier_change_shows_in_the_report_too`.
- Checks: `make check` passed (2133 tests).

## Verdict, change-states-3, round 1

- CS-10 (confirmed, blocking) — `src/bike_safety_ca/checks/rough_change.py:344–355`. When every change is note-only, the fallback puts all of them back into `counted`. The new maximum resets the clock and the history loop treats earlier notes as physical changes. I passed Charleston Road at Middlefield Road from the Palo Alto configuration through `past_changes.corners` and `study` with synthetic counts. Adding the second `ends_here` moved the comparison from November 2020 to July 2024, changed the displayed annual rates from 1.2 and 0.58 to 0.67 and 0.67, and added a history sentence. Both changes only end there. Keep the physical list separate, use its maximum when present, preserve the original earliest fallback when empty, and derive history only from physical months. Add a regression test for two note-only dates asserting unchanged rates, unchanged month and empty history.
- The docstrings at `rough_change.py:131,296` still describe the first change. Update them to reflect the selected clock.
- The staged diff passed the reverse check. All 213 targeted tests passed across test_rough_change, test_changed_marks, test_past_changes and test_actions, including the Chrome briefing test rerun outside the sandbox.
- Verdict: changes required

### Handoff, change-states-3, round 2

- Tree: `9d485fecc8e8a200fb8e2037f2b52de0da20df62`
- CS-10: only physical changes set the clock or make history. A corner whose changes are all
  note-only is dated from the first of them, with no history, as before this loop. Test:
  `test_note_only_changes_never_reset_the_clock`. Docstrings of `standing` and `study` now
  describe the clock.
- Checks: `make lint`, `make typecheck`, and the four test files above (all pass).

## Verdict, change-states-3, round 2

- CS-10 resolved. With synthetic counts at Charleston Road and Middlefield Road, the second endpoint note preserved November 2020, the annual rates of 1.2 before and 0.58 since, and empty history.
- I checked all 81 combinations of physical, paint-only and endpoint changes across four dates. Each used the latest physical date when present or the earliest note otherwise. Rates matched the selected date and history contained only earlier physical dates.
- The staged diff passed the reverse check. All 214 targeted tests passed across the four files, including the Chrome briefing test. No open blockers.
- Verdict: accepted

## Loop change-states-4 (limits: 3 rounds, 60 minutes from the first request)

### Handoff, change-states-4, round 1

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base commit: a241907. Snapshot: `/tmp/bsc-review/change-states-4-r1` (`staged.diff`, `tree/`).
- Tree: `c5835ff114cef14474031c994b8dfb1da73fe708`
- Purpose: police file late, so the last months of a crash download hold too few reports.
  In December 2026 Oakland's injury crashes on record ran at about 70% of their usual level
  from April 2026 and about half from July (bike crashes about a third); Cupertino thinned
  from July. The tools dropped only the latest month, so the thin months counted as "since"
  and leaned corners towards "fewer". New `before_after.complete_through(months, last)`:
  walking back from `last`, a month is still filling in while it holds under `THIN` (0.8)
  of the median month in the year before the latest 12, at most `MAX_THIN` (12) months, and
  not at all where that median is under `MIN_LEVEL` (10) crashes or there is no full year
  before. `month_of` turns dates into month numbers. Used by `before_after.run`,
  `corner_change.run` and `placebo` (placed injury crashes), `past_changes.main` and
  `rough_change.main` (the table's injury crashes, duplicates out). `rough_change` writes
  `records_through` and `months_still_filling`; its age for "too soon" is measured to the
  same month, so it counts measurable months.
- Effect on real tables (aggregates only): Oakland's rough screen counts through 2026-03
  (7 months out): 47 corners move to too soon, 1 from fewer to no lower; city line 282 since
  vs 266.7 expected becomes 271 vs 252.5. San Francisco quick builds: 1 month out, 3 corners
  from fewer to no lower, city line unchanged. Berkeley: 1 month out, no change. The
  per-corner test tool's pooled figures: SF 1.08 unchanged, Oakland 1.25 unchanged,
  Berkeley 1.56 becomes 1.58.
- Checks: `make check` passed (2138 tests). Tests: four `test_complete_through_*` in
  `tests/test_rough_change.py`; existing before/after, corner-change and past-changes tests
  pass unchanged.
- Settled: the trim is city-wide, not per agency. A lasting fall (Hayward since mid-2025) is
  not caught here, since the usual level is taken from the year before the latest 12; the
  agency flags handle that.

## Verdict, change-states-4, round 1

- CS-11 (confirmed, blocking) — `src/bike_safety_ca/checks/before_after.py:297,327,372–385`. The loader filters to cyclists before `run` estimates reporting completeness. This uses the outcome itself to decide which months count. With synthetic months 192–300, 100 injury crashes per month falling to 50 from month 296, and five bike crashes falling to two, the injury cutoff is 295. The bike median misses the minimum of ten, so `run` keeps through 299 and counts 53 after months instead of 49 for a change in month 245. Conversely, with injury totals steady at 100 and only bikes falling from 20 to ten, it drops four complete months (49 instead of 53).
- Compute the cutoff from all eligible city injury crashes before the cyclist filter, pass it to the bike analysis, and exclude the newest month only once. Add an integration test covering both directions through the loader and run path.
- The diff passed the reverse check. All 96 tests in test_before_after, test_corner_change, test_past_changes and test_rough_change passed. The new helper tests do not exercise the loader's choice of population.
- Verdict: changes required

### Handoff, change-states-4, round 2

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Snapshot: `/tmp/bsc-review/change-states-4-r2` (`staged.diff`, `tree/`).
- Tree: `e837e75dbef400535e11dd41b6ba1350a384c455`
- CS-11: `before_after.run` takes `last`; `main` passes `records_through(folder, crs)`, which
  judges the cut from every injury crash in the merged table (duplicates out), so the bike
  crashes studied never choose their own months. Without `last`, `run` keeps all but the
  latest month as before. `corner_change` already judges from its placed injury crashes of
  every mode, and `past_changes`/`rough_change` from the table's injury crashes.
- Tests: `test_the_last_month_counted_comes_from_every_injury_crash` (a table thinning at
  the end moves the cut back; whole, it is all but the latest month) and
  `test_run_counts_to_the_month_it_is_given`.
- Checks: `make lint`, `make typecheck`; test_before_after, test_corner_change,
  test_past_changes, test_rough_change (98 passed).

## Verdict, change-states-4, round 2

- CS-11 resolved. With synthetic merged tables including duplicate and non-injury rows, the two round 1 cases now return cutoffs 295 and 299 and count 49 and 53 after months respectively.
- CS-12 (confirmed, blocking regression) — `src/bike_safety_ca/checks/before_after.py:119,409`. With a schema-valid empty merged table, a dated place and a reporting table, `main` now calls `records_through` before `run` can handle the empty bike frame. Converting the maximum of an empty date series to an integer raises `ValueError: cannot convert float NaN to integer`. I reproduced this through `main` with synthetic inputs. Passing the previous default of `None` instead reports Main as skipped, consistent with the empty case in `tests/test_before_after.py:140–142`. Skip the cutoff lookup when the bike frame is empty or return None when there are no valid dates. Cover the command path so the existing empty-input behavior survives.
- The diff passed the reverse check. All 98 tests across the four targeted files passed.
- Verdict: changes required

### Handoff, change-states-4, round 3

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Snapshot: `/tmp/bsc-review/change-states-4-r3` (`staged.diff`, `tree/`).
- Tree: `2a66b13062a98a3e894352553b1f7531baa88209`
- CS-12: `records_through` returns 0 for a table with no dated crash, so `main` goes on to
  `run`, which returns its empty result as before. Test:
  `test_an_empty_crash_table_has_no_month_to_count`.
- Checks: `make lint`, `make typecheck`; the four test files (99 passed).

## Verdict, change-states-4, round 3

- CS-12 resolved. I reran before_after.main with synthetic inputs and mocked loaders. An empty merged table now reports Main as skipped without raising an exception.
- CS-11 remains resolved. Through the same command path, a drop in all injury reports gave 49 after months and a drop in bike reports alone retained all 53.
- The staged diff passed the reverse check. All 99 tests across test_before_after, test_corner_change, test_past_changes and test_rough_change passed. No open findings for this loop.
- Verdict: accepted

## Loop change-states-5 (Geoff's standing yes, 2026-12-17)

- Loop: `change-states-5`, round 1 of at most 3, expires 2026-12-18T00:49Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: 53e8d6d. Snapshot: `/tmp/bsc-review/change-states-5-r1` (`staged.diff`, `tree/`). Tree: `5116a83dbac30e38363e389f0b1441d2d7a54a23`
- What it does (site wording only, src/bike_safety_ca/site/city_report.py):
  - "How past changes have gone": the first paragraph now gives the plain finding
    ("bike injury crashes were N% lower in the first four years after than in the four
    years before, compared with the rest of the city") and the caveat; the per-1,000
    figures, the window and the car-only range move to a second "How this is measured"
    paragraph. Same numbers, same conditions.
  - "Changed, still watching" intro: it said share is used "where a police department's
    reporting was flagged as unusual", but share is used where the city's rows are
    by_share (Palo Alto and Los Altos via --by-share). It now says, only when a row is
    by_share, "Many police reports went missing here, so the figures are the corner's
    share of the bike crashes the city's police recorded"; otherwise "The figures are
    bike crashes a year."
- Tests: tests/test_past_changes.py updated (finding first, no 1,000 in the first
  paragraph; intro wording for both cases).
- Checks: make check passed (2141 tests).

## Verdict, change-states-5, round 1

- CS-13 (confirmed, blocking) — `src/bike_safety_ca/site/city_report.py:2472–2481`. The new share introduction treats the measurement choice as proof of missing reports and says a lower share took the corner off the list even when every row is too recent to judge. I ran `rough_change.study` with `by_share=True`, no flags, one background bike crash every month from 0 through 71, one corner with crashes in months 5, 61 and 65, and a rebuild in month 60. The share rose from 1/61 to 2/14. Through `facts._change_line` and `_changed_watching` the only row correctly says “Too soon to tell”, yet the introduction claims a lower share removed it. The flag selects a metric and carries no evidence of missing reports.
- Describe the two reasons conditionally. For example, “We leave a corner off the ranked list if the change is too recent to judge or if the corner’s share of bike crashes recorded by police fell after the change.” Only attribute missing reports where separately established. Add a share-only table with a single too-soon row and a rising share.
- The profile edit retains the calculation, caveat and measurement details. The diff passed the reverse check. All 211 tests across test_past_changes, test_rough_change and test_actions passed, including the briefing PDF test run separately.
- Verdict: changes required

### Handoff, change-states-5, round 2

- Implementer: bsc-implementer-3. Reviewer: bsc-reviewer. Snapshot: `/tmp/bsc-review/change-states-5-r2`. Tree: `48be190275c0bc7be02e31799669038d1ec56a2b`
- CS-13: the share intro no longer claims missing reports or that a lower share removed
  the corner. Lead: "taken off ... while there is too little record to judge, or because
  their bike crashes (or their share of them) have been lower since". Share cities add:
  "Here the figures are each corner's share of the bike crashes recorded by the police
  agency that files most of its reports, not bike crashes a year."
- New test: a share-only table with one too-soon row whose share rose says "Too soon to
  tell" and neither "went missing" nor "lower share".
- Checks: make lint, make typecheck; tests/test_past_changes.py, test_rough_change.py,
  test_actions.py (211 passed).

## Verdict, change-states-5, round 2

- CS-13 resolved. I reran the rising-share case from study through the rendered table. The introduction gives the possible reasons conditionally, makes no claim about missing reports, and the row says “Too soon to tell”. I checked both recent and older changes under each measurement method. The older cases correctly distinguished a lower share from fewer crashes a year.
- The staged diff passed the reverse check. All 211 tests across test_past_changes, test_rough_change and test_actions passed, including the briefing PDF test. No open findings for this loop.
- Verdict: accepted

## Loop change-states-merge (bring #428 up to date for Geoff's merge word, 2026-12-18)

- Loop: `change-states-merge`, round 1 of at most 3, expires 2026-12-18T02:09Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: 3ec83d2 (accepted head). Merged in: the updated #423 (rough-change-test
  69cb519, which carries #418–#421 and main as merged into them and accepted in their
  own loops today).
  Committed locally as 2ccda94, not pushed.
- Snapshot: `/tmp/bsc-review/change-states-merge-r1`: `merge.diff` (3ec83d2 to the merged head) and `over-423.diff`
  (the merged head against #423's branch: what #428 adds).
- Tree: `7e3b7f3128dfb128097bee0e5dd4e10b832a0268`
- Conflicts: `site/corner_pages.py`: this branch's change-note line and main's `build.caution_block(city)` line both kept, change note first.
- Expected: `over-423.diff` holds only #428's own change as accepted.
- Please check: nothing from either side lost or reverted.
- Checks: `make check` passed on the merged tree.

## Verdict, change-states-merge, round 1

- Both diffs reversed cleanly. I verified the merged and parent blob hashes for all paths in both diffs and inspected the shared edits. No conflict markers or lost changes found. The report keeps both the change notes and the updated diagram links. The map receives both changed markers and reporting warnings.
- In 24 synthetic corner page cases, each applicable note and caution appeared once, with the change note first. Both pinned links opened recorded crashes at zoom 18 in the JavaScript fixture with the expected boundary and interior filters. Unpinned links retained the coordinate fallback.
- All 798 non-slow tests across 12 targeted files passed, including the reporting cutoff, history and watching regressions. I did not repeat visual browser checks. No open merge findings.
- Verdict: accepted

## Loop change-states-main (merge of main after #423 and #426 merged, 2026-12-18)

- Loop: `change-states-main`, round 1 of at most 3, expires 2026-12-18T03:19Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: 85071d9 (accepted in change-states-merge). Merged: #423's final head 15e120e
  (its tree is main's d115104 exactly), committed locally as d51d69f, then origin/main
  (staged; its tree equals d51d69f's).
- Snapshot: `/tmp/bsc-review/change-states-main-r1`: `since-accepted.diff` (85071d9 to the merged tree),
  `over-main.diff` (what #428 now adds to main) and `accepted-over-423.diff` (what
  #428 added over #423 as accepted, for comparison).
- Tree: `1815bd77cb36fe898cb4e98150acd5f7e3e2c2ca`
- Main now holds #426's corner history, so a corner page had #428's change note with
  the ranking's rates above #426's history with its own rates: CC-08 from
  changed-corners-with428 (accepted there in round 3). The same fix is ported here:
  `changed.note(row, rates=False)` (no rates, no direction) used on a corner page
  when the history section shows; its tests in test_changed_marks.py and test_site.py.
  `corner_pages.py` resolution: both imports; #426's `section(...)` call (without
  #427's `complete_to`) computed once as `story`.
- Other conflicts (add/add from squashed history: change lists, rough_change, past
  changes, facts, city_report, style.css, tests): resolved by merging 15e120e first,
  which needed only corner_pages.py by hand; rough_change.py and test_rough_change.py
  took this branch's side since main's copies equal 15e120e's.
- Please check: `over-main.diff` against `accepted-over-423.diff` differs only by the
  CC-08 port and #426's history wiring; nothing of main's lost.
- Checks: `make check` passed on the merged tree (2158 tests).

## Verdict, change-states-main, round 1

- I verified the blob hashes in all three diffs. Reversing over-main directly recovered the same files as reversing since-accepted and then accepted-over-423 in memory. The historical comparison includes the old head’s absence of #426 and earlier review records. The merge restores main’s versions. The remaining edits match the CC-08 port, its tests and the corner history integration. No lost edits or conflict markers found.
- Both CC-08 cases passed with #426’s history implementation. Across 12 synthetic pages the brief note retained the standing and any follow-up date without competing rates or direction. Pages without history retained full notes. The caution followed the note and both map links agreed where history appeared.
- All 632 targeted tests across ten files passed. I did not rerun the full suite or inspect browser layout. No open findings.
- Verdict: accepted
