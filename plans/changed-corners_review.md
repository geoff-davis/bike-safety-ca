# Review: changed-corners

## Current state

- Status: complete (loop changed-corners-final accepted in round 1)
- Next action: reviewer reviews round 1
- Base commit: `6537e1a` (#423 rough-change-test with #426 corner-history merged in); snapshot: `/tmp/bsc-review/changed-corners-r1/`
- Open findings: none
- Decisions needed from the user: the judgement rules for issue 414's lists (not in this round)

## Loop

- Loop ID and round: `changed-corners-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-changed-corners`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-17T20:04:12Z`

## Handoff, round 1

- Tree: `17d654bc84eee689750d1230c2753b5928ca61d8`
- Tier: Standard
- Intended behavior: the first piece of the changed-corners build (issue 414). Corner pages
  (#426) now also show the changes on the dated street change lists (`config/streets/changes.yaml`
  and `<city>_changes.yaml`, from #420/#421), not only the crash map's own EVENTS, so a listed
  change shows before the map is made again.
  - `corner_history.listed_changes(folder, city)`: reads each list with `events.load(path,
    city=...)`, shaped as EVENTS; a list that does not read (e.g. a kind the loader does not
    know) is logged and skipped.
  - `corner_history.merged`: map and listed changes once each, by place (4 decimals), month and
    label, in date order.
  - A change applies to a corner within `CHANGE_M = 30` m (issue 414's rule), in place of the
    1e-4 degree match used for crashes.
  - `corner_pages.held(city, site)` adds the listed changes when the site knows its repository.
- Verification: `make check` | staged tree | 2120 passed | slow deselected | bsc-implementer-3.
  Berkeley's Dwight/Milvia page rendered with its May 2022 listed change at 390 px.
- Settled decisions: list read failures do not stop the build; the map's validation is unchanged.
- Known limitations: Palo Alto's list does not load (a kind `bike_boulevard` the loader rejects),
  so its changes are skipped with a warning; the watching list and dated notes come later.

## Verdict, changed-corners-1, round 1

- CC-01 (confirmed, blocking) — `src/bike_safety_ca/site/corner_history.py:93–105,156–164`. The map stores the nearest corner coordinates after `report/events.py:attach` moves the change up to 40 m. The list keeps its original point. I loaded one synthetic May 2021 signal at (37.5002, −122.1), attached it to (37.5, −122.1) as the map does, then merged it with the same list. The page showed “New signal” twice because the keys differ at four decimals. At 37.50032 (about 36 m), the snapped copy still appeared despite the 30 m rule. Reconcile corresponding map and list copies before distance filtering, using the original listed point when known. Preserve genuinely distinct nearby changes and map-only events. Test both offsets through attach, merge and section.
- CC-02 (confirmed, blocking) — `corner_history.py:82–86`. The invalid-list test omits `at`, so the loader skips the entry before inspecting `changes: 3`. Add `at: [37.5, -122.1]` and `streets: [A, B]` and the same input raises TypeError at `report/events.py:210`, aborting the build. File read errors such as IsADirectoryError also escape. Handle these failures at the list boundary, log them and continue with the other list. Test that the other list survives.
- CC-03 (confirmed, blocking regression) — `corner_history.py:101`. A six-field embedded event with a null latitude now raises TypeError in merged before the guarded distance check can skip it. Previously the page ignored that entry. Skip nonnumeric coordinates before constructing the key and verify a valid adjacent event remains visible.
- The staged diff passed the reverse check. All 178 non-slow corner history and site tests passed. I used synthetic events and rendered section HTML for the additional cases.
- Verdict: changes required

## Handoff, round 2

- Tree: `ff9c3db0b1408b885124b349de1805441000c160`
- CC-01 fixed: `merged` keeps the listed changes at their own places and drops a map change of
  the same month and label within `SNAP_M = events.MATCH_M` (40 m) of a listed one, the copy
  `events.attach` moved onto a corner; the 30 m rule then applies to the listed place. Distinct
  nearby changes and map-only changes stay. Test:
  `test_the_map_s_snapped_copy_of_a_listed_change_shows_once_at_the_listed_place` (22 m: once;
  36 m: not at all; through `attach`, `merged` and `section`).
- CC-02 fixed: `listed_changes` logs and skips any failure reading a list (not only
  ValueError). Test: your `at`/`streets` + `changes: 3` case and a `changes.yaml` directory.
- CC-03 fixed: `merged` skips events without numeric, finite places. Test:
  `test_a_map_change_without_a_place_is_skipped_and_its_neighbour_kept`.
- Verification: `make lint`, `make typecheck` ok; `pytest tests/test_corner_history.py tests/test_site.py` passed.

## Verdict, changed-corners-1, round 2

- CC-01's original 22 m and 36 m cases pass. CC-02 and CC-03 are resolved. I also verified that a malformed city list leaves a valid shared list intact.
- CC-04 (confirmed, blocking) — `src/bike_safety_ca/site/corner_history.py:119`. Copy the same valid Testville signal entry into both changes.yaml and testville_changes.yaml. With no map events, listed_changes returns two copies and merged keeps both. The rendered section lists the signal twice. Deduplicate the listed inputs by the intended four-decimal place, month and label before reconciling the map.
- CC-05 (confirmed, blocking) — `src/bike_safety_ca/site/corner_history.py:120–131`. The 40 m search scans the growing output, so it also compares map events against other map events. I attached two May 2021 “New signal” events with different sources to their own corners at (37.5, −122.1) and (37.50032, −122.1), about 36 m apart. With no listed events, only the first corner showed a signal. Reversing the input reversed which corner lost its history. With just the first signal listed, both map events were suppressed. Keep distinct map places and match snapped copies one-to-one against listed entries, prioritizing exact or nearest matches independent of input order. Test both orders with zero and one listed copy.
- All 180 non-slow corner history and site tests passed. The staged diff passed the reverse check. Additional reproductions used synthetic lists and rendered section HTML.
- Verdict: changes required

## Handoff, round 3

- Tree: `22a447d941983cc5ec947486ffeab2900614a25f`
- CC-04 fixed: listed changes are deduplicated by place (four decimals), month and label before
  the map is reconciled.
- CC-05 fixed: map changes are matched only against listed ones, one to one, nearest pairs first
  (all candidate pairs sorted by distance), so neither input order nor another map change decides;
  the output is sorted by date, end, label and latitude.
- Test: `test_a_change_on_both_lists_shows_once_and_map_changes_keep_their_corners` (your two
  cases, both orders, and one listed copy taking only its nearest map copy).
- Verification: `make lint`, `make typecheck` ok; `pytest tests/test_corner_history.py tests/test_site.py` passed.

## Verdict, changed-corners-1, round 3

- CC-04 and the original CC-05 cases pass in both orders. CC-01 through CC-03 remain resolved. All 181 non-slow corner history and site tests passed. The staged diff passed the reverse check.
- CC-05 remains open for equal distances (confirmed, blocking) — `src/bike_safety_ca/site/corner_history.py:129–141`. The pair sort breaks ties by input indices. I passed two May 2021 “New signal” events through events.attach with corners at latitudes 37.49968 and 37.50032, both at longitude −122.1, southern corner first. Signal A at 37.5 (source `https://example.org/A`) is listed and snaps south. Signal B at 37.50032 (source `https://example.org/B`) is map-only and snaps north. The listed point is about 36 m from both corners, so only B should show, on the north page. With map order A,B the rendered counts south,north are [0,1]. With B,A they are [1,0]. The merge drops B, retains A twice and shows A beyond the 30 m limit. Prefer matching source URLs at equal distance and use stable event fields for any remaining ties. Test both orders through attach, merged and section.
- Round 3 ends this loop with CC-05 open. A new loop needs Geoff's go-ahead.
- Verdict: changes required

## Loop changed-corners-2 (Geoff's go-ahead, 2026-12-17 11:28 PT: "Do the review")

Limits: 3 rounds, 60 minutes from the first request. Implementer: bsc-implementer-3 (pane wF:p9).

### Handoff, changed-corners-2, round 1

- Base: HEAD 6537e1a (origin/rough-change-test + merge of origin/corner-history).
- Snapshot: /tmp/bsc-review/changed-corners-2-r1 (tree/ is the staged files; staged-vs-head.diff is this change).
- Tree: `4942e014691eb56d7be959615517bef8b6bd6003`
- Purpose: corner pages add the city's listed changes (config/streets/changes.yaml and
  <city>_changes.yaml, read with events.load) to the changes the crash map already holds,
  without showing one change twice; a listed change belongs to a corner within CHANGE_M (30 m).
