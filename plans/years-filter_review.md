# Review: years-filter

## Current state

- Status: complete
- Next action: none; the merge waits for the user
- Base commit: `1eec627`; snapshot: `/tmp/bsc-review/years-filter-r2/`
- Open findings: none; YF-01, YF-02 and YF-03 fixed
- Decisions needed from the user: the merge, a redraw and any publish (not asked for)

## Loop

- Loop ID and round: `years-filter-1`, round 2 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-years-filter`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex)
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-29T20:18:55Z`

## Handoff, round 1

- Tree: `b2c75503b35ae5019406b22494291829b0949d6a` (this handoff file is not in it)
- Tier: Standard
- Intended behavior and acceptance criteria (part of issue #593): in the crash
  map's Risky, Stand-out and Streets views the From and To years now choose
  which recorded crashes the "Recorded crashes" layer draws (dots, diagrams,
  the Streets view's dots) and the stand-out view's gray dots. Before, every crash was drawn whatever the years.
  1. Only the years act there. What the other filters were left at must not.
  2. Nothing of the model changes: ranks, rings, squares, numbers, the lists,
     a card's recorded and expected counts, its timeline.
  3. While the years leave crashes out, a sentence beside them says so with a
     button "Every year"; the key, a dot's pop-up and the print line say so
     too. A card says "4 of 11 crashes here are from 2020–2024." and its link
     "See the 4 crashes from 2020–2024" opens that many. With none in the
     years: "See all 11 crashes", which puts every year back first.
  4. One count everywhere: a group's number, "+N", its mouse text, the lists.
  5. The years are shared with Recorded crashes and with the address (`y0`,
     `y1`), so an old link with years draws fewer crashes in these views now.
  6. A wrong year says what is wrong and that no recorded crash is drawn.
  7. With the crashes layer off, the sentence says the years have nothing to
     act on, with a button "Show them". On a phone the years are behind the
     button "Years"; the sentence shows there only when it matters.
- Changed areas and affected producers and consumers: `movement_map.html`
  (`yr…` helpers, `makeOv`, `makeUn`, `ovDiagrams`, `stCrashes`, `openZoom`, `ovPop`, the
  card's `.go`, `onPaper`, the key's row, the filter bar's CSS); `words/fi.json`;
  `docs/guide.md`; `site/how-to.md`; tests; the demo map and the how-to pictures it changes
  remade (made-up crashes).
- Pattern inventory: every place outside Recorded crashes that lists or counts
  crash rows for drawing goes through `yrRows` or `yrIn`.
- Verification: lint, types and `pytest -n 12 --cov` (what `make check` runs) |
  base plus this change | 3,397 passed, 1 skipped | implementer. Trial maps of three cities and one
  walking map were looked at in a browser: computer width, 390 px, print, and
  shared links with years into the Risky, Stand-out and Streets views; also a
  wrong year and the layer off. The numbers drawn at a corner added up to its
  card's count for the years.
- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | years narrowed / whole / wrong, layer on / off | `test_the_years_choose_the_crashes_drawn_in_the_model_s_views` | not mutated | |
  | card: some / one / none in the years | same, and `test_corner_card.py` | not mutated | |

- Settled decisions (do not re-report): years only, no other filter; the Streets
  view is included; the timeline stays whole and is not shaded; the maps already
  published change only when redrawn, which is not part of this change.
- Known limitations and out of scope: the other filters in the model's views;
  the timeline's shading.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Verdict, years-filter-1, round 1

- Tree: b2c75503b35ae5019406b22494291829b0949d6a
- YF-01 (confirmed, blocking) `src/bike_safety_ca/report/movement_map.html:1370–1375,1644–1645`. With the dark filter left on, four daylight crashes in 2019, 2021, 2021 and 2023, and Risky set to 2020–2022, the card promises two crashes. Following the link leaves dark checked and zero crashes pass `keep`. Clear conflicting non-year filters before calculating the zoom and opening the recorded view from a model card. Cover both the narrowed link and “See all” with a click-through test.
- YF-02 (confirmed, blocking) `movement_map.html:1306–1312`. Changing years calls `m.remove()`, which detaches the marker from the map but leaves it in the Leaflet group. With 2019 and 2023 dots, narrowing to 2023 left both old markers in `stDots` alongside the new marker. Turning the layer off and on adds the excluded dot back. Remove the old markers from the group with `stDots.removeLayer(m)` and test a layer toggle after narrowing.
- YF-03 (confirmed by inspection, blocking) `movement_map.html:1200–1204,1385,2449,2622`. Switch maps in Risky to a corner absent from both destination rankings with two recorded crashes, both outside the selected years. The fallback card hardcodes “See the 2 crashes” and lacks both the year reset and the live update hook. Clicking shows zero. Use the same `data-go` and `yrGo` path as the ranked card and test that fallback with narrowed years.
- Verification: 445 tests passed across test_movement_page.py, test_corner_card.py, test_map_languages.py and test_other_place.py. Additional synthetic Node probes checked the click-through count and retained group membership. I did not run a browser.
- Verdict: changes required

## Handoff, round 2

- Tree: `aa14c9c25449c0a58c9b6ff29a41dd23faedfdfe` (this handoff file is not in it)
- YF-01, confirmed and fixed. `seeAt`, coming from a model's view, puts the filters other
  than the area and the years back to the start where they would hide any crash of the years
  at that corner; otherwise they stay. This changes a rule that
  `test_a_model_corner_leads_to_its_crashes_and_not_to_an_empty_map` held (they stayed, and
  the header said so): the model's views hide those filters, so a link that counts crashes
  could open none. The test now expects the crashes, and still checks the header's words for
  filters chosen there. New: `test_a_card_s_link_opens_the_crashes_it_counts` (narrowed,
  "See all", and a filter that hides nothing, which stays).
- YF-02, confirmed and fixed with `stDots.removeLayer(m)`. New:
  `test_the_streets_view_s_dots_of_other_years_do_not_come_back_with_the_layer`.
- YF-03, confirmed and fixed: `farCard` uses `data-go` and `yrGo`. Covered in
  `test_a_corner_on_no_list_here_still_says_what_is_recorded`.
- `site/how-to.md` says what the card's button does with the filters; the demo map is rebuilt.
- Verification: `make lint`, `make typecheck` pass; 496 passed in `test_movement_page.py`,
  `test_corner_card.py`, `test_map_languages.py`, `test_other_place.py`,
  `test_walking_map.py`, `test_phone_map.py`. With the YF-01 and YF-02 fixes undone, 4 of
  those tests fail.

## Verdict, years-filter-1, round 2

- Tree: aa14c9c25449c0a58c9b6ff29a41dd23faedfdfe
- YF-01 resolved. The model card clears conflicting filters before zooming. The narrowed link and “See all” open the promised counts, and compatible filters stay set.
- YF-02 resolved. Excluded markers leave the Streets layer group and stay absent after toggling the layer.
- YF-03 resolved. Unranked fallback cards use the shared year-aware link and update hook.
- Verification: 496 tests passed across the six files named in the round 2 handoff. I checked the snapshot source and synthetic map tests without rerunning the browser review. No blocking findings remain.
- Verdict: accepted
