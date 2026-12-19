# Review: cleared-pages

## Current state

- Status: complete (accepted in round 1)
- Next action: commit, push and open the pull request; no merge until Geoff says
- Base commit: `ff51d0d5d7d220ab687371e8d5831600539fd0ea`; snapshot: `/tmp/bsc-review/cleared-pages-r1/`
- Open findings: none yet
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