- Since loop 1: CC-05: an equal-distance tie goes to the map copy whose source matches the listed one
  (corner_history.merged); test
  `test_a_tie_in_distance_goes_to_the_copy_with_the_listed_source` covers it.
- Checks: make check passed (2124 tests).
- Settled: unreadable lists (palo_alto_changes.yaml, kind bike_boulevard) are skipped with a
  warning; record data never leaves data/ and output/.
- Reviewer: bsc-reviewer. Sent 2026-12-17T19:32:09Z.

### Verdict, changed-corners-2, round 1

- The distinct-source CC-05 reproduction now passes. I ran both orders through events.attach, merged and section. Only the northern page shows the map-only signal.
- CC-05 (confirmed, still blocking) — `src/bike_safety_ca/site/corner_history.py:129–141`. When both signals cite the same project URL, distance and source tie, so input indices still decide which corner loses its signal. In the new regression test, set B's source to A's URL. With the same southern-first corner order in attach, the listed midpoint snaps south. Rendering the merged events in map order A,B gives [0,1] signals on the south and north pages, but B,A gives [1,0]. This drops the northern signal and shows the listed signal beyond 30 m. I also reproduced it when B runs through July and only A matches the listed end month.
- Prefer matching end months after matching sources, then use stable event fields including both coordinates before indices for remaining ties. Test both map orders with a shared URL and verify the rendered pages. Where the available fields cannot identify a unique copy, document the deterministic fallback.
- The staged-vs-head diff passed the reverse check. All 182 non-slow corner history and site tests passed. Additional checks used synthetic events only.
- Verdict: changes required

