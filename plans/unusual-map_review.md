# Review: unusual-map

## Current state

- Status: complete (accepted, round 1)
- Next action: commit and push when the user asks
- Base commit: `a9423e3`; snapshot: `/tmp/bsc-review/unusual-map-r1/`
- Open findings: none
- Decisions needed from the user: none

## Loop

- Loop ID and round: `unusual-map-1`, round 1 of at most 3
- Implementer (the reviewer replies to this name): `bsc-implementer` (Claude), pane `wF:p1`, worktree `/home/geoff/Projects/personal/bike-safety-ca-unusual-map`
- Reviewer: `bsc-reviewer` (Codex), pane `wF:p2`
- Authorized scope: review requests and replies only
- Expires (UTC): `2026-12-04T02:53:29Z`

## Handoff, round 1

- Tier: Standard
- Intended behavior and acceptance criteria (issue #73, stage 2):
  - The crash map's "Show" menu gains a third choice, "corners with
    unusually many crashes", when the map holds at least one such corner.
    The risk view shows the corners where the most crashes are expected
    (mostly busy ones); this view shows the corners of the city's second
    list (`ranking.unusual`: two or more bike crashes on record and a
    chance of 0.90 or more of being above the background).
  - `report/ranking.py`, `standouts(path, years)`: those corners as the
    map draws them, in the list's order: number in the list (`c`), the
    ranking's intersection id (`si`, `None` if the ranking has no such
    column), streets, place, extra crashes (`x`), very likely or likely
    (`v`), and the city page's words (`w`); `y` is the ranking's years.
    No corners when the ranking has no background or none stands out.
  - `report/movement.py` and `report/__main__.py` pass it to the page as
    the constant `UNUSUAL` (empty by default).
  - `report/movement_map.html`: one circle per corner, area following the
    extra crashes, darker where very likely; the panel lists the first 50
    with each corner's record; the key explains size and colour. A
    corner's pop-up (made when it opens) gives its record, the pattern
    with another party that the most of its crashes on the map share if
    two or more do, its rank among the risky intersections if it has one,
    and a link "See this corner's crashes" that switches to recorded
    crashes at zoom 18. `?view=unusual` opens the map on the view, framed
    on the corners (no closer than zoom 16) unless the address gives a
    framing; printing keeps that framing rule. The recorded-crashes and
    risk views behave as before: `risk()` keeps its meaning, the layer
    switch is now `swap()`, and `fitRanked` passes no `maxZoom`.
  - `site/build.py`: under a city's list, a link to
    `crash-map.html?view=unusual` ("See these corners on the map", or
    "See all N on the map" when more than five), only if the city's crash
    map holds at least one such corner (`MAP_UNUSUAL`), so a map made
    before this change is not linked.
  - `scripts/guide_screenshots.py`: one more picture, `unusual.png`; the
    other pictures were retaken (the city page now shows the link).
  - `site/how-to.md`, `site/methods/risky-intersections.md`,
    `docs/guide.md` (exempt): describe the view.
- Changed areas and affected producers and consumers:
  - Producer: `python -m bike_safety_ca.report [map]` with `--ranking`.
  - Consumers: the crash map page; the site build (the link). A map built
    before this change has no `UNUSUAL` constant and gets no link.
- Pattern inventory (class-level fixes): not a class-level fix.
- Verification:

  | Command | Revision | Result | Skips | Run by |
  | --- | --- | --- | --- | --- |
  | `make check` | staged tree on `a9423e3` | 794 passed, coverage 93% | slow tests deselected | implementer |
  | `uv run --locked python scripts/guide_screenshots.py` | same | eight pictures; the view, its pop-up and the city page's link look right | none | implementer |
  | demo map in headless Chrome: the key on a tall window; a click on "See this corner's crashes" | same | key drawn; the click lands on the corner's collision diagrams in the recorded-crashes view | none | implementer |
  | one real city's map built to a scratch folder, counts only | same | 20 corners; at each, the crashes on the map with its `si` equal the count on record | looked at by the implementer only | implementer |

- Condition inventory:

  | Condition | Test or probe | Caught / survived / not exercised | Note |
  | --- | --- | --- | --- |
  | No such corners: no menu choice, page as before | `_unusual_page` first build; the 22 existing page tests | caught | |
  | View chosen: only its layer on the map; circle size and colour | `test_the_corners_with_unusually_many_crashes_have_a_view_of_their_own` | caught | |
  | Pop-up: shared pattern only if two or more share one with another party; rank if among the ranked | same test | caught | second corner's two crashes share nothing |
  | `?view=unusual` opens on the view, framed with `maxZoom` 16 | `test_the_address_can_open_the_map_on_the_corners_with_unusually_many_crashes` | caught | |
  | Address with a framing keeps it in this view | not exercised | | same `HASHED` rule as the risk view, which is tested |
  | Ranking without an `intersection` column: `si` is `None`, no shared pattern | `test_corners_with_unusually_many_crashes_are_listed_by_their_extra_crashes`; read of `shared` | caught in Python | the page's `null` guard is read, not run |
  | More than 50 corners: the panel says how many are not listed | not exercised | | |
  | Site link only when the map holds a corner | `test_a_city_page_lists_the_corners_with_unusually_many_crashes` | caught | old map, empty list, one corner |
  | "See this corner's crashes" click | headless Chrome on the demo | survived | not in the test suite: the stand-in browser has no document clicks |

- Settled decisions (do not re-report):
  - The rule for the list, its order (extra crashes) and its name are the
    user's decisions; the model is unchanged.
  - The wording on the page, in the guide and in the methods page is the
    user's to settle.
  - The pictures are of the demo city (made-up crashes).
  - The filters in the map's header do not apply to this view, as they do
    not to the risk view.
- Known limitations and out of scope:
  - No print (PDF) of this view is made by `--pdf`.
  - The city page does not yet give each corner's repeated pattern or a
    mark for school routes.
  - `docs/demo/crash_movement_map.html` is a built copy of the demo map
    and is not rebuilt here.
  - The site's four cities need their maps rebuilt before the link shows.

## Finding ledger

| ID | Severity | Blocking | Location | Status | Evidence, fix commit, test |
| --- | --- | --- | --- | --- | --- |

## Reviewer verdict, round 1

- Verdict: **accepted, round 1**.
- Findings: none. Reviewed standouts serialization, report-to-template plumbing, the third layer/menu, lazy popup/shared-pattern construction, panel/key behavior, framing and print-refit selection, and site-link compatibility with old maps. Existing risk semantics remain separate from the new view.
- Validation: snapshot `tests/test_movement_page.py`, `tests/test_report_ranking.py`, `tests/test_site.py` and `tests/test_report.py`: **120 passed**. Additional synthetic Node probes of the actual page script confirmed that an explicit hash framing is retained, a 51-corner list renders 50 rows and the remainder note, null intersection IDs omit shared patterns, and the popup navigation handler switches to the recorded layer at zoom 18. Inspected the staged unusual-view screenshot, including its synthetic label and popup.
- Review confined to `/tmp/bsc-review/unusual-map-r1/` and this handoff, with temporary synthetic probes only. No real records or external generated outputs inspected; the real-city identifier/count comparison remains the implementer's reported verification. Wording remains the user's decision.
- Acceptance does not authorize a commit, push, merge or deployment.
