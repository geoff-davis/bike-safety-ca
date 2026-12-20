# Review: report-2crash

## Current state

- Status: accepted (loop `report-2crash-3`, round 3)
- Next action: commit and push to #474 (no merge until Geoff says)
- Base commit: `d79a34b` (PR #474 head); snapshot: `/tmp/bsc-review/report-2crash-l3-r3/`
- Open findings: none (R2C-07 to R2C-10 resolved)
- Decisions needed from the user: none

## Loop

- Loop 1 (`report-2crash-1`) ended at round 3 with R2C-05 open. Loop 2
  (`report-2crash-2`) used its three rounds and was accepted in round 3
  (commit `d79a34b`). Loop 3 is a new loop for new work under Geoff's
  standing yes (2026-12-18) for Codex loops on report and 2-crash work,
  relayed by his coordinator on 2026-12-20. Merges and publishing still ask.
- Loop ID and round: `report-2crash-3`, round 3 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-report-2crash`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-20T19:05Z`
- Loop 1's sections follow; loop 2's start at "Loop 2, handoff, round 1",
  loop 3's at "Loop 3, handoff, round 1".

## Handoff, round 1

- Tree: `f33684c3f99f667c153eb32a0308ee26b9c73c36`
- Tier: Standard
- Intended behavior and acceptance criteria (Geoff's decision, 2026-12-20,
  "match the site's order"):
  - The city reports (staff full report, two-page briefing, residents'
    report, findings deck) no longer keep a separate "Places to watch" list of
    2-crash stand-out corners. Those corners join the numbered places in the
    site's order (`corner_states.ORDER`): strong corners by extra crashes, then
    2-crash corners on busy school routes (a `school` count), then the other
    2-crash corners; within each, serious first, then students, then extra
    crashes. Report order equals site order, a corridor taking its best
    corner's position.
  - Each 2-crash place says "Only 2 crashes: too few to be sure." and, where
    one was, "One was serious." on its card (full report and briefing, where
    the briefing never cuts it), its deck slide and tag, and its row of the
    residents' `corner-counts.csv` (new `caveat` column). In a corridor that
    mixes them, each 2-crash corner is named with its caveat and the chance
    words are said only for the others.
  - The opening says how many listed intersections rest on so few crashes
    ("8 of the 10 intersections had only 2 bike crashes each: too few to be
    sure. They are listed after the others."; the second sentence only where
    true). Totals and the "similar intersections would usually have" figure
    still cover every listed place.
  - Caps unchanged: 25 places in the full report, 10 in the briefing (one
    `choose` list cut with `_places_cut`). Briefings still print on two pages.
  - The places-to-watch section, its W1-W5 band-map marks (`REPORT_MARKS`),
    its fill part, step texts (`watch_recheck`, `watch_visit`), `ROOM`,
    `WATCH`, `WATCH_ORDER`/`ORDER["watch"]`, and facts keys `watch`,
    `watch_rule`, `watch_order` are gone. One new step, `few_recheck`, for a
    place whose every corner rests on too few crashes (in place of the
    safety-study step for such a place). The intro's order paragraph, the
    limits' chance bullet and the facts' `rule` say where 2-crash places go.
    The left-out line names the stronger corners left out and counts the
    2-crash ones ("N more intersections with only 2 bike crashes or fewer, too
    few to be sure, ranked below them. The site's list names them.").
  - A changed 2-crash corner still watched leaves the list like any watched
    corner and is named under "Changed, still watching" with its caveat.
- Changed areas and affected producers and consumers: `actions/facts.py`
  (choose, steps, facts), `report/corner_states.py` (ORDER, new
  `listing_key` shared by `_listing` and `facts.choose`),
  `site/city_report.py`, `site/advocate_report.py`, `site/findings_deck.py`,
  `site/build.py` (`report_marks`; a comment), `site/style.css` (dead
  `ol.watch` rules), docs (`docs/guide.md`, `docs/changed_corners.md`),
  comments in `model/crash_history.py` and `actions/facilities.py`.
- Pattern inventory: every reader of `watch`, `watch_rule`, `watch_order`,
  `ROOM`, `WATCH` in `site/` and `actions/facts.py` was removed or switched to
  entries. Left on purpose: the narrative writer tooling (`actions/narrative*.py`,
  `narrative_prompt.md`, `report_edits.py`, `plan_items.py`) reads `watch`
  with `.get(..., [])`; the writer is off (`report_edits.WRITER = False`), so
  nothing there reaches a page. A stale comment in
  `report/movement_map.html` ("W1" and on) is left so the crash-map file is
  untouched.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` (lint, mypy, tests not slow) | staged tree above | 2314 passed, coverage 93.18% | slow tests | implementer |
  | full site build with `--reports` for all 22 cities, then PDFs | staged tree above | built; all 10 briefings 2 pages (pdfinfo); no "to watch" in any PDF text | | implementer |
  | per-city before/after of the numbered places (main vs branch) | same | report order monotone in site numbers in all 10 report cities | | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | weak corners after strong; school route, serious, students, extra | `test_few_crash_corners_follow_the_others_by_school_routes`, `test_a_serious_two_crash_corner_is_listed_with_the_weak_and_says_so`, `test_the_reports_and_the_site_order_the_few_crash_corners_alike` | caught | report order == `States.listing()` |
  | strong corners fill the cap: weak left out, marked weak, counted | `test_the_stronger_corners_come_first_when_the_list_is_full`, `test_the_report_names_only_the_stronger_corners_left_out` | caught | |
  | caveat on card survives every briefing cut | `test_the_too_few_caveat_stays_on_its_card_whatever_the_briefing_cuts` | caught | |
  | caveat + serious in both reports | `test_a_few_crash_place_says_its_serious_crash_in_both_reports` | caught | |
  | CSV caveat column | residents' test in `test_actions.py` | caught | |
  | opening's few count, "listed after" only where true | `test_city_summary.py` | caught | |
  | few_recheck replaces safety_study for all-few places | `test_next_steps_cover_route_findings_few_crash_places_and_riskiest_corners` | caught | |
  | watched weak corner -> Changed, still watching with caveat | `test_a_changed_few_crash_corner_still_watched_is_named_with_its_caveat` | caught | |
  | no W marks in REPORT_MARKS | `test_the_report_map_numbers_only_the_reports_places` | caught | |

- Expected values changed, and why (tests use made-up data): the fixture's
  2-crash corner (Ash / Birch) is now place 4 rather than place to watch 1,
  so patterns count "of the 6 intersections" (was 5), route findings say "At
  place 4." (was "At place to watch 1."), the plan summary no longer counts
  places to watch, and the briefing fill test's room drops from 7 to 4 because
  the 3 units the watch part took are gone (same parts kept). `test_plan_check`
  drops the listed 2-crash corner from its entries to keep checking a
  top-tier plan item at a stand-out corner the report leaves out. Tests of
  the removed watch list (its order, cap, ROOM, badge, students line, W marks,
  `_watch_change`) were removed or rewritten for the new behaviour.
- Settled decisions (do not re-report): a place resting only on too few
  crashes gets "look at it again when new crash records arrive" in place of
  the safety-study step; 2-crash corners left out by the cap are counted, not
  named; no students figure added to cards; the narrative tooling stays as
  is while the writer is off; no new category replaces places to watch (none
  qualifies: the old list held only 2-crash stand-outs).
- Known limitations and out of scope: the city page's own table (site, not
  reports) is unchanged; Berkeley, Oakland and San Francisco already list 25
  strong places, so their 2-crash corners stay counted under the list.

## Verdict, report-2crash-1, round 1

- Tree: f33684c3f99f667c153eb32a0308ee26b9c73c36
- R2C-01 (confirmed, blocking) — `src/bike_safety_ca/actions/facts.py:1785–1796`. I set all three Main Street corners in the synthetic town to two crashes, 0.1 typical and 0.99 chance above background. The resulting corridor gets both `corridor_study` (ask for a safety study of the whole street) and `few_recheck`. The settled rule replaces the safety study when every corner has too few crashes. Exclude all-few corridors from the study step, retaining it for mixed corridors and preserving independent serious-crash and school steps.
- R2C-02 (confirmed, blocking) — `src/bike_safety_ca/site/city_report.py:344–358` and `actions/facts.py:2283–2290`. The reports and facts say a serious or fatal crash “does not move it up” for the whole list. For two non-school two-crash corners, a serious crash moves the lower-ranked one ahead under `few_key`. The next sentence about serious crashes coming first contradicts the blanket rule. Scope the extra-crashes-only rule to stronger corners and describe the two-crash ordering consistently in both outputs.
- R2C-03 (confirmed, blocking) — `src/bike_safety_ca/site/findings_deck.py:178–189`. With only Pine Street reduced to two crashes in the synthetic Main Street corridor, the deck tags all of Main Street “Too few crashes to be sure” even though Elm and Oak have stronger evidence. The tag also omits the count and serious-crash qualifier for a two-crash intersection. Places after the first three get no individual slide to supply those details. Distinguish mixed groups and identify the affected corners, counts and serious outcomes on the list slides. Check a serious two-crash place beyond slide coverage.
- R2C-04 (confirmed, blocking) — `src/bike_safety_ca/site/city_report.py:534–544,669`. The new mixed-corridor chance sentence interpolates cross streets as raw HTML in the full and residents' reports. In the mixed example, renaming Elm to `A <West>` produced literal `At A <West> and Oak Street` in the HTML, losing the qualifier when rendered. Escape the plain text returned by `_chance` at the HTML boundary, as `_sure` does in the briefing.
- The reverse diff check and 432 focused tests passed. I used synthetic report fixtures for the additional cases and did not repeat the ten-city builds.
- Verdict: changes required

## Handoff, round 2

- Tree: `a75318bc9155b89bd81396519c60d4535b9e44f2`
- R2C-01 (fixed): `facts.steps` gives `corridor_study` only to a group that
  is not all on too few crashes (`_few_entry`); an all-few group gets
  `few_recheck` alone; a mixed group keeps the street study and gets no
  `few_recheck`. The serious-crash and school steps are unchanged.
- R2C-02 (fixed): with any few-crash place listed, `city_report.order` says
  "Among those with more than 2 bike crashes, a serious or fatal crash is said
  at its place but does not move it up", then the 2-crash order (school route,
  serious, students, extra). With none, the sentence is as before. The facts'
  `rule` says the same: the extra-crashes rule for the others, then "Among
  those, ones on estimated busy school routes come first; then, in each group,
  ones with a serious or fatal crash, then ... students ..., then ... extra
  bike crashes." The residents' report and the briefing take `order()`.
- R2C-03 (fixed): the deck's list tag is `findings_deck._few_tag`: one
  intersection gives its card's words, count and serious crash ("Only 2
  crashes: too few to be sure · One was serious"); a mixed group "1 of its 3
  intersections: too few crashes to be sure"; an all-few group "Each
  intersection: too few crashes to be sure". The few tag may wrap
  (`.tag.few{white-space:normal;max-width:15cqw;text-align:right}`). Looked
  at on the Los Altos places slide (1280x720): ten rows, places 3 and 8 (past
  the deck's three place slides) carry their serious crash; legible, the
  longest tag on three short lines.
- R2C-04 (fixed): `_figures` escapes both `few_line` and `_chance` text at the
  HTML boundary (`e(x)` for each), as `_sure` does in the briefing.
- New test: `test_a_group_mixing_few_crash_corners_says_each_part_plainly`
  (made-up names; a cross street "A <West>"), covering all four.
- Checks: `make lint`, `make typecheck`, and `tests/test_actions.py
  test_city_summary.py test_few_crashes.py test_report_align.py test_site.py
  test_past_changes.py test_narrative.py test_plan_items.py
  test_watch_rule.py` (620 passed). The full `make check` runs again before
  the commit.

## Verdict, report-2crash-1, round 2

- Tree: a75318bc9155b89bd81396519c60d4535b9e44f2
- R2C-01, R2C-02 and R2C-04 resolved. Verified the mixed and all-few corridor steps, including the independent serious-crash review, the scoped ranking explanation and escaped cross streets in both reports.
- R2C-03 (confirmed, still blocking) — `src/bike_safety_ca/site/findings_deck.py:215–232`. The single-intersection tag now works, and the mixed tag no longer labels the entire group weak. Both corridor branches still discard the crash counts, affected cross streets and serious outcomes. I set all three Main Street corners in the synthetic town to two crashes each (0.1 typical, 0.99 chance above background), retained the serious crash at Elm and added a separate strong corner with seven crashes. Main Street ranked fourth, outside `shown()`. Its only deck row says “Each intersection: too few crashes to be sure” and links to the map. The deck never tells readers Elm had two crashes and one was serious. For corridors without a detail slide, include the affected corners' counts and serious outcomes in the deck, using a continuation slide if the tag cannot fit. Test a fourth-place corridor with a serious outcome.
- The reverse diff check and 632 focused tests passed. I used synthetic fixtures and did not repeat the ten-city builds.
- Verdict: changes required

## Handoff, round 3

- Tree: `1be5b956e76ed67edf3da21f7d6f8a38770d0c30`
- R2C-03 (fixed): a group's row on the deck's places slides now carries, under
  it, each weak intersection by cross street with its count and serious crash
  (`<p class="fewline">`, the text of `city_report.few_line`, escaped), e.g.
  "At Elm Street: only 2 crashes: too few to be sure. One was serious. At Oak
  Street: ...". So a group past the deck's own slides says them. The short tag
  stays ("1 of its 3 intersections: ..." / "Each intersection: ..."); a
  single intersection's tag already gives its count and serious crash.
  Style: `.places .fewline{font-size:1.1cqw;color:var(--muted);margin:.1cqw 0 0 9cqw}`.
- Test: `test_a_group_mixing_few_crash_corners_says_each_part_plainly` now
  puts an all-two-crash group with a serious crash fourth (outside
  `shown()`), and checks its row's line names each intersection, its count
  and "One was serious."
- Looked at: rebuilt Palo Alto deck, places slide 11 to 20 at 1280x720:
  "15 Newell Road" (mixed) shows its tag and the line "At <cross street>:
  only 2 crashes: too few to be sure." under the row; nothing overlaps.
- Checks: `make lint`, `make typecheck`, the same nine test files (620
  passed).

## Verdict, report-2crash-1, round 3

- Tree: 1be5b956e76ed67edf3da21f7d6f8a38770d0c30
- R2C-03 resolved for content. The fourth-place Main Street row now names all three affected cross streets, gives each count and includes “One was serious.” once. The mixed row names only the affected corner. Both escape the name correctly.
- R2C-05 (confirmed, blocking) — `src/bike_safety_ca/site/findings_deck.py:472,488–497`. The new `.places .fewline` stays at 1.1cqw in the stacked layout. Chrome in a 390 px frame with the synthetic fourth-place slide measured 14 px for the place link and 4.29 px for its caveat. At 500 px it measured 5.5 px. This makes the only account of those intersections' counts and serious outcome effectively unreadable on phones. Give `.places .fewline` a readable stacked size such as 13 px to match deck notes and check the fourth-place row at 390 px.
- The reverse diff check and 220 focused tests passed. I used synthetic pages for browser checks and did not repeat the ten-city builds.
- Round 3 ends this loop with R2C-05 open. A new loop needs Geoff's approval.
- Verdict: changes required

## Loop 2, handoff, round 1

- Tree: `0ab61a0931936b7296e1f40f4110db1c37642d1d`
- Tier: Standard
- Snapshot: `/tmp/bsc-review/report-2crash-l2-r1/` (`staged.diff`, `tree/`).
  The staged diff is the whole change against `f47943d` (loop 1's change
  plus this loop's); this loop's parts are listed here.
- R2C-05 (fixed): in the deck's stacked layout
  (`findings_deck.py`, `@media` STACKED) `.places .fewline{font-size:13px;
  margin-left:0}` and `.tag.few{max-width:45%}`. Looked at at 390 px on a
  rebuilt Palo Alto deck (a mixed group): the line reads at 13 px.
  The deck's single-corner tag now comes from `city_report.few_tag` (same
  words as before).
- Briefing, compact entries (coordinator's design call, 2026-12-20; Geoff can
  reverse it). Intended behavior:
  - No briefing loses its band map, the cards' figures (`facts`), the
    pictures or the risky intersections (`city_report.KEEP`) where giving
    places on too few crashes in one line makes room.
  - Each place whose every corner is on too few crashes (`is_few`) is written
    twice, marked: its full card `<!--card:N-->` and a one-line entry
    `<!--short:N-->` (number, name linked to the crash map, site number,
    `few_line` e.g. "Only 2 crashes: too few to be sure. One was serious.",
    and "N students a day on estimated school routes." where the place has a
    `school_trips` figure, i.e. 50+). `compact(page, places)` picks one of
    each; `settle`/`plain`/`unfill(page)` give full cards, so the screen copy
    and any unprinted page show no short entries and no markers.
  - `build.print_briefing`: all parts with full cards first (unchanged). If
    that does not fit: the fewest places in short, from the lowest-ranked
    up, with which every KEEP part present fits; if none, KEEP parts are taken
    in turn that fit with every such place in short, then the fewest places
    in short for those. The other parts and labels then fill as before, with
    that number of places in short. Past two pages with none: SystemExit as
    before.
  - The short entries stay in the same numbered `<ol class="corners">`, in
    site order, after one `<li class="lead">` "In short here, for room; the
    full report has each in detail." before the first of them.
- Full and residents' reports (and briefing) readability:
  - `order()` is at most two sentences: "The list is in the site's order: by
    how many more bike crashes the model expects at each place than at a
    similar intersection, so a place with fewer crashes can rank above one with
    more, and among places with more than 2 bike crashes, a serious or fatal
    crash is said at its place but does not move it up. Places with only 2 bike
    crashes or fewer come last, because so few crashes can happen by chance."
    (The corridor and child-cyclist sentences after it are unchanged.)
  - A lead-in `<li class="lead">` before the first place on too few crashes
    (`few_lead`): "Places 3 to 10 had only 2 bike crashes each: too few to be
    sure." plus, in the full and residents' reports, the order among them
    (busy school routes first; then serious, students, extra crashes).
  - A single corner's card says its caveat as a tag among its counts
    (`<li class="few">Only 2 crashes: too few to be sure · One was
    serious</li>`, `few_tag`), not as a sentence; a group's card still names
    each such corner in words (`card_few` = `few_line`).
- Docs: `docs/guide.md` paragraph on the 2-crash places.
- Tests: new `test_the_briefing_gives_places_on_too_few_crashes_in_short_before_cutting_its_lists`
  (made-up places, a page-count stub: 2 in short with room for one card, none
  with room, the fallback keeping pictures but not the risky list). Changed
  expected texts, each with its reason in a comment: the order sentence
  (`test_city_summary.py`), the caveat as a tag (`test_actions.py` x3,
  `test_report_align.py`), the briefing's order words.
- Checks: `make format`, `make check` (2316 passed, coverage 93.25%).
- Ten-city build from this tree (temp output, deleted after): all ten
  briefings print on 2 pages. Compact entries in Los Altos (7: places 4 to
  10) and Mountain View (2: places 8 and 9); none elsewhere. Sections against
  main's briefings (from their PDFs): the same in eight cities. Los Altos
  keeps band map, figures, pictures and risky list as on main. Cupertino:
  main kept the figures but not the risky list; the branch keeps the risky
  list but not the figures, as its first 8 of 10 places are strong (only 9
  and 10 can be given in short) and even then all four KEEP parts do not fit.
  Palo Alto: no figures on main nor branch (no all-few place among its 10).
- Looked at: Los Altos and Mountain View briefing PDFs (page images) and
  the Los Altos full report text: lead-in, tags and short entries read as
  intended. Page counts (full/residents'/briefing): Los Altos 7/6/2,
  Cupertino 8/8/2, Menlo Park 7/6/2, Mountain View 7/7/2.
- Settled: the compact-entry design and the "may" lead-in are the
  coordinator's call; mixed groups keep full cards (they have stronger
  corners).

## Verdict, report-2crash-2, round 1

- Tree: 0ab61a0931936b7296e1f40f4110db1c37642d1d
- R2C-05 resolved. Chrome measured the synthetic fourth-place corridor's caveat at 13 px beside the 14 px link in a 390 px frame. The page width stayed at 390 px.
- I checked the briefing selection logic and reproduced the all-few corridor in full and compact forms. Each retained the named caveat and serious outcome once. The screen and unfilled versions kept full cards without compact markers.
- The reverse diff check and 434 focused tests passed. I relied on the handoff for the ten-city builds and PDF comparisons. No blocking findings remain.
- Verdict: accepted

## Loop 2, handoff, round 2

- Tree: `c90d5cafbfabb4ccdb2e36b09f024b3d32b9fcb2`
- Snapshot: `/tmp/bsc-review/report-2crash-l2-r2/`; `staged.diff` is against
  `f47943d` (whole change); round 2's own change is against the PR head
  `7b278a4` (accepted in round 1). Three changes asked for by the coordinator
  on #474 (same standing yes):
- Change 1, briefing parts as on main. `build.print_briefing` no longer protects a
  set of parts (`city_report.KEEP` removed). When all parts do not fit with
  full cards, it takes each part in turn in the usual order
  (`city_report.FILL`: band map, card figures, then risky list, ...) and keeps
  it if it fits with every 2-crash place in short; then gives as few places in
  short as the kept parts need (lowest-ranked first); then the labels, as
  before, in that room. So which parts are kept is main's choice in main's
  order, compaction only adding room. Where the first place in short is the
  first 2-crash place, the "given in brief" words join that run's lead-in line
  (`JOINED` marker) instead of taking a line of their own; `SHORT_LEAD` is
  now "Given in brief here to save room. The full report has each in detail."
  A two-place run is "Places 9 and 10", not "9 to 10".
  - Ten-city build of this tree: all 10 briefings print on 2 pages; parts
    (from the PDFs) match main's in nine. Los Altos 7 places in short,
    Mountain View 2, none elsewhere.
  - Cupertino still differs (risky list shown, card figures not): with the
    band map and the figures, its briefing runs to a third page by the
    Sources block (about 5 lines) even with places 9 and 10 in short, because
    its list has 10 places where main's had 8 (main cut its places to watch),
    and a card-high gap is left at the foot of page 1 by the two-column
    cards. The greedy then keeps the risky list, which fits. Left for the
    coordinator to decide; not special-cased.
- Change 2, order paragraph in plain short sentences (`order()`), with 2-crash
  places: "Places are in the same order as on the site. Places with more
  than 2 bike crashes come first, ordered by how many more bike crashes the
  model expects at each than at a similar intersection, not by their own
  count. A serious or fatal crash is noted at its place but does not move it
  up. Places with 2 bike crashes or fewer come last, because so few crashes
  can happen by chance." Without them: "... the site. They are ordered by
  ...". Checked against the code: the site orders by `extra` =
  `expected_bike_crashes - background_bike_crashes`
  (`ranking._unusual_table`), the model's expectation, not the raw count. The
  full reports' lead-in's order sentences: "Those on estimated busy school
  routes come first. In each group, places with a serious or fatal crash come
  first. Then come those with the most students on estimated school routes,
  then those with the most extra bike crashes." (no semicolons).
- Change 3, "Changed, still watching": a full stop after the dated change where more
  follows it (`_watched_cell`): "..., May 2021. Only 2 crashes: too few to be
  sure." Cells with nothing after stay unchanged. Left on purpose: the stale
  "W1 ... places to watch" comment in `report/movement_map.html` (a
  comment-only edit would force rebuilding the 22 maps and a pointer PR for
  no visible change); no other file carries that reference
  (`plan_items.py`, `narrative.py`, `report_edits.py` still read a legacy
  `watch` key of older facts files, which is tooling, not a stale comment).
- Docs: `docs/guide.md` paragraph on the briefing rule.
- Tests: expected order texts (`test_city_summary.py`, `test_actions.py`),
  a joined-lead case in the compaction test, a full-stop case in
  `test_past_changes.py`; reasons in comments.
- Checks: `make lint`, `make typecheck`, `make check` (2316 passed).

## Verdict, report-2crash-2, round 2

- Tree: c90d5cafbfabb4ccdb2e36b09f024b3d32b9fcb2
- R2C-06 (confirmed with a variable page-count stub, blocking) — `src/bike_safety_ca/site/build.py:4651`, `print_briefing`. The search for the fewest short entries reprints the already successful fully compact version. If that second print spills onto a third page, `next` raises `StopIteration` and the build loses the two-page result saved in `best`. I reproduced this with the synthetic town and one compactable place. The full briefing took three pages. The compact base, compact risk list, and compact risk plus patterns each took two. Full cards with risk plus patterns took three, then the identical compact risk plus patterns HTML took three on retry. This is the varying reprint case BF-01 guards against. Search only `range(most)` and default to `most` using the already measured result. Cover a repeated print changing page count and assert that the saved HTML and PDF still match.
- Both diffs passed the reverse check. All 227 focused tests passed, including the Chrome print test. I did not observe varying pagination in Chrome or repeat the ten-city builds. No further findings on the joined lead, order text or watched-cell punctuation.
- Verdict: changes required

## Loop 2, handoff, round 3

- Tree: `4c0ba1bdfab8e24d079dc16eb22219b647927b82`
- Snapshot: `/tmp/bsc-review/report-2crash-l2-r3/` (`staged.diff` vs
  `f47943d`; `round3.diff` vs round 2's staged tree).
- R2C-06 (fixed): `print_briefing` searches the fewest places in short over
  `range(most)` only and falls back to `most`, whose fit was just measured,
  so the page with every such place in short is never printed again and
  `best` stays the page and print that fit (BF-01). Nothing else changed.
- Test: the compaction test now has a page-count stub that gives 3 pages to
  any repeat print of the all-in-short page; `print_briefing` returns, the
  page has all three in short, and the saved print matches the page. The
  test fails on round 2's code (`StopIteration`) and passes now.
- Checks: `make lint`, `make typecheck`; `test_actions.py`,
  `test_report_align.py`, `test_site.py`, `test_city_summary.py`,
  `test_past_changes.py` (passed).

## Verdict, report-2crash-2, round 3

- Tree: 4c0ba1bdfab8e24d079dc16eb22219b647927b82
- R2C-06 resolved. I reran the variable page-count case with one compactable place and with none. In both cases the build printed the winning HTML once and restored that exact HTML and its matching print bytes after later attempts failed.
- Both diffs passed the reverse check. The round changed only the fallback, its regression test and the handoff. All 10 focused briefing tests passed, including Chrome printing. I did not repeat the ten-city builds. No blocking findings remain.
- Verdict: accepted

## Loop 3, handoff, round 1

- Tree: `d3a7e9d5aa84e94830446ad18397f31ca8772d9a`
- Snapshot: `/tmp/bsc-review/report-2crash-l3-r1/` (`staged.diff` vs
  `d79a34b`, the PR head, so it is this round's whole change).
- Tier: Standard
- Intended behavior (Geoff, via his coordinator, 2026-12-20): plain section
  openings in the full report, residents' report, briefing and findings deck.
  Say first what a section is; details after or in the method notes; no
  compressed sentences, no undefined terms, no repetition, no "test" jargon.
  Every number from facts.json is left as it is.
- Risky intersections (`_risk`, shared by both reports): Geoff's wording,
  except the period. The estimate is `expected_bike_crashes` (the EB blend of
  the similar-intersection figure and the corner's own count) over the
  ranking's years (`modelled_risk`, unit "over the ranking's years"), so it
  says "in the years the crash counts cover", not "the years ahead". The risky
  list does not leave out the main list's places, so `_also` now names those
  on both by place number ("Place 3 is on both lists.", "Places 3 and 5 ...")
  or says "None of the intersections below is on that list." The row text
  "It also met the main list's test." is now a plain sentence for a corner
  that met the list's rule but is not one of the report's places (past its
  places, or still watched). The two-figures explanation moved to the limits
  as two sentences, shown only with a risky list.
- Briefing risky intro (`_brief_risk`): same length, plain; the per-10-years
  note split into two sentences.
- Other openings: patterns (says what it is, tie-order sentence dropped),
  streets to study (what it is first; the fallback leads too), changed still
  watching (full sentences), route-study findings rule (facts.py), the list
  rule (facts.py: no semicolons, the order no longer repeated, it is said
  where the list starts), the limits' 2-crash sentence split, deck patterns
  note and deck next-steps note.
- Site numbers (Geoff: "Why the [site N] designations?"): no "[site N]"
  brackets anywhere. A city whose places all have their site number gets one
  sentence, "The numbers are the same as on the site's crash map." Otherwise
  the list says "Where a place has another number on the site's crash map,
  the place gives it.", a one-corner place numbered otherwise has a small line
  under its name ("Number 8 on the site's map."), and a group gives each
  corner's number in a column of its own corner table (the briefing's
  one-line group and the deck say "On the site's map, its intersections are
  numbers 3, 6 and 14."). Same in all four outputs.
- Tests whose pinned wording changed, each with its reason in a comment:
  `test_past_changes.py` (changed-watching sentence), `test_actions.py`
  (site numbers rewritten, streets leads, overlap test, risky test now finds
  "includes its own crashes" in the limits, the list rule, patterns intro),
  `test_city_summary.py` (`_also` test rewritten for place numbers),
  `test_report_align.py` (per-10-years note).
- Checks: `make check` passed (2316 tests, coverage 93.26%).
- Ten-city build with this code, before the last two one-sentence edits
  (the list rule's order sentence, the limits' 2-crash sentence; neither is in
  a briefing's printed parts in a way that changes length): all 10 briefings
  print on 2 pages. Parts match main's in 8 cities; Los Altos gains a picture;
  Oakland drops the "chance alone" line to make room for its site-number notes.
- Settled: movement_map.html untouched. No record data in the diff (made-up
  names in tests only).

## Verdict, report-2crash-3, round 1

- Tree: d3a7e9d5aa84e94830446ad18397f31ca8772d9a
- R2C-07 (confirmed, blocking) — `site/findings_deck.py:157–220,269,520–525`. Only the three detail slides call `site_note`. In the standard synthetic town, Ash Street / Birch Street is report place 4 and map number 6. Its deck row gives only 4 and has no detail slide. The deck also omits the one-time numbering explanation. Add the appropriate explanation to the first list slide and give differing numbers for singles and groups beyond `shown()`. Test the actual list slides, including an all-matching city.
- R2C-08 (confirmed, blocking) — `actions/facts.py:2285–2293`. The revised rule again says a serious or fatal crash does not move an intersection up without limiting that statement to stronger intersections. With two non-school two-crash corners, `choose` puts serious corner 2 ahead of non-serious corner 1 despite their extra-crash ranks. Drop this sentence from the facts rule or explicitly qualify it.
- R2C-09 (confirmed, blocking) — `site/city_report.py:1935–1941,2551–2555`. In the existing watched Ash / Birch fixture, the risky list says the two crashes exceed what chance would likely explain. The watching row says they are too few to be sure, and its introduction says they were too few to be ranked. The fixture ranks that corner fourth before the change. Keep the two-crash caution in the risky row and explain that the recent rebuild puts the corner on watch. Avoid inferring a pre-change ranking from the crash count.
- R2C-10 (confirmed, blocking) — `actions/facts.py:1176–1186,1224–1243`. The new route opening promises the crossing and street the study ranks first. With walking C1 serving 5 people and C2 serving 35, only C2 appears. The code also skips crossings that no longer qualify and caps changes at four across studies. Describe the highest-ranked eligible findings and the cap so readers can reconcile the section with the source study.
- Reverse diff check and 407 focused tests passed. I reproduced the cases with synthetic facts and did not repeat the ten-city builds.
- Verdict: changes required

## Loop 3, handoff, round 2

- Tree: `976e80c022cde715b7e0a7e926290bedef1e3abc`
- Snapshot: `/tmp/bsc-review/report-2crash-l3-r2/` (`staged.diff` vs
  `d79a34b`; `round.diff` vs round 1's staged tree).
- R2C-07 (fixed): the deck's list slides give a differing place's number as
  a tag in its row ("Number 8 on the site's map"; a group "Numbers 3, 6 and
  14 on the site's map", `city_report.site_tag`), for every place, past the
  detail slides too. The first list slide says the numbering line once
  (`site_numbers_said`): "The numbers are the same as on the site's crash
  map." or the one for differing numbers. Tested on `_places` for an
  all-matching town, one differing single and a group.
- R2C-08 (fixed): the list rule says "Among those with more than 2 bike
  crashes, a serious or fatal crash is noted at its place but does not move it
  up."; the old test pin for that phrase is back.
- R2C-09 (fixed): a risky row for a corner that met the list's rule but is
  off the report's list says "but too few to be sure." on 2 crashes or fewer
  and "more than chance would likely explain." otherwise; with a change note
  (still watched) it says "The city rebuilt it recently, so it is watched
  rather than ranked." in place of "It is not one of the places in this
  report." The changed-watching line for a few-crash corner now gives its
  count ("had only 2 bike crashes or fewer, too few to be sure"), not a
  ranking before the change. Tested with a 2-crash watched risky corner.
- R2C-10 (fixed): the route rule says it gives each study's highest-ranked
  crossing and street for walking and for cycling on the routes of at least
  10 people, up to 4 changes (`TOP_BARRIERS`), each the best of its kind, and
  that crossings and changes the map shows are already there are skipped.
  Tested beside the case where the study's first crossing serves too few.
- Checks: `make check` passed (2316 tests, coverage 93.27%).

## Verdict, report-2crash-3, round 2

- Tree: 976e80c022cde715b7e0a7e926290bedef1e3abc
- R2C-07, R2C-08 and R2C-09 resolved. I verified the fourth deck row shows map number 6 for report place 4, the facts rule limits the severity statement to stronger intersections, and the watched Ash / Birch fixture keeps the two-crash caution in both sections.
- R2C-10 (confirmed, still blocking) — `src/bike_safety_ca/actions/facts.py:992–1010,1239–1245`. The threshold and cap are now stated, but the new opening says “Crossings and changes that the map shows are already there are skipped.” In a synthetic walking study, C1 served 5 people and C2 served 35. C2 scored 3 for traffic and 1 for a missing crosswalk. With a marked crosswalk mapped, `still_priority` drops the missing-crosswalk point and keeps C2. The same section then says “People walking here face 20,000 vehicles a day, even with marked crosswalks there”. Describe the score adjustment separately from skipping proposed changes already present. For example, “A mapped crosswalk or signal can lower a crossing’s score. We keep it if it still qualifies. We skip proposed changes the map already shows.” Cover a crossing that remains eligible after the adjustment.
- Both diffs passed the reverse check and all 407 focused tests passed. I used synthetic fixtures and did not repeat the ten-city builds.
- Verdict: changes required

## Loop 3, handoff, round 3

- Tree: `80eb1450b6fd14ce1629d1696a642dc70a90eec5`
- Snapshot: `/tmp/bsc-review/report-2crash-l3-r3/` (`staged.diff` vs
  `d79a34b`; `round.diff` vs round 2's staged tree).
- R2C-10 (fixed): the route rule's last sentences now read "A crosswalk or
  signal on the map can lower a crossing's score. The crossing is kept if it
  still scores enough. A change the map shows is already there is skipped.
  Kinds of change are not compared with each other." Nothing else changed.
- Test: `test_a_crossing_priority_only_for_a_missed_crosswalk_is_left_out`
  now runs `route_findings` on a crossing that keeps 3 points with the
  crosswalk point off and a crosswalk mapped: it is listed, and the rule says
  a mapped crosswalk lowers a score, not that such crossings are skipped.
- Checks: `make lint`, `make typecheck`; `test_actions.py`,
  `test_city_summary.py`, `test_past_changes.py`, `test_report_align.py`,
  `test_site.py` (407 passed). Full `make check` runs again before the commit.

## Verdict, report-2crash-3, round 3

- Tree: 80eb1450b6fd14ce1629d1696a642dc70a90eec5
- R2C-10 resolved. I checked both a mapped signal and a marked crosswalk. After the missing-crosswalk point came off, the report retained the crossing at three points and omitted it at two. The rendered opening now explains that distinction and separately describes skipping existing changes.
- Both diffs passed the reverse check. All 20 focused tests and four synthetic cases passed. I did not repeat the ten-city builds. No blocking findings remain.
- Verdict: accepted