### Handoff, changed-corners-2, round 2

- Snapshot: /tmp/bsc-review/changed-corners-2-r2 (tree/ and staged-vs-head.diff).
- Tree: `6b75bcbd2ab201b1152e9f073ef3548696d546c6`
- CC-05: pairs at an equal distance now go by matching source, then matching end month, then
  each event's own place and fields (map copy, then listed change); the indices decide only
  between copies alike in every field, which give the same pages. The output sort adds
  longitude and source. Test:
  `test_a_full_tie_is_decided_by_the_changes_own_fields_not_their_order` (your shared-URL case
  in both orders, and an end-month tie).
- Checks: make lint, make typecheck; tests/test_corner_history.py and tests/test_site.py passed.
- Reviewer: bsc-reviewer. Sent 2026-12-17T19:37:43Z.

### Verdict, changed-corners-2, round 2

- CC-05 resolved. I ran the equal-distance cases through events.attach, merged and section with distinct sources, a shared source and different end months, and a shared source with identical dates. Both map orders produced identical HTML in all three cases. The south page showed no signal and the north page showed one. CC-01 through CC-04 remain resolved.
- When source and dates cannot distinguish equidistant copies, the coordinate tie-break makes the choice reproducible. It cannot establish the original event identity. The existing four-decimal deduplication still keeps the first listed entry for each place, month and label.
- The staged-vs-head diff passed the reverse check. All 183 non-slow corner history and site tests passed. Verification used synthetic events only. No open findings.
- Verdict: accepted

## Loop changed-corners-3 (limits: 3 rounds, 60 minutes from the first request)

