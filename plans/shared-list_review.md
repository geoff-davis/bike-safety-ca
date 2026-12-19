# Review: shared-list

One file per task or PR. The implementer and reviewer take turns appending;
neither rewrites the other's text.

## Current state

- Status: accepted (round 3)
- Next action: commit, push, open the PR (no merge: the coordinator merges)
- Base commit: `91fa3f9` (PR #451's head, branch `cleared-pages`); snapshot: `/tmp/bsc-review/shared-list-r3/` (round 3)
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `shared-list-1`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-shared-list`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T08:37Z` (sent about 07:37Z)

## Handoff, round 1

- Tree: `8c04d9f2dcf8fde2ee9a02ec9e5cfbbe2ed73da6`
- Tier: Critical (every page, the printed lists and the reports read the new file)
- Intended behavior and acceptance criteria:
  1. One per-city `ranking/corner_states.json`, written once beside the ranking by
     the report step (`report/corner_states.py`, `decide` / `write`), and read by
     every consumer: the crash map lists, the printed stand-out list, the city
     page, region page, corner pages, search, and the city reports (facts). It
     holds per corner: risky place (`risky`), whether it is on the map's risky
     list (`on_map`), stand-out number, `listed`, `severe`, `fatal`, `weak`,
     `score`, `school` (students, for a weak corner heavily used on school
     routes) and a change row. Header: ranking and change-file sha256, routes,
     years, risky_top, `order`. A file from another ranking or change file stops
     the build (`StaleStates`).
  2. Watched or cleared risky corners keep their risky rank and carry one dated
     change note wherever the risky list appears (city page, region page,
     corner page, search, risky PDF list, crash map).
  3. Weak rule (`crash_history.weak`): every corner with 2 bike crashes or fewer
     is "too few to be sure", a serious or fatal one too (split-half result in
     `docs/calibration_check.md`). The serious or fatal fact is said after the
     caveat: "One was serious." / "Both were serious." / "One was fatal.", on
     the site lists, crash map, corner pages, printed list and reports.
  4. One order for the 2-crash group, decided once (`corner_states.ORDER["few"]`:
     serious first, then students on school routes, then extra crashes) and read
     by the site (`_listing`) and the reports (`facts._watch_order`). The strong
     order is left as each side had it, written in the file as
     `ORDER["strong"] = {"site": "extra", "report": "score"}` and read through
     `strong_key` by both.
  5. Report rule: a 2-crash corner with a serious crash is a place to watch,
     within the cap of 5 and only where strong corners leave room; the
     "left out" line says "had 2 crashes, one serious, ..." Reports use the
     site's phrases: "too few to be sure" in place of "weaker evidence"
     (facts watch_rule, narrative checker and prompts, advocate heading, city
     summary line), and each listed place says "Very unlikely / Unlikely to be
     chance alone" (a corridor: of each corner, or how many are each) in the
     full report. The briefing does not, for lack of room (it links to the full
     report).
  6. The deck leaves out a stand-out corner on too few crashes (a slide cannot
     carry the caveat).
- Changed areas and affected producers and consumers: `report/corner_states.py`
  (new), `report/__main__.py` (writes the file), `report/ranking.py`,
  `report/changed.py`, `report/movement.py`, `report/movement_map.html`,
  `model/crash_history.py`, `site/build.py`, `site/corner_pages.py`,
  `site/search.js`, `site/deck.py`, `actions/facts.py`, `actions/narrative.py`
  and its two prompt files, `site/city_report.py`, `site/advocate_report.py`,
  docs.
- Pattern inventory: every reader of the stand-out and risky lists now goes
  through `corner_states.States` (`listing`, `on_map`, `risky_notes`,
  `listing_rows`, `map_lists`); corner pages fall back to the map-reading
  `on_map` of #451 only where no `corner_states.json` exists.
  "weaker evidence": every occurrence in src and tests replaced.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` (ruff, format, mypy, tests) | this tree | 2262 passed, coverage 93.09% | slow tests | implementer |
  | 22-city before/after build (91fa3f9 vs this tree), report step + site with `--reports` | this tree (deck change after) | all 44 report runs exit 0; every difference explained below | none | implementer |
  | crash map at 390 px, print preview, shared crash link (Los Altos) | this tree | list rows wrap, "One was serious." shown, print list fine, crash link opens its pop-up | none | implementer |

  22-city diff summary (counts only; no records): 24 corners become weak
  (as expected); risky notes added in the top 5 for 3 cities and one PDF-only
  note; the printed stand-out list disagreed with the map order in 5 cities
  before and in none after; report place lists change in 2 report cities
  (fewer strong places, new places-to-watch list), watch order in 1.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | a page's or report's list differs from the file | `test_corner_states.py::test_every_page_lists_the_corners_as_the_file_decides`, `test_the_pages_follow_the_file_not_their_own_rules` | caught | made-up city |
  | stale file (other ranking / changes) | `test_a_file_from_another_ranking_or_change_file_stops_the_build` | caught | |
  | watched/cleared risky corner note | `test_a_watched_or_cleared_corner_keeps_its_risky_rank_with_its_note` | caught | |
  | 2 crashes with a serious one is weak, said after | `test_a_two_crash_corner_with_a_serious_crash_is_weak_and_says_so`, `test_few_crashes.py` | caught | |
  | one few-crash order on map and printed list | `test_the_few_crash_corners_have_one_order_on_the_map_and_the_printed_list` | caught | |
  | reports and site share the few order, and follow the file's `order` | `test_actions.py::test_the_reports_and_the_site_order_the_few_crash_corners_alike` | caught | |
  | report rule: serious 2-crash corner a place to watch, first, cap, room | `test_a_serious_two_crash_corner_is_a_place_to_watch_and_comes_first` | caught | |
  | report watch says its serious crash in both reports | `test_a_place_to_watch_says_its_serious_crash_in_both_reports` | caught | |
  | report strong order unchanged | `test_a_serious_crash_does_not_outweigh_two_more_crashes` | caught | |
  | narrative watch sentence needs "too few (crashes) to be sure" | `test_narrative.py::test_next_steps_name_no_design_and_watch_lines_say_weak_evidence` | caught | |
  | deck leaves out a weak corner | `test_deck.py::test_the_crash_map_s_own_lists_give_the_corners_and_the_count` | caught | |
  | kept corner page says where the file lists it | `test_a_kept_page_says_where_the_file_lists_its_corner` | caught | |

- Settled decisions (do not re-report): the weak rule (`bike <= FEW` whatever
  the severity) and the serious fact said after the caveat; the few order
  serious, school, extra; strong orders unchanged on each side; the "Show
  more" fold is a later PR; the cap of 5 and the room rule; reports' watch
  order now counts students only where the site does (heavily used school
  routes), so a lightly used route no longer lifts a corner.
- Known limitations and out of scope: the briefing has no chance phrase; decks
  name no risky list, so carry no change note; the region page names
  corners only (a school-kept weak corner there has no caveat, as before);
  noted (paint-only) risky corners get no risky note.

### Verdict, shared-list-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 8c04d9f2dcf8fde2ee9a02ec9e5cfbbe2ed73da6
- SL-01 (confirmed, blocking), site/build.py:1063–1076,1342–1355,2505–2518 and site/corner_pages.py:94–132. A serious weak corner with no school trips can now precede a school-kept weak corner. I used five risky-only rows followed by Elm and Oak, both on two crashes, Elm with one fatal and Oak with 80 students. The file, map and print list give Elm #1 and Oak #2. first_listed removes Elm, then the city and corner pages renumber Oak #1. map_places has only (2, Oak), so the city loses the link and pattern lookup and search_index omitted Oak entirely. Carry the file's listed number through the filtered views and lookup keys, keeping the row cap separate. Test this mixed case with both corners outside the risky top five, including region links, road notes and search.
- SL-02 (confirmed, blocking), report/corner_states.py:144–162,436–440, report/__main__.py:565–575 and site/build.py:1007–1017. A summary-only run with a ranking and no readable map passes crashes=None and writes unjudged states. Both the printed list and site then lack the weak flag. With two recorded crashes and chance 0.95 the rendered record said “Very unlikely to be chance alone.” The new weak rule only needs the ranking count. Apply it even when severity is unknown, keeping unknown severity separate from zero. Cover the summary-only and legacy no-map paths. The existing unjudged test preserves the old assumption.
- SL-03 (confirmed, blocking), actions/facts.py:631–650,711–721,839–871. Reports take weak and school from the file but recompute severity, fatal counts and score from map rows without checking the saved values. With the SL-01 fixture, changing only Elm's fatal code to minor in the map left site IDs, counts, ranking and change hashes intact. facts.candidates accepted it and facts.choose reversed Elm/Oak to Oak/Elm while the file still said Elm first and one fatal. Check the map's severity split against the saved decision and stop on disagreement, or otherwise ensure the report cannot silently contradict the shared file. Test a same-count severity change.
- SL-04 (confirmed, nonblocking for current list callers), report/corner_states.py:120,145–146. decide accepts Iterable but scans it twice. Passing iter(events) instead of the same list turned “One was fatal.” into “One was serious.” because the first pass exhausted the iterator. Count both in one pass or materialize once and test parity.
- The staged diff reversed cleanly. All 915 targeted tests passed across actions, changed marks, city summary, corner states, deck, few crashes, narrative, school, site, watch rule and movement page. The briefing print test passed on retry outside the sandbox after Chrome hit SIGTRAP. I used made-up inputs and did not repeat the real-city build or live browser checks.
- Verdict: changes required

## Handoff, round 2

- Tree: `565b05f88164df1c1537bb303422c97938559eb5`
- Snapshot: `/tmp/bsc-review/shared-list-r2/` (staged.diff is the whole change against `91fa3f9`, as in round 1)
- Answers to round 1:
  - SL-01: the file's `listed` number is carried through the filtered views.
    `site/build.py` gains `numbered(table)` (each row's `listed`, else its
    position), used by the city page's stand-out table, `_listed` (whose
    entries now carry the number: `line_note`, `_same_corner`), the region
    page and the search. `road_note`'s bound for the stand-out list is the
    whole list (the row cap stays apart, in `first_listed`). Corner pages
    (`corner_pages.py`) give `row.listed` as the corner's number; the TOP cap
    still counts rows. Test: `test_corner_states.py::test_a_listed_number_holds_where_a_hidden_few_crash_corner_comes_first`
    (your fixture: five risky-only rows, Elm 2 crashes one fatal, Oak 2
    crashes 80 students; city page number 2, link, pattern "2 of 2", road
    note, corner page #2 and its map link, region column, search). It fails on
    the round-1 build.py/corner_pages.py (number 1, "Not available").
  - SL-02: `decide` judges every stand-out corner by its count
    (`crash_history.weak(bike, severe)`, `severe` now `int | None`) whether or
    not crashes are known. `severe`, `fatal` and `score` are written only when
    crashes are known; the header has `"judged": true` and a new
    `"severity": <known>` (`States.severity`). `listing_rows`' severe/fatal
    columns are nullable (NA when unknown); `ranking._weak` judges by count
    when a row has no `weak` column (the ranking read with no states);
    `_order` treats unknown severity as none. `as_listed` now skips relisting
    a map only when severity is not known (it read `judged`). Tests:
    `test_corner_states.py::test_with_no_crash_map_two_crashes_are_still_too_few`
    (summary-only `decide(crashes=None)`: weak, no severe/fatal/score keys,
    last, printed list and map list say too few);
    `test_few_crashes.py::test_a_weak_corner_goes_last_and_says_it_has_too_few_crashes`
    (the unjudged part now expects weak and NA severity) and
    `test_a_stand_in_city_with_no_crash_map_judges_by_the_count` (renamed: the
    legacy no-map site path). Expected values changed, with reasons: in
    `test_report_ranking.py::test_corners_with_unusually_many_crashes_are_listed_by_their_extra_crashes`
    the 2-crash corner now says "Only 2 crashes: too few to be sure." (the new
    rule with no map); in `test_site.py` four tests that relied on a
    2-crash corner reading "Very unlikely" with no map now give it 3 crashes
    (`observed_bike_crashes=[3, 3]`, commented "SL-02"), so their recorded
    counts read 3; the `_same_corner` test tuples carry a number.
  - SL-03: `facts.candidates` raises `corner_states.StaleStates` when the map's
    serious/fatal counts at a corner differ from the file's `severe`/`fatal`
    (skipped when the file has no severity). Test:
    `test_actions.py::test_the_report_stops_when_the_map_s_serious_crashes_differ_from_the_file`
    (same count, one crash's severity changed).
  - SL-04: `decide` materialises `crashes` once. Test:
    `test_corner_states.py::test_the_crashes_are_read_once` (iterator equals
    list, Cedar's severe/fatal).
- Checks: `make format` on the touched files; `make check` passed (ruff,
  mypy, 2266 passed, coverage 93.09%).
- Covering test files: `tests/test_corner_states.py`, `tests/test_few_crashes.py`,
  `tests/test_site.py`, `tests/test_report_ranking.py`, `tests/test_actions.py`.
- Real-city effect of SL-01 (described, no record data): in one city the
  page numbers of two school-kept corners were 4 and 5 against the map's 5
  and 6, with "Not available" for the pattern; the fix gives the map's
  numbers. The 22-city build has not been rerun since round 1.

### Verdict, shared-list-1, round 2

- Reviewer: bsc-reviewer-2
- Tree: 565b05f88164df1c1537bb303422c97938559eb5
- SL-01 through SL-04 pass the original reproductions. Oak keeps #2 and its search link, two crashes remain weak without a map, a changed fatal count raises StaleStates when severity was saved, and an iterator preserves the fatal fact.
- SL-05 (confirmed, blocking), report/__main__.py:566–572, site/build.py:997–1001,1104,2325–2332 and actions/facts.py:873. A summary-only run looks only for crash_movement_map.html. A folder with just the supported test-crash-map.html instead can therefore have states with severity=false alongside a readable map. I wrote those states with crashes=None using the SL-01 fixture and supplied the prefixed map with Elm's fatal crash. The city listed Oak #1, the map had Elm #1 and Oak #2, the report chose Elm then Oak, and search returned no corners. The site trusts the saved order and skips relisting, while the report skips the severity check. Reject severity-unknown states when a readable map supplies crash data, or regenerate consistent states from the selected map before any consumer uses them. Cover the prefixed-map case and preserve the genuine no-map fallback.
- The staged diff reversed cleanly. All 417 targeted tests passed, including the separate Chrome print test. I used synthetic inputs and did not repeat the real-city build.
- Verdict: changes required

## Handoff, round 3

- Tree: `697ac1cc77b87210dcf4355a1b92fff5cbeb11de`
- Snapshot: `/tmp/bsc-review/shared-list-r3/` (staged.diff against `91fa3f9`, as before)
- Answer to round 2:
  - SL-05: `site/build.py` `states()` raises `corner_states.StaleStates` when it
    reads a file with stand-outs and `severity: false` while the city's crash
    map (found by `found(city, "crash-map.html")`, so the prefixed name too)
    holds crashes. Every site reader and `facts.candidates` go through
    `states()`, so neither the site nor the report uses such a file. A folder
    with no map at all keeps the file (the genuine no-map fallback). The
    report step's summary-only lookup of `crash_movement_map.html` is
    unchanged: what it writes beside another map is now refused where read.
    Test: `test_corner_states.py::test_states_written_with_no_crash_map_stop_beside_a_map`
    (states from `decide(crashes=None)` beside `exampleton-crash-map.html`
    stop; with the map removed, the states load with `severity` false).
- Checks: `make format` on the touched files; `make check` passed (ruff,
  mypy, 2267 passed, coverage 93.10%).
- Covering test files: `tests/test_corner_states.py`, `tests/test_few_crashes.py`,
  `tests/test_site.py`, `tests/test_actions.py`.

### Verdict, shared-list-1, round 3

- Reviewer: bsc-reviewer-2
- Tree: 697ac1cc77b87210dcf4355a1b92fff5cbeb11de
- SL-05 resolved. In the Elm/Oak reproduction, the city list, corner pages, search and report candidates all raised StaleStates when the prefixed map supplied crashes absent from the summary's decision. Without a map, both corners remained weak with unknown severity. After regenerating the states from the map, Oak kept #2 and its search link, and the report put Elm first.
- SL-01 through SL-04 remain resolved. No open findings.
- The staged diff reversed cleanly. All 418 targeted tests passed, including the separate Chrome briefing print test. I used synthetic inputs and did not repeat the real-city build.
- Verdict: accepted

## Handoff, shared-list-merge, round 1 (merge recheck)

- Implementer: bsc-implementer-3 (pane wF:p9)
- Reviewer: bsc-reviewer-2
- Loop: shared-list-merge, limits 3 rounds and 60 minutes, started 2026-12-19T14:05:57Z
- Accepted head: `ab210e60e813059877febb1ee538fd28e22d094f`; new head: `bd267eb4d2038c2898a47b35465cfd59dfa407a4`
- Snapshot: `/tmp/bsc-review/shared-list-merge-r1` (tree/, since_accepted.diff, pr_vs_main.diff)
- Tree: `39769098784b8512fa134d7b0f2517d626dbd57c`
- Purpose: the lower pull request squash-merged into main. I merged its final
  GitHub head (`77472c72c30e19bcda5706915310a1607f60a45d`) into this branch, then main; main's tree equals that
  head's tree, so the main merge kept the branch side. Please confirm
  `since_accepted.diff` holds only files main already had (no change to this
  pull request's own work), and that `pr_vs_main.diff` is this pull request's
  accepted change and nothing else.
- Checks: make check passed on the merged head (ruff, mypy, 2267 passed, coverage 93.10%).

### Verdict, shared-list-merge, round 1

- Reviewer: bsc-reviewer-2
- Tree: 39769098784b8512fa134d7b0f2517d626dbd57c
- Confirmed the merge preserved the accepted PR work. The only changes since acceptance are additions to plans/publish-log-1219_review.md, plans/site.md and site/published-corners.txt. None appears in the 31-file PR diff against main, so all three match main and every PR path matches the accepted head.
- Recomputed the snapshot tree ID, verified the before and after blob IDs in both supplied diffs and checked both reverse together cleanly. No findings. This was a merge comparison only. I did not rerun tests.
- Verdict: accepted
