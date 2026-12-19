# Review: cleared-pages

## Current state

- Status: complete. Loop `cleared-pages-1` was accepted in round 1 (commit 4aa1f82). Loop `cleared-pages-2` was accepted in round 3 (follow-up commit).
- Next action: push the follow-up to PR #451; no merge until Geoff says
- Base commit: `4aa1f82a528d0bde3df7c7b74e2c8aacb8b7f356`; last snapshot: `/tmp/bsc-review/cleared-pages-2-r3/` (deleted)
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `cleared-pages-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-cleared-pages`
- Reviewer (every round of the loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T06:55Z` (request sent about 05:55Z)

## Handoff, round 1

- Tree: `5d448d0b558394af97868a923433e9092b6f9916`
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. **Cleared corners have no list page** (`site/corner_pages.py` `listed`). A
     stand-out corner whose changed-corner state is `cleared` (past its 4
     watching years, its record since not standing out) is skipped in both the
     strong and the weak branch, as `changed.split` drops it from the crash
     map. It gets no `stands_out` sentence, so no page reads "Unlikely to be
     chance alone" for it. If its page was published (`site/published_corners`),
     `kept()` gives it the kept page ("no longer on the city's lists", no rank,
     no change note for a cleared corner). A watching corner is unchanged:
     page, no number, "still watching" note. Real case: the Los Altos page for
     Foothill Expressway / West Edith Avenue (also 2 in Berkeley and 1 in
     Cupertino in the published build).
  2. **Layers ticks carry across views** (`report/movement_map.html`, new
     `tick`). A layer ticked or unticked in one view's Layers menu or key is
     ticked or unticked in every other view, except the view that layer leads
     (a view never marks its own layer). Each view still opens with its own
     defaults (`MKDEF`), and `marks=` in the address still sets the opening
     view only. Before this, ticking "Risky intersections" over the crashes and
     then switching to the stand-out view dropped the squares. That is the
     likely cause of Geoff's report ("I see Foothill/Edith … when I enable
     unusual corners but not in the unusual corners view"): the corner is
     risky #6, and it is not a stand-out corner on any build.
  3. **Change line for a changed risky corner** (`report/changed.py` `split`,
     `report/__main__.py`, map). `split` takes the risky markers (`ranked`).
     For each risky corner whose state is `watching` or `cleared`, it writes a
     `CHANGED` row with `s: "risky"` and `t: "Changed: <what>, <Month YYYY>."`,
     also when the city has no stand-out list. On the map, `rkCh`/`rkLine` add
     that line to the risky pop-up (`riskPop`: the risk view's circle and the
     overlay square) and to the crash/site pop-up's risk line (`modelSays`).
     `chBy` (stand-out ticks and notes) and `CHW` (grey rings, "still
     watching" count) ignore `risky` rows, so nothing new is ringed or counted.
- Changed areas and affected producers and consumers:
  - `CHANGED` is produced only by `report/__main__.py` → `movement.build`.
    Its only consumer is the map script. No Python reader of the map reads
    `CHANGED` (grep: only `movement.py:973`).
  - `corner_pages.listed` feeds `pages`, `href`/`link` (city page links),
    `weak_pages` and `kept`.
- Pattern inventory: every `changed.UNLISTED` / `"cleared"` use in
  `corner_pages.py`: `listed` (fixed, both branches); `_paged_before` (cleared
  rows still count as visited, not numbered, so the cut is unchanged);
  `weak_pages` (now sees no cleared corner, docstring still true); `kept`
  (cleared → no change note, already so).
  Not changed here, and listed in the investigation as separate deciders:
  `build.unusual`, `_listed`, `road_note`, `facts.py`, the walkbike export.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree above | 2248 passed, coverage 93.09%, lint and mypy clean | none | bsc-implementer-3 |
  | `pytest tests/test_site.py -k cleared_corner` with `corner_pages.py` from main | | fails as expected (Elm listed with no number) | | bsc-implementer-3 |

- Browser checks (AGENTS.md, before round 1). I took the published Los Altos
  map (`output/site_main_2026-12-19-ff51d0d/los-altos/crash-map.html`),
  swapped the main template's changed lines for the branch's, and added the
  branch's `split` risky rows from the folder's `rough_change.json`. I ran it
  in headless Chrome inside a temporary folder (nothing left behind) and
  saw:
  - **Phone width (390 px) and 1200 px:** over the crashes, clicking the
    Layers "Risky intersections" checkbox gives `marked` = changed, risk,
    unusual, with a blue square at Foothill / W Edith. Clicking the Unusual tab
    keeps risk (changed, risk), and the square stays; at 390 px the stand-out
    view shows the numbered circles with the risky squares over them. The
    Risky tab has no risk in its own marks. The square's pop-up has "Changed:
    County signal upgrade, scheduled to finish Mar 2021, March 2021."
  - **Print preview** (`hospital.pdf.print_url`): `?view=unusual&marks=risk,changed`
    prints 2 pages, with "Also show: Risky intersections … / Changed corners,
    still watching (1)" in the key and squares on the map. The crashes view
    with `marks=risk,unusual,changed` prints 4 pages. The layout looks normal.
  - **Shared links:** `?view=risk&corner=37.38133,-122.12127` opens the risk
    view with that corner's pop-up, change line included. A crash link
    (`?crash=<a crash at that corner>`, 390 px, zoom 18) opens the crash's
    pop-up with the default marks. With `&marks=risk,unusual,changed` it
    also draws the square, and the square's pop-up has the change line.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | cleared strong stand-out → no list corner, kept page if published | `test_site.py::test_a_cleared_corner_is_on_no_list_and_its_published_page_is_a_kept_one` | caught (fails on main) | |
  | cleared weak stand-out → no page; published → kept page, no "too few"/"chance"/"Changed" | `test_few_crashes.py::test_a_weak_corner_watched_keeps_its_page_and_a_cleared_one_is_on_no_list` | caught | replaces the FW-01 test that expected a cleared weak corner to keep a list page |
  | cleared weak school-heavy corner → no page | `test_school_kept.py::test_a_school_heavy_weak_corner_left_out_keeps_its_page_rules` | caught | expectation changed for `cleared` only |
  | watching weak corner keeps page and note | same two tests | exercised | unchanged behaviour |
  | tick carries to other views, never to the view it leads | `test_movement_page.py::test_a_layer_ticked_in_one_view_is_ticked_in_the_others` | caught | |
  | risky watching/cleared → `risky` row; noted → none; no stand-outs → still rows; no rows → none | `test_changed_marks.py::test_a_watched_or_cleared_corner_on_the_risky_list_gets_its_change_line` | caught | |
  | risky row → line in `riskPop` and `modelSays`, not elsewhere; no grey ring, not in CHW | `test_movement_page.py::test_a_changed_corner_on_the_risky_list_says_what_was_changed` | caught | |

- Settled decisions (do not re-report):
  - The risky list is the model's, and a change takes no corner off it. It
    only gains the dated "Changed: …" line, with no "still watching" wording
    (that text says "Off the ranked list for now", which would be wrong on the
    risky list).
  - `marks=` in an address still applies to the opening view only.
  - A cleared corner that was never published gets no page at all.
- Known limitations and out of scope:
  - The line repeats the date when the label already has one ("… scheduled
    to finish Mar 2021, March 2021."). `changed._what` adds the month to the
    `rough_change.json` label, which is the changes list's `map_label`. The
    stand-out notes have the same pattern. Left as it is.
  - Corner page "Dec 2020": the page's "Changes here" list comes from
    `events.from_changes`, whose documented rule is that a change starts at
    its `from` month (start of work), here `from: 2020-12`. The watch rule
    uses `month` (2021-03). This is by design, not a display bug, so it is not
    changed here.
  - The walkbike route maps' own stand-out arrays, and the other separate
    deciders (`build.unusual`, `facts.py`, …), are out of scope.

## Review, round 1

### Verdict, cleared-pages-1, round 1

- Reviewer: bsc-reviewer-2
- Tree: 5d448d0b558394af97868a923433e9092b6f9916
- No open findings. Cleared stand-outs lose their stand-out text and number. In synthetic strong and weak cases where the same corner also ranked sixth on the risky list, its risky page kept that rank and only the risk explanation. The published-page tests cover retention after a corner leaves both lists.
- I passed overlapping risky and stand-out corners through changed.split and the map script. A watched corner counted once and a cleared corner counted zero times in the watching layer. Both risky notes escaped the label and showed the date. Opening the risk view with marks=none left the crashes view defaults intact. Ticking risk there carried to the unusual view and left the risk view free of its own overlay.
- The staged diff reversed cleanly. All 547 tests across changed_marks, few_crashes, movement_page, school_kept and site passed. I used synthetic inputs and the Node browser fixture. I did not repeat the implementer's phone, print or live-map checks.
- Verdict: accepted

## Loop cleared-pages-2

- Loop ID and round: `cleared-pages-2`, round 1 of at most 3 (a follow-up commit on top of 4aa1f82, the change loop `cleared-pages-1` accepted)
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-cleared-pages`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-19T07:34Z` (request sent about 06:34Z)

### Handoff, cleared-pages-2 round 1

- Base commit: `4aa1f82a528d0bde3df7c7b74e2c8aacb8b7f356`
- Snapshot: `/tmp/bsc-review/cleared-pages-2-r1/` (`staged.diff`, `tree/`)
- Tree: `c71a6735400aa1892a7657d306526d1b2c1da3a6`
- Tier: Standard
- Intended behavior and acceptance criteria:
  1. **A kept page's lead is true for its corner** (`site/corner_pages.py`, new
     `on_map` and `_still_listed`). A corner page kept after its corner left
     the city page's lists said "it is not listed as a risky intersection, or
     as having more crashes than similar intersections". But the city page
     shows only the first few of each list, and the crash map lists more: its
     risky intersections (`RANKED`, top 20) and all its stand-out corners
     (`UNUSUAL.c`, read with `build._map_unusual`). `on_map` finds the corner
     in each by position (within `build.SAME_CORNER`) and gives its number and
     the list's length. The lead then names each crash-map list that still
     holds the corner, with "#N of the T", and says it is not on the stand-out
     list when that is so. It keeps the old "neither" sentence only when the
     corner is on neither list, or the city has no crash map. In the
     published build, all 46 kept pages had the false sentence: 14 were still
     on the risky map list, 31 on the stand-out map list, 1 on both. The 4
     pages this branch newly keeps: 3 are on the risky list; 1 is on neither
     and keeps the sentence, truly.
  2. **The change line does not repeat the date** (`report/changed.py`, new
     `DATED`/`dated`; `_what` and `site/city_report.py` `_changed_what` use
     it). A label that names a year (19xx/20xx) is shown alone. Any other
     label gets ", <Month YYYY>" as before. Only 2 configured labels name a
     year. The test case is made up: "Signal upgrade, scheduled to finish Mar
     2021". Before, it read "..., scheduled to finish Mar 2021, March 2021."
     in the risky pop-up line, on the corner pages and in the stand-out notes.
  3. **A change with a start of work shows as a span** (`report/events.py`
     `from_changes`). When `from` is earlier than `month` and there is no
     `likely_done_by`, the event gets `until = month`. The corner page's
     "Changes here" then reads "Dec 2020–Mar 2021: ..." rather than "Dec
     2020: ...", which looked like the end of the work. The map's timeline
     draws the span. The rule that the event starts at `from` is unchanged.
     `likely_done_by` still wins as the end.
- Checks run: `make format` on all touched files; `make check` passed (lint,
  mypy, 2251 tests passed, coverage 93.09%). New tests:
  `tests/test_site.py::test_a_kept_page_says_which_crash_map_list_still_holds_its_corner`
  (neither / risky #6 of 20 / stand-out / both / no map),
  `tests/test_changed_marks.py::test_a_label_that_names_a_year_is_not_dated_again`,
  `tests/test_timeline_events.py::test_a_confirmed_change_with_a_start_of_work_runs_to_its_month`.
- Browser checks (one local city rebuilt with this branch, and the site built
  from it): the corner page at 390 px reads "...no longer among those listed
  on <city>'s page, and it is not listed as having more crashes than similar
  intersections. On the crash map it is still #6 of the 20 risky
  intersections." "Changes here" shows the span; the page prints on 2 pages
  with both. The map at 1200 and 390 px: the risky pop-up line shows the
  label once with no repeated date. The Layers ticks carry across views as in
  round 1. A shared corner link opens the risk view and the pop-up. A shared
  crash link opens the crash pop-up, with and without `marks=`. Print preview
  of the stand-out view and of the crashes view keeps the key entries. Across
  the rebuilt site, one kept page still has the "neither" sentence, and its
  corner is on neither list.
- Settled decisions:
  - The lead names the crash map's lists, since the city page shows only the
    first few. A kept page does not tell the reader the rank's meaning beyond
    "#N of the T".
  - `dated` treats any 19xx/20xx year in the label as a date. Month-name
    matching was dropped: it matched "Marsh", "Mayfield", "Decorative".
  - The timeline event's label is config text and is not rewritten; it can
    still name the end month next to the span ("Dec 2020–Mar 2021: ...,
    scheduled to finish Mar 2021").
- Known limitations and out of scope: rebuilding and republishing the other
  cities' pages. The live pages keep the false sentence until the next
  publish, which Geoff decides.

## Verdict, cleared-pages-2, round 1

- Tree: c71a6735400aa1892a7657d306526d1b2c1da3a6
- Verified the tree and reverse-checked the staged diff. All 270 tests across test_site, test_corner_history, test_changed_marks and test_timeline_events passed. Synthetic checks confirmed that both note renderers date each change once, report HTML escapes the label, and the event uses the scheduled month unless likely_done_by supplies the end.
- CP2-01 (confirmed, blocking), src/bike_safety_ca/site/corner_pages.py:381–387. on_map stops at the first row inside SAME_CORNER, so a kept page can claim another intersection’s rank. In a synthetic Exampleton map, put Other Street / Main Street at (37.05008, -122.05) as #6 and Pine Street / Main Street at (37.05, -122.05) as #7 in RANKED and UNUSUAL.c. Pine’s lead says #6 of 7 on both lists even though #7 matches exactly. Removing Pine from both lists still gives it Other Street’s #6 on both. Match the corner’s identity in each list, prefer the exact position, and avoid assigning a nearby different corner’s rank when the target is absent. Test both cases with the map entries in rank order and retain the existing small rounding tolerance.
- Verdict: changes required

### Handoff, cleared-pages-2 round 2

- Snapshot: `/tmp/bsc-review/cleared-pages-2-r2/` (`staged.diff`, `tree/`)
- Tree: `555c5e7364ea8463e4dc4d9d551c00bdcb6a57fc`
- Reviewer: `bsc-reviewer` (lock retaken for round 2)
- CP2-01, fixed (confirmed with your case). `on_map(city, lat, lon, name=None)`:
  - It collects every entry in a list within `SAME_CORNER` and takes the
    nearest, not the first.
  - When the kept corner's name is given, as `_still_listed` now does, it
    skips any entry named for another corner. A corner gone from a list
    therefore never takes a close neighbour's number there.
  - The existing tolerance is kept.
  - In the published build, all 53 position matches between corner pages and
    the map lists carry the same name, so the name check drops no true match.
- New test:
  `tests/test_site.py::test_a_kept_page_never_takes_a_close_neighbours_number`.
  It uses your Exampleton case, in rank order, on both lists:
  - Pine gets #7 and Other gets #6;
  - with no name, the nearest entry is taken (#7);
  - with Pine removed, Pine gets nothing.
- Checks run: `make lint` and `make typecheck` passed. Test files passed (294):
  - `tests/test_site.py`
  - `tests/test_corner_history.py`
  - `tests/test_changed_marks.py`
  - `tests/test_timeline_events.py`
  - `tests/test_few_crashes.py`
  - `tests/test_school_kept.py`
- Real-city spot check: the risky-list corner still finds #6 of 20 under its
  own name, and nothing under a wrong name.

## Verdict, cleared-pages-2, round 2

- Tree: 555c5e7364ea8463e4dc4d9d551c00bdcb6a57fc
- Verified the tree and reverse-checked the staged diff. All 294 focused tests passed. The original different-name and exact-match cases now pass.
- CP2-01 (confirmed, still blocking), site/corner_pages.py:386–396. A kept page still takes a nearby corner’s rank when the two have the same name and only one is on that list. I used `_kept_town` with two Pine Street / Main Street rows at longitude -122.05, risky #6 at latitude 37.05008 and #7 at 37.05. Give rows 1–6 chance 0.96, row 7 chance 0.65, and all backgrounds 0.2. Using ranking.markers and ranking.standouts to generate the map lists, only #6 of the pair stands out. The generated page for pine-street-main-street-e04a88 (#7) correctly reports risky #7 but falsely claims stand-out #6 of 6. The ranking already distinguishes the two by place. For shared names require the correct place tag or match the map entry to its nearest unique ranking row before assigning its rank. Cover this case with the actual two lists, retaining tolerance for a uniquely identifiable corner.
- Verdict: changes required

### Handoff, cleared-pages-2 round 3

- Snapshot: `/tmp/bsc-review/cleared-pages-2-r3/` (`staged.diff`, `tree/`)
- Tree: `5f548612d1daa017b9bc253fc90dedde9a715954`
- Reviewer: `bsc-reviewer` (lock retaken for round 3, the last of the loop)
- CP2-01 (same name), fixed. `on_map` now tells close corners apart by
  place, not only by name.
  - An entry within `SAME_CORNER` is the corner's only if no other corner of
    the city's ranking is nearer to it. `_places` reads the ranking's
    positions, rounded to the 6 places the map and the pages keep, and only
    once some entry is in tolerance.
  - A margin of 2e-6 degrees (about 0.2 m) allows for rounding.
  - The name check stays.
  - With no ranking file, the rule falls back to the first entry in
    tolerance.
- Your case, now:
  - the #7 Pine page gets risky #7 and nothing on the stand-out list, when
    only its same-named neighbour (#6, about 9 m away) stands out;
  - with both standing out, each gets its own number;
  - a Pine gone from both lists gets nothing.
- Test: `tests/test_site.py::test_a_kept_page_never_takes_a_close_neighbours_number`.
  - It covers a neighbour with another name and one with the same name.
  - The ranking CSV holds both rows.
  - The map lists are in rank order: stand-outs [6, 7] and [6] only, with
    and without the name, and Pine absent.
  - The first kept-page test gained a folder for its stand-in city, which has
    no ranking file.
- Checks run: `make lint` and `make typecheck` passed. The same 6 test files
  passed (294).
- Real-city spot check: the 3 kept pages in one city still give their
  numbers (#6 risky; #6 and #8 stand-out).

## Verdict, cleared-pages-2, round 3

- Tree: 5f548612d1daa017b9bc253fc90dedde9a715954
- CP2-01 resolved. I generated synthetic ranking and map entries with two corners about nine metres apart and checked the rendered Pine page in eight cases. With either the same or different street names, Pine showed its own #7 on both lists, either list alone, or neither, according to membership. It never inherited the neighbour’s #6.
- Verified the snapshot tree and reverse-checked the staged diff. All 294 tests in the six focused files passed. No open findings. I did not repeat the live-city or browser checks.
- Verdict: accepted