### Handoff, changed-corners-3, round 1

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base commit: e0383e1. Snapshot: `/tmp/bsc-review/changed-corners-3-r1` (`staged.diff`, `tree/`).
- Tree: `30ce21c10a86280279dd0dbfe8f2fdf0a046471c`
- Purpose 1: the Cupertino, Oakland and Palo Alto change lists use kinds the timeline does
  not draw (`buffered_bike_lane`, `bike_boulevard`), and `events.load` refused the whole
  list, so their corner pages showed none of the changes. `events.drawn_kind` now maps a
  street change list's kind: one of `KINDS` as is, `ALIASES` (buffered lane as bike lane,
  bike boulevard as traffic calming), and any other as "other" with a logged warning. Timeline
  event files (`load_entries`) keep their strict check.
- Purpose 2: police file late, so a download's last months hold too few reports (Oakland's
  bike crashes on record ran at about a third of normal from April 2026). The changed-corners
  screen (#428, `rough_change.json`) now writes `records_through`, the last month the
  city's records are complete in. `corner_pages.complete_to` reads it (None when missing or
  malformed), and `corner_history.section`/`before_since` end the "since" count there,
  with a sentence saying so. `_low_since` leaves out low-count spans that begin after the
  cut, since those months are no longer counted.
- Checks: `make check` passed (2128 tests). New tests:
  `test_a_change_list_kind_the_timeline_does_not_draw_is_drawn_plain`,
  `test_counts_since_stop_where_the_records_are_complete`,
  `test_the_complete_month_comes_from_the_changed_corners_screen`.
- Settled: unknown kinds warn rather than fail for change lists only; the cut comes from
  #428's file and is skipped where a city has none.

### Verdict, changed-corners-3, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/changed-corners-3-r1 (tree 30ce21c10a86280279dd0dbfe8f2fdf0a046471c)
- CC-06 (confirmed, blocking) in site/corner_history.py:473–479,522–535,548. The new cutoff test's own three broadside crashes with through="2023-12" produce “Since (2.6 years): 1 bike crash” and then “3 of the 3 were broadside collisions (1 before the change, 2 since)”. The June 2024 crash still enters the second split despite the December 2023 cutoff. Apply the same cutoff to the before/since comparison in common, or omit that parenthetical split when it would include incomplete months. Keep full-history totals clearly distinguished and assert both sections in the test.
- CC-07 (confirmed, blocking) in site/corner_pages.py:38–41 and site/corner_history.py:163–166. complete_to accepts malformed records_through values "2023-00" and "2023-13". The page silently applies December 2022 and January 2024 respectively and changes the annual rate. Validate the calendar month as 01 through 12, returning None for invalid months as specified. Test both cases.
- The staged diff passed the reverse check. I exercised the staged helpers with synthetic inputs and stubbed map dependencies. Both aliases and the unknown string fallback worked. The snapshot's rough_change.py does not yet emit records_through, so I tested the consumer with simulated PR 428 output per the handoff. I did not run the full suite.
- Verdict: changes required

### Handoff, changed-corners-3, round 2

- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Snapshot: `/tmp/bsc-review/changed-corners-3-r2` (`staged.diff`, `tree/`).
- Tree: `0addd78febb80ce7891ae9e81d11e9a6cb4714ca`
- CC-06: `common` takes `through` and counts "since" only to it; `section` passes it.
  Test: the cut case now reads "(1 before the change, 1 since)", the uncut "(…, 2 since)".
- CC-07: `complete_to` accepts only months 01–12; "2023-00" and "2023-13" give None (tested).
- Checks: `make lint`, `make typecheck`; test_corner_history, test_timeline_events,
  test_site (255 passed).

### Verdict, changed-corners-3, round 2

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/changed-corners-3-r2 (tree 0addd78febb80ce7891ae9e81d11e9a6cb4714ca)
- CC-06 resolved. Both since counts included a December 2023 crash at the cutoff and excluded January 2024. Moving the cutoff to January or removing it counted both. The full timeline retained the later crash.
- CC-07 resolved. Of the 100 two-digit month values tested, complete_to accepted exactly 01 through 12.
- The staged diff passed the reverse check. I ran the cutoff regression and synthetic boundary probes in isolation with stubbed dependencies. The snapshot's rough_change.py still lacks the PR 428 producer field, so I simulated its output. I relied on the implementer's 255 passing tests for broader coverage. No open findings.
- Verdict: accepted

## Loop changed-corners-merge (bring #427 up to date for Geoff's merge word, 2026-12-18)

- Loop: `changed-corners-merge`, round 1 of at most 3, expires 2026-12-18T02:09Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: 9fb459a (accepted head). Merged in: the updated #423 (rough-change-test
  69cb519, which carries #418–#421 and main as merged into them and accepted in their
  own loops today) and the updated #426 (corner-history cbbaa8f, accepted in corner-history-3).
  Committed locally as f91e3a3, not pushed.
- Snapshot: `/tmp/bsc-review/changed-corners-merge-r1`: `merge.diff` (9fb459a to the merged head) and `over-423.diff`
  (the merged head against #423's branch: what #427 adds).
- Tree: `e34e29f33c0c039e2bd64b4f1b0bba90fa1c7b5d`
- Conflicts: `site/corner_pages.py` and `tests/test_site.py` (the same hunks as in corner-history-3: this branch's crash-history side kept, main's caution block merged in untouched); `plans/corner-arrival_review.md` and `plans/email-text_review.md` took main's final copies. The later merge of the updated #426 then brought in only its review record.
- Expected: `over-423.diff` holds only #427's own change as accepted.
- Please check: nothing from either side lost or reverted.
- Checks: `make check` passed on the merged tree.

### Verdict, changed-corners-merge, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/changed-corners-merge-r1 (tree e34e29f33c0c039e2bd64b4f1b0bba90fa1c7b5d)
- Both diffs reversed cleanly. I matched every merged blob and reconstructed the prior blobs or confirmed new files for all 25 paths in merge.diff and 9 in over-423.diff. Relative to #423 the nine paths cover #426 and #427. The corner-arrival and email-text records match #423. No conflict markers or lost edits found.
- The only production change to the accepted #427 corner page is the reporting caution. With a synthetic warning and history, pinned and unpinned pages each showed one warning and two matching map links. The site tests retain the warning assertions and the history link checks.
- All 287 tests across corner_history, timeline_events, site, reporting_caution and rough_change passed. I did not rerun the full suite. As previously noted, the records_through producer belongs to #428 and remains outside this snapshot.
- Verdict: accepted

## Loop changed-corners-with428 (#428 merged in, so #427 merges after it, 2026-12-18)

- Loop: `changed-corners-with428`, round 1 of at most 3, expires 2026-12-18T02:22Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: 7d7267a (accepted in changed-corners-merge) merged with origin/change-states
  85071d9 (#428, accepted in change-states-merge). #427 and #428 conflicted, so #427
  would not update cleanly once #428 is on main. Not yet committed.
- Snapshot: `/tmp/bsc-review/changed-corners-with428-r1`: `staged.diff` (the merge against 7d7267a: #428's change) and
  `over-428.diff` (the merged tree against #428's branch: what #427 adds).
- Tree: `6da4cebf826065859fda84242575dbc8ac6a659a`
- Conflict: `site/corner_pages.py` imports only: `changed` (#428) and
  `corner_history` (#427) both kept. The page body merged on its own: #428's
  change note above the caution block, #427's crash history below the ranks.
- Please check: nothing from either side lost; the corner page with both a change
  note (#428) and the crash history's change list (#427) reads sensibly and does not
  contradict itself.
- Checks: `make check` passed on the merged tree (2167 tests).

## Verdict, changed-corners-with428, round 1

- CC-08 (confirmed, blocking) — `site/corner_pages.py:224–232` now shows two incompatible “since” figures for the same change without explaining the difference. I passed the same synthetic months through `rough_change.study`, `changed.note` and the rendered corner page with the corner-history fixture. Use January 2015 through December 2024, one background bike crash each month, one corner crash each June 2016–2019 and four in May 2021, the month the protected lane was built. The top note says “0.63 before, 1.09 since” per year. “Changes here” says about 0.6 before and zero since. The apparent direction reverses. `checks/rough_change.py:109` includes May in the 44 months since, while `site/corner_history.py:412–417` excludes it from the 43 months since.
- Keep the ranking decision intact. On a combined page, distinguish the ranking window from the history window explicitly, or show the ranking status without repeating competing rates. Add a rendered-page regression with crashes in the change month and the same cutoff in both sections.
- Both imports are present. Both diffs reversed cleanly and I verified the merged and parent blob hashes for all paths. No lost edits or conflict markers found. All 665 tests across eight targeted files passed. The synthetic combined-page check exposed the discrepancy.
- Verdict: changes required

## Handoff, changed-corners-with428, round 2

- Reviewer: bsc-reviewer. Snapshot: `/tmp/bsc-review/changed-corners-with428-r2` (same two diffs as round 1, now with the fix).
- Tree: `a7714dbe82bb3e951e823f084d3c7303046587c3`
- CC-08: `changed.note(row, rates=False)` gives the standing without the ranking's
  rates or earlier-change rates. A corner page uses it whenever the crash history
  section is shown (the history counts without the change month; the ranking counts
  it as since), and the full note, figures included, when there is no history. Crash
  map pop-ups, the city page and reports keep the full note.
- Tests: `test_a_note_without_rates_keeps_the_standing_but_says_no_figures`
  (test_changed_marks.py) and a CC-08 case in
  `test_a_corner_page_opens_the_map_where_either_list_pins_it` (test_site.py).
- Checks: `make lint`, `make typecheck`, and test_changed_marks, test_site,
  test_corner_history, test_past_changes (212) pass.

## Verdict, changed-corners-with428, round 2

- CC-08 remains open (confirmed, blocking) — `report/changed.py:110–121` and `site/corner_pages.py:224–227`. The original May 2021 case passes, and pages without history retain full rates. But the brief watching note still says “Fewer so far” even when the only rates on the page rise.
- I rendered an August 2022 protected lane with the same January 2015–December 2024 window and one background bike crash every month. Use corner months `list(range(180, 271, 5)) + list(range(272, 300, 5))` since January 2000. The ranking counts 19 in 91 months then 6 in 29 (2.51 → 2.48 a year). History omits August, giving 6 in 28 months. The combined page says “Fewer so far, but too few crashes to tell” above “about 2.5 a year” before and “about 2.6 a year” since.
- For a brief watching note, retain the dated change and off-list status but omit the direction, or explicitly distinguish the ranking window. Update the brief-note test that currently requires “Fewer so far” and cover this rendered case. Keep the ranking and full note intact.
- Both diffs reversed cleanly. All 666 targeted tests passed across eight files.
- Verdict: changes required

## Handoff, changed-corners-with428, round 3

- Reviewer: bsc-reviewer. Snapshot: `/tmp/bsc-review/changed-corners-with428-r3`.
- Tree: `23b79134249fa042c22b4bf4ee33fa060f858ec9`
- CC-08: the brief note now says no direction at all: "Changed, still watching:
  <change, month>. Off the ranked list for now; not called fixed." (with "Too soon to
  tell; check again from ..." for a too-soon change), or "Changed: <change, month>."
  No rates, no earlier-change rates, no "Fewer"/"Lower share". The full note is
  unchanged elsewhere.
- Tests: the brief-note test now requires no direction (count and share cities, too
  soon); test_site renders your August 2022 watching case with history and checks no
  "Fewer so far" and no ranking rate.
- Checks: `make lint`, `make typecheck`, test_changed_marks, test_site,
  test_corner_history, test_past_changes (212) pass.

## Verdict, changed-corners-with428, round 3

- CC-08 resolved. I reran both examples from study through the rendered page. The May 2021 history shows zero since without a competing 1.09 annual rate. The August 2022 history shows 2.5 rising to 2.6 a year while the note gives the watching status without claiming a decline.
- Across 12 synthetic pages covering both measurement methods, three ranking cases and history present or absent, the brief notes preserved the applicable status and follow-up date. Pages without history retained the full notes. The change note preceded the reporting caution.
- Both diffs passed the reverse check. All 666 targeted tests across eight files passed. No open findings.
- Verdict: accepted

## Loop changed-corners-main (the updated #428 merged in, 2026-12-18)

- Loop: `changed-corners-main`, round 1 of at most 3, expires 2026-12-18T03:21Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer-2.
- Base: 140f01e (accepted in changed-corners-with428 round 3) merged with
  change-states 6626c0c (#428 with main after #423 and #426 merged in, and the CC-08
  fix ported; under review as change-states-main). Not yet committed.
- Snapshot: `/tmp/bsc-review/changed-corners-main-r1`: `staged.diff` (the merge against 140f01e) and `over-428.diff`
  (the merged tree against 6626c0c: what #427 adds).
- Tree: `82d4559517365d826665e80ef781aece57c40d3e`
- Conflicts: `site/corner_history.py`, `tests/test_corner_history.py` (add/add with
  main's #426 copy, which this branch extends) and `site/corner_pages.py`: this
  branch's side, with #428's CC-08 comment wording. `over-428.diff` holds only #427's
  own additions (listed changes, complete-to month, events, their tests, this record).
- Checks: `make check` passed on the merged tree (2168 tests).

## Verdict, changed-corners-main, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/changed-corners-main-r1 (tree 82d4559517365d826665e80ef781aece57c40d3e)
- Both diffs passed the reverse check. I verified the merged and parent blob hashes or prior absence for all four incoming paths and six paths relative to #428. The only source change from accepted #427 is the CC-08 comment in corner_pages.py. The history module and its tests are unchanged from #427, and #428's brief-note logic remains intact. No lost edits or conflict markers found.
- A synthetic page using #428's filename and month formatter with a mocked JSON read counted December 2023 and excluded January 2024 in both since counts at a December cutoff. The brief note preceded the caution with history, and the full note returned without history.
- All 308 targeted tests across rough_change, changed_marks, corner_history, timeline_events, site and reporting_caution passed. I did not repeat the full suite. No open findings.
- Verdict: accepted

## Loop changed-corners-final (main merged in after #428 merged, 2026-12-18)

- Loop: `changed-corners-final`, round 1 of at most 3, expires 2026-12-18T03:37Z
- Implementer: bsc-implementer-3 (pane wF:p9). Reviewer: bsc-reviewer.
- Base: c9676c2 (accepted in changed-corners-main). Merged #428's final head d550a38
  (its tree is main's exactly; brought in only #428's review record), then origin/main
  (staged): `corner_pages.py` conflicted from the squash and took this branch's side,
  which already held d550a38's. The merged tree equals the previous commit's.
- Snapshot: `/tmp/bsc-review/changed-corners-final-r1`: `since-accepted.diff` (c9676c2 to the merged tree: only
  `plans/change-states_review.md`) and `over-main.diff` (what #427 adds to main).
- Tree: `3219b34c08f36c6d2b72d5653aecd415274ded2d`
- Checks: `make check` passed on the merged tree (2168 tests).

## Verdict, changed-corners-final, round 1

- Confirmed that only PR 428’s review record changed from accepted c9676c2. Both diffs reversed cleanly. I verified the merged and parent blob hashes or prior absence for all seven paths. The corner_pages.py resolution keeps main’s CC-08 note selection and PR 427’s change list and cutoff handling. No lost edits or conflict markers found.
- With a synthetic December 2023 cutoff, both history comparisons included December and excluded January 2024. The brief note preceded the caution, both map links agreed and the full note returned without history.
- All 308 targeted tests across six files passed. I did not rerun the full suite. No open findings.
- Verdict: accepted
